#!/usr/bin/env python3
"""
Trabalhador de GPU do OmniVoice (Missão OmniVoice, Fase OV-2).

Roda num processo filho do serviço (omnivoice_service.py). É o ÚNICO processo que carrega o modelo na placa.
- Liberar a placa = o serviço encerra este processo (a placa volta a 0 MB; o /unload antigo deixava ~0,9 GB presos).
- Recebe um pedido por vez pela conexão (Pipe) e responde com o áudio (numpy float32) ou o erro.

Mensagens (dict):
  {"tipo": "carregar"}                       -> {"ok": True, "segundos", "device", "vram_mb", "sampling_rate"}
  {"tipo": "gerar", "pedido": {...}}         -> {"ok": True, "audio", "sampling_rate", "segundos"} ou {"ok": False, "erro"}
  {"tipo": "vram"}                           -> {"ok": True, "vram_mb", "device"}
  {"tipo": "sair"}                           -> encerra
"""

import os
import time
import hashlib
import logging
from pathlib import Path
from typing import Any, Dict, Optional

BASE_DIR = Path(__file__).resolve().parent
PROMPT_CACHE_DIR = BASE_DIR / "cache_prompts"
MODEL_NAME = "k2-fsa/OmniVoice"

logger = logging.getLogger("omnivoice_trabalhador")

PRAZO_CARREGAR_S = 600   # subir o modelo na placa leva 1 a 2 min; 10 min sem resposta é placa ou driver travado
PRAZO_GERAR_MIN_S = 300  # a primeira geração depois de carregar ainda prepara a placa: nunca menos que 5 min
PRAZO_POR_LETRA_S = 0.5  # folga larga: um bloco de 300 letras sai em segundos na placa


def prazo_gerar(pedido: Dict[str, Any]) -> float:
    """Quanto o serviço espera uma geração antes de encerrar o trabalhador (auditoria 11/12: o pedido preso esperava
    para sempre e as novas tentativas entravam na fila atrás dele). Proporcional ao texto (o lote soma os blocos) e aos
    passos de difusão."""
    letras = len(str(pedido.get("text") or "")) + sum(len(str(t)) for t in pedido.get("lote") or [])
    passos = max(1.0, float(pedido.get("num_step") or 16) / 16)
    return max(PRAZO_GERAR_MIN_S, PRAZO_POR_LETRA_S * letras * passos)


