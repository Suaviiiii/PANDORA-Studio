# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Geração do painel OmniVoice dentro do PANDORA (porte do services/omnivoice_painel.py do VozLab).

Mesmo comportamento: voz da biblioteca, do catálogo, de um arquivo enviado na hora, criada por descrição ou automática.
Com pausas ligadas e texto de 2+ blocos, o texto passa pelo divisor v2 (blocos de 220), cada bloco é gerado com
semente base + (idx - 1) e as emendas v2 juntam com as pausas escolhidas e -19 LUFS. Sem pausas, uma ida só.
Os trabalhos ficam em memória (lista "Nesta sessão") e o áudio em cache/omnivoice_painel/. As gerações da tela Voz
(não as da produção, que têm o histórico do projeto) entram também em cache/omnivoice_painel/historico.json.
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import threading
import time
import uuid
from pathlib import Path

import numpy as np
import requests

from ...util import RAIZ, TravaGPU, ffmpeg_exe, gravar_json, ler_json, log
from . import longo, motor, vozes

REFERENCIA_MAX_S = 12.0     # acima disto, corta uma cópia
REFERENCIA_CORTE_S = 10.0   # tamanho alvo da cópia
_trabalhos: dict[str, dict] = {}
_trava_hist = threading.Lock()
HISTORICO_MAX = 200  # gerações guardadas; as mais velhas saem da lista (o áudio vai para a Lixeira)


def _pasta(nome: str) -> Path:
    p = RAIZ / "cache" / nome
    p.mkdir(parents=True, exist_ok=True)
    return p


def emendas_settings(cfg: dict, overrides: dict | None = None) -> dict:
    """Parâmetros da emenda v2 a partir do texto_longo.json (+ pausas da tela). Igual ao VozLab."""
    pausas = dict(cfg.get("pausas_ms") or {})
    volume, emendas = cfg.get("volume") or {}, cfg.get("emendas") or {}
    alvo = volume.get("target_lufs", -19.0)
    overrides = overrides or {}
    for chave, nome in (("pause_oracao_ms", "oracao"), ("pause_frase_ms", "frase"), ("pause_paragrafo_ms", "paragrafo")):
        if overrides.get(chave) is not None:
            pausas[nome] = overrides[chave]
    if overrides.get("target_lufs") is not None:
        alvo = overrides["target_lufs"]
    return {"pausas_ms": pausas, "fade_ms": float(emendas.get("crossfade_ms", 15)),
            "trim_threshold_db": float(emendas.get("trim_threshold_db", -45.0)),
            "trim_margin_ms": float(emendas.get("trim_margin_ms", 40)), "target_lufs": float(alvo),
            "max_gain_db": float(volume.get("max_gain_db", 8.0)), "max_dbtp": float(volume.get("max_dbtp", -1.0)),
            "short_s": float(volume.get("curto_rms_threshold_s", 0.4))}


def salvar_referencia(conteudo: bytes, nome_original: str) -> dict:
    """Áudio enviado na hora: guardado em cache (NÃO entra na biblioteca). Mesmo arquivo de novo = mesmo id."""
    import soundfile as sf

    h = hashlib.sha256(conteudo).hexdigest()[:20]
    destino = _pasta("omnivoice_referencias_avulsas") / f"avulsa_{h}.wav"
    if not destino.exists():
        try:
            onda, sr = sf.read(io.BytesIO(conteudo), dtype="float32", always_2d=False)
        except Exception as e:
            raise ValueError(f"Não consegui ler o áudio '{nome_original}' (use WAV, FLAC ou OGG): {e}") from e
        if onda.ndim > 1:
            onda = onda.mean(axis=1)
        sf.write(str(destino), onda, sr)
    info = sf.info(str(destino))
    return {"id": h, "nome_original": nome_original, "duracao_s": round(info.duration, 2)}


def caminho_referencia_avulsa(ref_id: str) -> Path | None:
    if not ref_id or not ref_id.isalnum():
        return None
    p = _pasta("omnivoice_referencias_avulsas") / f"avulsa_{ref_id}.wav"
    return p if p.exists() else None


def _referencia_curta(caminho: str) -> str | None:
    """Referência de mais de 12 s: uma cópia de ~10 s cortada numa pausa (a original não muda)."""
    import soundfile as sf

    if sf.info(caminho).duration <= REFERENCIA_MAX_S:
        return None
    h = hashlib.sha256(Path(caminho).read_bytes()).hexdigest()[:20]
    destino = _pasta("omnivoice_referencias") / f"ref10_{h}.wav"
    if destino.is_file():
        return str(destino)
    onda, sr = sf.read(caminho, dtype="float32", always_2d=False)
    if onda.ndim > 1:
        onda = onda.mean(axis=1)
    ini, fim, jan = int(8.0 * sr), int(REFERENCIA_CORTE_S * sr), int(0.02 * sr)
    corte = fim
    if fim <= len(onda):  # o trecho mais baixo (pausa) entre 8 e 10 s, em janelas de 20 ms
        energias = [(float(np.sqrt(np.mean(onda[i:i + jan] ** 2))), i) for i in range(ini, fim - jan, jan)]
        if energias:
            corte = min(energias)[1] + jan // 2
    onda = onda[:corte].copy()
    fade = min(int(0.03 * sr), len(onda))
    if fade:
        onda[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    sf.write(str(destino), onda, sr)
    return str(destino)


def _resolver_voz(pedido: dict) -> tuple[str, str | None]:
    origem, ref_txt = pedido.get("origem"), (pedido.get("texto_referencia") or "").strip() or None
    if origem == "biblioteca":
        v, p = vozes.voz(pedido.get("voz_id") or ""), vozes.amostra(pedido.get("voz_id") or "")
        if not v or p is None:
            raise ValueError("A voz escolhida da biblioteca não tem amostra de áudio.")
        caminho, ref_txt = str(p), ref_txt or v.get("reference_text")
    elif origem == "catalogo":
        p = vozes.caminho_catalogo(pedido.get("catalogo_nome") or "")
        if p is None:
            raise ValueError("Voz do catálogo não encontrada.")
        caminho = str(p)
    elif origem == "arquivo":
        p = caminho_referencia_avulsa(pedido.get("referencia_id") or "")
        if p is None:
            raise ValueError("O arquivo enviado não foi encontrado; envie de novo.")
        caminho = str(p)
    else:
        raise ValueError("Escolha de onde vem a voz.")
    curta = _referencia_curta(caminho)
    return (curta, None) if curta else (caminho, ref_txt)  # a cópia curta não bate mais com o texto da inteira


from .longo import Cancelado as _Cancelado  # o mesmo sinal do texto longo: cancelar nunca vira "tentar de novo"


def _gerar_bloco(corpo: dict, trab: dict) -> tuple[np.ndarray, int]:
    import soundfile as sf

    if trab["cancelar"].is_set():
        raise _Cancelado()
    trab["pedido_atual"] = corpo["pedido_id"]
    try:
        r = requests.post(f"{motor.URL}/v2/gerar_bloco", json=corpo, timeout=3600)
    except requests.Timeout:  # auditoria 11/12: sem cancelar, o pedido seguia na fila do motor e a nova tentativa esperava atrás dele
        with contextlib.suppress(requests.RequestException):
            requests.post(f"{motor.URL}/v2/cancelar/{corpo['pedido_id']}", timeout=5)
        raise RuntimeError("o motor OmniVoice não respondeu em 1 hora; o pedido foi cancelado") from None
    finally:
        trab["pedido_atual"] = None
    if r.status_code == 409 or trab["cancelar"].is_set():
        raise _Cancelado()
    if r.status_code != 200:
        raise RuntimeError(f"o motor OmniVoice falhou ({r.status_code}): {r.text[:300]}")
    onda, sr = sf.read(io.BytesIO(r.content), dtype="float32")
    onda = onda.mean(axis=1) if onda.ndim > 1 else onda
    if corpo.get("lote"):  # lote: devolve a lista de ondas, separadas pelos tamanhos do cabeçalho
        cortes = np.cumsum([int(n) for n in r.headers["X-Tamanhos"].split(",")])[:-1]
        return np.split(onda, cortes), int(sr)
    return onda, int(sr)


def _executar(job: str, pedido: dict) -> None:
    trab, t0 = _trabalhos[job], time.time()
    try:  # tudo dentro do try: qualquer falha vira "falhou" na tela, nunca um trabalho parado em "na fila"
        import soundfile as sf

        from .chunked_tts import split_text_into_chunks_v2
        from .emendas_v2 import assemble_v2
        from .texto_longo_defaults import load_texto_longo_config

        trab["situacao"] = "preparando"
        motor.garantir_ligado()
        modo = pedido.get("modo", "clone")
        base = {k: v for k, v in (pedido.get("ajustes") or {}).items() if v is not None}
        base.setdefault("num_step", 16)
        lang = pedido.get("idioma")
        lang = None if (not lang or lang == "auto") else lang  # idioma do TEXTO: divide os blocos e é o que o Whisper confere
        # o motor recebe o idioma FALADO; sem escolha é o do texto. Diferente do texto a fala costuma sair errada (a tela avisa);
        # o sotaque de propósito (persona) vem da VOZ de outro idioma, com texto e fala no mesmo
        base["language"] = str(pedido.get("idioma_falado") or "")[:8] or lang
        base["language"] = {"ar": "arb"}.get(base["language"], base["language"])  # o motor chama o árabe de "arb"; com "ar" falava sem idioma
        if modo == "clone":
            ref, ref_txt = _resolver_voz(pedido)
            base.update(mode="clone", ref_audio_path=ref, ref_text=ref_txt)
        else:
            base.update(mode="design" if (pedido.get("instrucao") or "").strip() else "auto")
        if (pedido.get("instrucao") or "").strip():
            base["instruct"] = pedido["instrucao"].strip()
        semente = base.pop("seed", None)
        texto = pedido["texto"].strip()
        cfg = load_texto_longo_config(vozes.VOZES_DIR)
        pausas = pedido.get("pausas")  # None = sem pausas (uma ida só); {} = Padrão; dict = Curtas/Longas
        blocos = (split_text_into_chunks_v2(texto, max_chars=220, min_chars=cfg.get("min_chunk_chars", 40),
                                            language=(lang or "pt"), as_objects=True, config=cfg)
                  if pausas is not None else [])
        trab["blocos_total"] = max(1, len(blocos))
        trab["situacao"] = "aguardando a placa"
        # uma tarefa pesada por vez na RX 7600; na produção, a etapa de voz já segura a trava (ela não é reentrante)
        with (TravaGPU("OmniVoice (painel do PANDORA)") if trab["trava"] else contextlib.nullcontext()):
            trab["situacao"] = "gerando"
            if blocos:  # texto longo do VozLab: manifesto, retomada, nova tentativa e revisão pelo Whisper
                escolha = {k: bool((pedido.get("revisao") or {}).get(k)) for k in ("revisar", "refazer_sozinho", "voz_com_sotaque")}
                raiz = Path(pedido["pasta_trabalho"]) if pedido.get("pasta_trabalho") else _pasta("omnivoice_longo")
                pasta = raiz / longo.chave(texto, base, semente, pausas, escolha)

                def gerar(t, s, pid):
                    return _gerar_bloco({**base, "text": t, "divisao_interna": False, "seed": s, "pedido_id": pid}, trab)

                def gerar_lote(textos, s, pid):  # 2 blocos na mesma passada da GPU
                    return _gerar_bloco({**base, "text": textos[0], "lote": textos[1:], "divisao_interna": False,
                                         "seed": s, "pedido_id": pid}, trab)

                # lote desligado por padrão: medido em 12/11 na RX 7600 (6 blocos de ~22 s, voz em espanhol, 16 passos), 2 blocos
                # juntos saíram a 5,6x o tempo real e 1 por vez a 1,4-1,9x; "lote_2": true nos ajustes de texto longo religa
                ondas, tipos, sr, man = longo.executar(pasta, blocos, base, semente, lang or "pt", escolha, cfg,
                                                       gerar, trab["cancelar"], lambda d: trab.update(d),
                                                       gerar_lote if cfg.get("lote_2") else None)
                trab["revisao"] = man.get("revisao_resumo")
                trab["manifesto"] = str(pasta / "manifesto.json")
                audio, _ = assemble_v2(ondas, sr, tipos, nivelar=False, **emendas_settings(cfg, pausas))
            else:  # "do modelo": uma ida só, o modelo divide por dentro
                audio, sr = _gerar_bloco({**base, "text": texto, "seed": semente, "pedido_id": f"painel_{job}_1",
                                          "divisao_interna": True}, trab)
                trab["blocos_prontos"] = 1
        destino = _pasta("omnivoice_painel") / f"{job}.wav"
        sf.write(str(destino), np.asarray(audio, dtype=np.float32), sr)
        trab.update(situacao="pronto", arquivo=str(destino), duracao_s=round(len(audio) / sr, 2),
                    segundos=round(time.time() - t0, 1))
        if trab["trava"]:  # só a tela Voz (a produção passa trava=False e guarda no projeto)
            _guardar_historico(job, pedido, trab)
        log(f"  OmniVoice: {len(audio) / sr:.1f} s de áudio em {time.time() - t0:.1f} s ({trab['blocos_total']} bloco(s))")
    except _Cancelado:
        trab.update(situacao="cancelado", segundos=round(time.time() - t0, 1))
    except Exception as e:
        trab.update(situacao="falhou", erro=str(e), segundos=round(time.time() - t0, 1))


def iniciar(pedido: dict, trava: bool = True) -> dict:
    texto = str(pedido.get("texto") or "")
    if not texto.strip() or len(texto) > 50_000:
        raise ValueError("Texto vazio ou com mais de 50.000 caracteres (roteiros maiores são narrados em partes).")
    if pedido.get("modo", "clone") == "clone" and not pedido.get("origem"):
        raise ValueError("Escolha de onde vem a voz.")
    job = uuid.uuid4().hex[:12]
    # poda só os "pronto" antigos: o histórico em disco ainda serve o áudio deles
    prontos = sorted((v["criado_em"], k) for k, v in list(_trabalhos.items()) if v["situacao"] == "pronto")
    for _, k in prontos[:-50]:
        _trabalhos.pop(k, None)
    _trabalhos[job] = {"id": job, "situacao": "na_fila", "criado_em": time.time(), "blocos_total": None,
                       "blocos_prontos": 0, "erro": None, "pedido_atual": None, "texto": texto[:200],
                       "modo": pedido.get("modo"), "cancelar": threading.Event(), "trava": trava}
    threading.Thread(target=_executar, args=(job, pedido), name=f"omnivoice_{job}", daemon=True).start()
    return {"id": job}


def estado(job: str) -> dict | None:
    t = _trabalhos.get(job)
    if not t:
        return None
    return {k: v for k, v in t.items() if k not in ("arquivo", "cancelar", "trava", "manifesto")} | {"tem_audio": bool(t.get("arquivo"))}


def arquivo(job: str) -> str | None:
    if (_trabalhos.get(job) or {}).get("arquivo"):
        return _trabalhos[job]["arquivo"]
    a = (_do_historico(job) or {}).get("arquivo")  # geração de antes de reabrir o PANDORA
    return a if a and Path(a).is_file() else None


def _historico_arq() -> Path:
    return _pasta("omnivoice_painel") / "historico.json"


def _guardar_historico(job: str, pedido: dict, trab: dict) -> None:
    with _trava_hist:
        h = [x for x in (ler_json(_historico_arq(), []) or []) if x.get("id") != job]
        h.insert(0, {"id": job, "quando": time.strftime("%Y-%m-%d %H:%M"), "texto": trab["texto"], "modo": trab.get("modo"),
                     "voz": pedido.get("voz_id") or pedido.get("catalogo_nome") or pedido.get("origem") or pedido.get("modo"),
                     "voz_nome": _nome_voz(pedido),  # gravado: a voz pode sair da biblioteca depois
                     "duracao_s": trab.get("duracao_s"), "segundos": trab.get("segundos"), "blocos_total": trab.get("blocos_total"),
                     "arquivo": trab.get("arquivo"), "manifesto": trab.get("manifesto"), "pedido": pedido})
        velhos = h[HISTORICO_MAX:]
        gravar_json(_historico_arq(), h[:HISTORICO_MAX])
    for x in velhos:
        _apagar_audio(x)


def _do_historico(job: str) -> dict | None:
    return next((x for x in (ler_json(_historico_arq(), []) or []) if x.get("id") == job), None)


def _nome_voz(pedido: dict, nomes: dict | None = None) -> str:
    """Nome da voz de uma geração, para o histórico. Sem dado para saber, "voz não registrada" (nunca inventa)."""
    modo, origem = pedido.get("modo") or "clone", pedido.get("origem")
    if modo == "design":
        return "criada por descrição"
    if modo == "auto":
        return "automática"
    if origem == "biblioteca" and pedido.get("voz_id"):
        nome = nomes.get(pedido["voz_id"]) if nomes is not None else (vozes.voz(pedido["voz_id"]) or {}).get("name")
        return nome or "voz não registrada"
    if origem == "catalogo" and pedido.get("catalogo_nome"):
        return pedido["catalogo_nome"]
    if origem == "arquivo":
        return "áudio enviado"
    return "voz não registrada"


def historico() -> list[dict]:
    """Gerações da tela Voz, a mais nova primeiro (sem o pedido inteiro, que pode ter 50.000 caracteres)."""
    h = ler_json(_historico_arq(), []) or []
    nomes = {v["id"]: v["name"] for v in vozes.perfis()} if any(not x.get("voz_nome") for x in h) else {}
    return [{k: v for k, v in x.items() if k not in ("pedido", "arquivo", "manifesto")}
            | {"voz_nome": x.get("voz_nome") or _nome_voz(x.get("pedido") or {}, nomes),
               "tem_audio": bool(x.get("arquivo") and Path(x["arquivo"]).is_file()), "tem_blocos": bool(x.get("manifesto"))}
            for x in h]


def _apagar_audio(x: dict) -> None:
    from ...servidor.rotas_pastas import lixeira
    a = Path(x.get("arquivo") or "")
    for p in (a, a.with_suffix(".mp3")):
        if a.name and p.is_file() and p.parent.resolve() == _pasta("omnivoice_painel").resolve():  # nunca fora da pasta do painel
            lixeira(p)


def excluir(job: str) -> dict:
    """Tira a geração do histórico; o áudio vai para a Lixeira do Windows (os blocos do texto longo ficam, para refazer)."""
    with _trava_hist:
        h = ler_json(_historico_arq(), []) or []
        x = next((y for y in h if y.get("id") == job), None)
        if not x:
            raise ValueError("Geração não encontrada.")
        gravar_json(_historico_arq(), [y for y in h if y.get("id") != job])
    _apagar_audio(x)
    return {"excluida": job}


def blocos(job: str) -> dict:
    """Os blocos do texto longo de uma geração (do manifesto), para ouvir e refazer um por um."""
    man = _manifesto(job)
    return {"id": job, "estado": man.get("estado"), "blocos": [
        {"idx": b["idx"], "texto": b["texto"], "estado": b["estado"], "duracao": b.get("duracao"),
         "ouvir": bool((b.get("revisao") or {}).get("motivos")), "refeito": bool((b.get("revisao") or {}).get("refeito"))}
        for b in man["blocos"]]}


def _arq_manifesto(job: str) -> Path:
    a = (_trabalhos.get(job) or {}).get("manifesto") or (_do_historico(job) or {}).get("manifesto")
    if not a or not Path(a).is_file():
        raise ValueError("Esta geração não tem blocos guardados (só o texto longo, com pausas, gera blocos).")
    return Path(a)


def _manifesto(job: str) -> dict:
    import json
    return json.loads(_arq_manifesto(job).read_text(encoding="utf-8"))


def caminho_bloco(job: str, idx: int) -> Path | None:
    b = next((b for b in _manifesto(job)["blocos"] if b["idx"] == idx and b.get("arquivo")), None)
    p = _arq_manifesto(job).parent / b["arquivo"] if b else None
    return p if p and p.is_file() else None


def refazer(job: str, idxs: list[int]) -> dict:
    """Refaz só os blocos escolhidos (semente nova) e remonta o áudio: é a mesma retomada do texto longo, com esses blocos
    voltando a "pendente". Sem blocos escolhidos, só remonta. Devolve o trabalho novo (o antigo fica no histórico)."""
    import json
    h = _do_historico(job)
    if not h or not h.get("pedido"):
        raise ValueError("Geração não encontrada no histórico.")
    arq = _arq_manifesto(job)
    man = json.loads(arq.read_text(encoding="utf-8"))
    if any(i not in {b["idx"] for b in man["blocos"]} for i in idxs):
        raise ValueError("Bloco inválido.")
    for b in man["blocos"]:
        if b["idx"] in idxs:
            base = b.get("semente_usada") if b.get("semente_usada") is not None else b.get("semente")
            b.update(estado="pendente", semente=(base or 0) + 7919)  # outra semente: a mesma daria o mesmo som
            b.pop("revisao", None)
    arq.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    # mesmo pedido = mesma pasta de blocos (longo.chave): só os pendentes são gerados de novo
    return iniciar({**h["pedido"], "pasta_trabalho": str(arq.parent.parent)})


def cancelar(job: str) -> bool:
    t = _trabalhos.get(job)
    if not t or t["situacao"] not in ("na_fila", "preparando", "aguardando a placa", "gerando"):
        return False
    t["cancelar"].set()
    if t.get("pedido_atual"):  # para o bloco que está na placa (o motor encerra o trabalhador em até 3 s)
        try:
            requests.post(f"{motor.URL}/v2/cancelar/{t['pedido_atual']}", timeout=3)
        except requests.RequestException:
            pass
    t["situacao"] = "cancelado"
    return True


def mp3(job: str) -> Path | None:
    """'MP3 junto': o WAV gerado convertido (codificação de áudio, leve; não há codificador de MP3 na placa)."""
    import subprocess

    wav = arquivo(job)
    if not wav:
        return None
    destino = Path(wav).with_suffix(".mp3")
    if not destino.exists():
        subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-i", wav, "-codec:a", "libmp3lame", "-q:a", "2",
                        str(destino)], check=True, timeout=600)
    return destino


def esperar(job: str, aviso=None) -> dict:
    """Para a produção (mesmo processo): espera o trabalho terminar, avisando o andamento por bloco."""
    ultimo = None
    while True:
        e = estado(job)
        marca = (e["situacao"], e.get("blocos_prontos"))
        if aviso and marca != ultimo:
            aviso(e)
            ultimo = marca
        if e["situacao"] in ("pronto", "falhou", "cancelado"):
            return e
        time.sleep(2)