def _cache_prompt(model, memoria: Dict[str, Any], ref_audio_path: str, ref_text: Optional[str]):
    """Cache da voz preparada, em memória e em disco (cache_prompts).

    OV-3: a chave principal é o CONTEÚDO do áudio + o texto (a mesma voz em outra pasta é reaproveitada).
    Os arquivos antigos (chave = caminho + data + texto) continuam valendo: são lidos se existirem.
    """
    from omnivoice.models.omnivoice import VoiceClonePrompt
    try:
        mtime = os.path.getmtime(ref_audio_path)
    except Exception:
        mtime = 0
    chave_antiga = hashlib.sha256(f"{ref_audio_path}_{mtime}_{ref_text or ''}".encode("utf-8")).hexdigest()[:16]
    h = hashlib.sha256()
    with open(ref_audio_path, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    h.update(b"|" + (ref_text or "").encode("utf-8"))
    chave = "c_" + h.hexdigest()[:24]
    if chave in memoria:
        logger.info(f"Reutilizando VoiceClonePrompt do cache em memória: {chave}")
        return memoria[chave]
    arquivo = PROMPT_CACHE_DIR / f"{chave}.pt"
    for candidato in (arquivo, PROMPT_CACHE_DIR / f"{chave_antiga}.pt"):
        if candidato.exists():
            try:
                logger.info(f"Carregando VoiceClonePrompt do cache em disco: {candidato.name}")
                prompt = VoiceClonePrompt.load(str(candidato))
                memoria[chave] = prompt
                return prompt
            except Exception as e:
                logger.warning(f"Falha ao carregar prompt em cache ({e}), reextraindo...")
    logger.info(f"Extraindo novo VoiceClonePrompt para {Path(ref_audio_path).name}...")
    t0 = time.time()
    prompt = model.create_voice_clone_prompt(ref_audio=ref_audio_path, ref_text=ref_text or None)
    logger.info(f"VoiceClonePrompt extraído e compilado em {time.time() - t0:.2f}s.")
    try:
        PROMPT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        prompt.save(str(arquivo))
    except Exception as e:
        logger.warning(f"Falha ao persistir prompt em disco: {e}")
    memoria[chave] = prompt
    return prompt


def _gerar(model, memoria, p: Dict[str, Any]):
    import numpy as np
    from omnivoice import OmniVoiceGenerationConfig

    cfg = OmniVoiceGenerationConfig(
        num_step=int(p.get("num_step", 16)),
        guidance_scale=float(p.get("guidance_scale", 2.0)),
        denoise=bool(p.get("denoise", True)),
        preprocess_prompt=bool(p.get("preprocess_prompt", True)),
        postprocess_output=bool(p.get("postprocess_output", True)),
    )
    # OV-3: ajustes nativos do modelo, só quando pedidos (sem eles, o padrão do modelo continua)
    for nome in ("t_shift", "position_temperature", "class_temperature", "layer_penalty_factor",
                 "audio_chunk_duration", "audio_chunk_threshold"):
        if p.get(nome) is not None:
            setattr(cfg, nome, float(p[nome]))
    if p.get("divisao_interna") is False:
        cfg.audio_chunk_threshold = 1e9  # quem divide o texto é o VozLab: o modelo gera o bloco inteiro
    kw: Dict[str, Any] = {"text": p["text"].strip(), "language": p.get("language"), "generation_config": cfg}
    if p.get("speed") is not None and float(p["speed"]) != 1.0:
        kw["speed"] = float(p["speed"])
    if p.get("duration") and float(p["duration"]) > 0:
        kw["duration"] = float(p["duration"])
    if p.get("mode") == "clone":
        ref = p.get("ref_audio_path")
        if not ref or not os.path.exists(ref):
            raise ValueError(f"Áudio de referência não encontrado: {ref}")
        if p.get("usar_cache", True):
            kw["voice_clone_prompt"] = _cache_prompt(model, memoria, ref, p.get("ref_text"))
        else:
            # o painel nativo sempre preparou a voz na hora, sem cache (arquivos enviados são temporários)
            kw["voice_clone_prompt"] = model.create_voice_clone_prompt(ref_audio=ref, ref_text=p.get("ref_text") or None)
    if p.get("instruct") and str(p["instruct"]).strip():
        kw["instruct"] = str(p["instruct"]).strip()
    if p.get("seed") is not None:
        import torch
        torch.manual_seed(int(p["seed"]))  # o sorteio do modelo (gumbel) usa o gerador do torch
    textos = [kw["text"]] + [str(t).strip() for t in (p.get("lote") or []) if str(t).strip()]
    if len(textos) > 1:  # lote: 2 blocos na mesma passada (medido 05/11: 1,7x mais rápido, +150 MB de VRAM)
        n = len(textos)
        kw["text"] = textos
        for k in ("language", "speed", "duration", "instruct", "voice_clone_prompt"):
            if kw.get(k) is not None:
                kw[k] = [kw[k]] * n
        return [np.asarray(a, dtype=np.float32) for a in model.generate(**kw)]
    audio = model.generate(**kw)
    return np.asarray(audio[0], dtype=np.float32)


class Cancelado(Exception):
    pass


BUSCA_CURTA_VRAM_GB = 7.5  # a busca curta escolhe um caminho que usa ~2 GB a mais de VRAM (pico de 5,0 GB contra 3,0 na RX 7600)


def busca_curta(amd: bool, vram_gb: float) -> bool:
    """Busca curta do MIOpen (só na AMD), como nos outros trabalhadores da placa (gpu/render_gpu.py). Cada bloco de um
    roteiro novo tem um tamanho de som novo, e a busca longa a cada tamanho levava ~60% do tempo da voz (48 dos
    78 min num vídeo longo). Medido na RX 7600, 8 blocos novos (139 s de som), mesma semente: 700 s de máquina
    com a busca longa, 290 s com tudo já guardado no banco de buscas e 63 s com a busca curta, com o som igual amostra
    por amostra. Arredondar o tamanho dos blocos para poucos tamanhos não ajudou (107 s) e ficou de fora.
    Tem de valer antes do 1º uso da placa. OMNIVOICE_BUSCA_LONGA=1 volta ao comportamento antigo (para medir).
    shortcut: placa AMD com menos de 7,5 GB fica na busca longa (o pico de VRAM não foi medido nela); medir e baixar
    BUSCA_CURTA_VRAM_GB quando um amigo com placa menor testar."""
    if amd and vram_gb >= BUSCA_CURTA_VRAM_GB and not os.environ.get("OMNIVOICE_BUSCA_LONGA"):
        os.environ.setdefault("MIOPEN_FIND_MODE", "FAST")
        return True
    return False


def ligar_cancelamento(model, verificar) -> None:
    """Cancelamento entre os passos da geração com o OmniVoice oficial (PyPI): cada passo chama o forward do modelo,
    então a verificação vai na frente dele. Antes era um gancho de 4 linhas só na cópia local (OV-3),
    que os amigos da Beta não têm."""
    original = model.forward

    def forward(*a, **k):
        verificar()
        return original(*a, **k)
    model.forward = forward


def principal(conexao, cancelar=None, nivel_log=logging.INFO):
    """Laço do processo filho. `cancelar` (multiprocessing.Event) para a geração entre dois passos."""
    logging.basicConfig(level=nivel_log, format="%(asctime)s [%(levelname)s] [trabalhador] %(message)s")
    import torch
    # B14 (Beta): a variável da placa certa (importar o torch ainda não abre a placa)
    os.environ.setdefault("HIP_VISIBLE_DEVICES" if torch.version.hip else "CUDA_VISIBLE_DEVICES", "0")
    if torch.version.hip and busca_curta(True, torch.cuda.get_device_properties(0).total_memory / 2 ** 30 if torch.cuda.is_available() else 0.0):
        logger.info("Busca curta do MIOpen ligada (placa AMD com 7,5 GB ou mais).")

    model = None
    memoria: Dict[str, Any] = {}
    _passos: list = []  # horário de cada passo do laço (para medir onde o tempo vai)
    MB = 1024 ** 2

    def carregar():
        nonlocal model
        if model is None:
            from omnivoice import OmniVoice
            t0 = time.time()
            if not torch.cuda.is_available():  # regra do PANDORA: nada pesado no processador
                raise RuntimeError("GPU (ROCm/CUDA) indisponível: o OmniVoice não narra na CPU. Confira o driver da placa.")
            logger.info(f"Carregando OmniVoice na GPU ({MODEL_NAME})...")
            # OMNIVOICE_DTYPE=float32: só para medir a memória em float32 (missão das placas); o padrão é float16
            usar32 = os.environ.get("OMNIVOICE_DTYPE") == "float32" or not torch.cuda.is_available()
            dtype = torch.float32 if usar32 else torch.float16
            model = OmniVoice.from_pretrained(
                MODEL_NAME,
                device_map="cuda:0" if torch.cuda.is_available() else "cpu",
                dtype=dtype,
                load_asr=False,  # o Whisper só carrega se uma referência vier sem texto (o próprio modelo cuida)
            )
            if cancelar is not None:
                def _verificar():
                    _passos.append(time.time())
                    if cancelar.is_set():
                        logger.info("Sinal de cancelamento visto entre dois passos: parando.")
                        raise Cancelado("geração cancelada")
                ligar_cancelamento(model, _verificar)
            logger.info(f"Modelo carregado em {time.time() - t0:.2f}s com sucesso ({dtype}).")
        return model

    def info():
        disp = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
        vram = (torch.cuda.memory_allocated() / MB) if torch.cuda.is_available() else 0.0
        return disp, round(vram, 1), torch.cuda.is_available()

    while True:
        try:
            msg = conexao.recv()
        except (EOFError, OSError):
            break
        tipo = msg.get("tipo")
        try:
            if tipo == "sair":
                break
            if tipo == "carregar":
                t0 = time.time()
                m = carregar()
                disp, vram, gpu = info()
                conexao.send({"ok": True, "segundos": round(time.time() - t0, 2), "device": disp, "vram_mb": vram,
                              "gpu_available": gpu, "sampling_rate": m.sampling_rate,
                              "dtype": str(next(m.parameters()).dtype)})
            elif tipo == "vram":
                disp, vram, gpu = info()
                conexao.send({"ok": True, "device": disp, "vram_mb": vram, "gpu_available": gpu,
                              "modelo_carregado": model is not None})
            elif tipo == "gerar":
                t0 = time.time()
                m = carregar()
                _passos.clear()
                try:
                    onda = _gerar(m, memoria, msg["pedido"])
                except Cancelado:
                    logger.info(f"Geração cancelada após {time.time() - t0:.2f}s.")
                    conexao.send({"ok": False, "cancelado": True, "erro": "cancelado",
                                  "segundos": round(time.time() - t0, 2)})
                    continue
                finally:
                    if cancelar is not None:
                        cancelar.clear()
                fim = time.time()
                torch.cuda.empty_cache()  # o revisor Whisper ouve este bloco agora, na mesma placa: sobra para ele o que a geração guardou
                if _passos:
                    logger.info(f"Geração: {len(_passos)} passos de {_passos[0] - t0:.2f}s a {_passos[-1] - t0:.2f}s; "
                                f"som pronto em {fim - t0:.2f}s (o que vem depois do último passo não pode ser "
                                f"cancelado entre passos)")
                conexao.send({"ok": True, "audio": onda, "sampling_rate": m.sampling_rate,
                              "segundos": round(fim - t0, 2),
                              "passos_s": [round(_passos[0] - t0, 2), round(_passos[-1] - t0, 2)] if _passos else None})
            else:
                conexao.send({"ok": False, "erro": f"mensagem desconhecida: {tipo}"})
        except Exception as e:
            logger.error(f"Erro no trabalhador ({tipo}): {e}", exc_info=True)
            try:
                conexao.send({"ok": False, "erro": str(e)})
            except Exception:
                break
