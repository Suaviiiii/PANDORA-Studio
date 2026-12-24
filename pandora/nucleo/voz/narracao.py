# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Etapa VOZ: narração pelo VozLab (OmniVoice/Voicebox local) com Edge TTS de reserva.

Depois de gerada, a narração é normalizada (volume) e tem silêncios longos
encurtados. Só então ela é "congelada": todos os tempos (legenda, cenas) são
medidos sobre esse arquivo final, então não há deslocamento de camadas depois.
"""
from __future__ import annotations

import asyncio
import re
import time
from pathlib import Path

import requests

from ..config import cfg
from ..audio_ffmpeg import normalizar_narracao
from ..util import TravaGPU, gravar_json, ler_json, log, run_ffmpeg, sha_arquivo


class VozIndisponivel(RuntimeError):
    pass


class VozSemRede(VozIndisponivel):
    """Falha passageira (rede caiu, prazo estourou, servidor 5xx): vale uma nova tentativa. Chave, crédito e cota
    (401, 402, 403, 429) continuam VozIndisponivel comum e sobem na hora."""


def erro_de_resposta(status: int, msg: str) -> VozIndisponivel:
    return (VozSemRede if status >= 500 else VozIndisponivel)(msg)


def com_nova_tentativa(fazer, *args):
    """UMA nova tentativa, só para VozSemRede (decide pelo tipo do erro, não pelo texto)."""
    try:
        return fazer(*args)
    except VozSemRede as e:
        log(f"  {str(e)[:120]}; tentando de novo em 5 s")
        time.sleep(5)
        return fazer(*args)


# ---------- VozLab ----------

def vozlab_ok() -> bool:
    """OmniVoice interno pronto (motor copiado + Python com ROCm). O VozLab não precisa estar aberto."""
    from .omnivoice import motor
    return motor.instalado()


def _vozlab_aberto() -> bool:
    """Só para os outros motores do VozLab (modo 'voicebox'), que continuam no programa dele."""
    try:
        return requests.get(cfg()["vozlab_url"] + "/health", timeout=3).ok
    except requests.RequestException:
        return False


def vozlab_perfis() -> list[dict]:
    from .omnivoice import vozes
    return vozes.perfis()


def _vozlab_gerar(texto: str, destino, perfil: str) -> dict:
    url = cfg()["vozlab_url"]
    corpo = {"profile_id": perfil, "text": texto, "language": "pt", "normalize": True}
    if cfg().get("vozlab_engine"):
        corpo["engine"] = cfg()["vozlab_engine"]
    r = requests.post(url + "/generate", json=corpo, timeout=60)
    if not r.ok:
        raise VozIndisponivel(f"VozLab recusou: {r.status_code} {r.text[:300]}")
    gid = r.json()["id"]
    log(f"  VozLab gerando (id {gid[:8]}); textos longos levam alguns minutos")
    inicio, ultimo = time.time(), ""
    fora_desde = None
    while True:
        time.sleep(4)
        try:
            h = requests.get(f"{url}/history/{gid}", timeout=15).json()
            fora_desde = None
        except requests.RequestException:
            # o servidor do VozLab caiu (ex.: falta de memória ao carregar o modelo); espera voltar
            fora_desde = fora_desde or time.time()
            if time.time() - fora_desde > 180:
                raise VozIndisponivel(
                    "O VozLab caiu no meio da narração e não voltou em 3 minutos. Veja o log em "
                    "%APPDATA%\\sh.voicebox.app\\logs\\vozlab.log, reabra o VozLab e rode: "
                    "python -m pandora retomar <projeto> --forcar voz")
            if int(time.time() - fora_desde) % 30 < 4:
                log("  VozLab fora do ar; aguardando voltar (até 3 min)")
            continue
        st = h.get("status") or "completed"
        if st != ultimo:
            log(f"  VozLab: {st}")
            ultimo = st
        if st == "completed":
            break
        if st == "failed":
            raise VozIndisponivel(f"VozLab falhou: {h.get('error')}")
        if time.time() - inicio > 3 * 3600:
            raise VozIndisponivel("VozLab passou de 3 h sem concluir")
    a = requests.get(f"{url}/audio/{gid}", timeout=120)
    a.raise_for_status()
    orig = destino.with_suffix(".vozlab")
    orig.write_bytes(a.content)
    run_ffmpeg(["-i", str(orig), "-c:a", "pcm_s16le", str(destino)])  # só garante WAV 16 bits; reamostra na GPU
    return {"provedor": "vozlab", "perfil": perfil, "geracao_id": gid, "engine": h.get("engine")}


# ---------- OmniVoice (pelo VozLab) ----------

def pedido_omnivoice(texto: str, perfil: str | None, vc: dict | None) -> dict:
    """Corpo de /omnivoice/painel/gerar a partir das escolhas da aba Voz (clonar, criar ou automática)."""
    vc = vc or {}
    modo = vc.get("modo") or "clone"
    corpo = {"modo": modo, "texto": texto, "idioma": vc.get("idioma") or "pt", "idioma_falado": vc.get("idioma_falado") or None, "ajustes": vc.get("ajustes") or None,
             "pausas": PAUSAS.get(vc.get("pausas") or "padrao", {}),
             # texto longo do VozLab: o Whisper ouve cada bloco e refaz o que sair errado (padrão ligado na produção)
             "revisao": vc.get("revisao") or {"revisar": True, "refazer_sozinho": True, "voz_com_sotaque": False}}
    if modo == "clone":
        origem = vc.get("origem") or "biblioteca"
        corpo["origem"] = origem
        corpo[{"biblioteca": "voz_id", "catalogo": "catalogo_nome", "arquivo": "referencia_id"}[origem]] = vc.get("voz_id") or perfil
        if origem == "biblioteca":  # voz própria traz o ajuste aprovado (ex.: Pandora 0,90 × 32 passos, guia 1,5)
            from .omnivoice import vozes
            v = vozes.voz(vc.get("voz_id") or perfil or "") or {}
            corpo["ajustes"] = corpo["ajustes"] or v.get("ajustes") or None
            if v.get("sem_exclamacao"):  # a exclamação faz essa voz arranhar no agudo (teste de escuta)
                corpo["texto"] = re.sub(r"!+", ".", re.sub(r"\?!+", "?", corpo["texto"]))
        corpo["texto_referencia"] = vc.get("texto_referencia") or None
    elif modo == "design":
        corpo["instrucao"] = vc.get("instrucao") or None
        if not corpo["instrucao"]:
            corpo["modo"] = "auto"
    if vc.get("semente_extra"):  # bloco ao vivo reprovado: mesma voz e ajustes, outra semente (pandora/nucleo/producao/blocos.py)
        aj = dict(corpo["ajustes"] or {})
        corpo["ajustes"] = {**aj, "seed": int(aj.get("seed") or 0) + int(vc["semente_extra"])}
    return corpo


# mesmas pausas do painel do VozLab; None = "do modelo" (uma ida só, o modelo divide por dentro)
PAUSAS = {"curtas": {"pause_oracao_ms": 90, "pause_frase_ms": 180, "pause_paragrafo_ms": 450}, "padrao": {},
          "longas": {"pause_oracao_ms": 160, "pause_frase_ms": 350, "pause_paragrafo_ms": 900}, "modelo": None}


def voz_usada(perfil: str | None, vc: dict | None) -> dict:
    """A voz que foi de fato ao motor (o mesmo id do pedido_omnivoice), para o histórico e as telas: trocar a voz do
    projeto não pode deixar o rótulo com o perfil padrão antigo (achado do Chefão 2)."""
    vc = vc or {}
    modo = vc.get("modo") or "clone"
    if modo != "clone":
        return {"perfil": None, "voz_nome": "voz criada por descrição" if modo == "design" and vc.get("instrucao") else "voz automática"}
    vid = vc.get("voz_id") or perfil
    nome = None
    if (vc.get("origem") or "biblioteca") == "biblioteca" and vid:
        from .omnivoice import vozes
        nome = (vozes.voz(vid) or {}).get("name")
    return {"perfil": vid, "voz_nome": nome or vid}


def _omnivoice_gerar(texto: str, destino, perfil: str, vc: dict | None = None) -> dict:
    """Clona a voz com o OmniVoice interno do PANDORA: liga o motor, aloca o modelo na GPU (~2 GB) e gera em blocos."""
    from .omnivoice import motor, painel
    try:
        motor.garantir_ligado()
    except RuntimeError as e:
        raise VozIndisponivel(str(e))
    st = motor.status()
    carregou = not st.get("model_loaded")  # se fui eu que carreguei, libero a placa no fim (Whisper e render vêm depois)
    if carregou:
        log("  alocando o modelo OmniVoice na GPU")
        r = motor.controle("load")
        if not r.get("ok", True) or r.get("status") == "offline":
            raise VozIndisponivel(f"OmniVoice não carregou na GPU: {str(r.get('detail') or r)[:300]}")
    st = motor.status()
    log(f"  OmniVoice na {st.get('device')}, {st.get('vram_used_mb', 0):.0f} MB de VRAM")
    try:
        # manifesto no projeto: faltou luz, rodar a etapa de novo continua do bloco onde parou
        pedido = {**pedido_omnivoice(texto, perfil, vc), "pasta_trabalho": str(destino.parent / "omnivoice_longo")}
        job = painel.iniciar(pedido, trava=False)["id"]  # a etapa já segura a trava da GPU
    except ValueError as e:
        raise VozIndisponivel(f"OmniVoice recusou: {e}")
    e = painel.esperar(job, aviso=lambda x: log(f"  OmniVoice: {x['situacao']} {x.get('blocos_prontos') or 0}/"
                                                f"{x.get('blocos_total') or '?'} blocos"))
    if e["situacao"] != "pronto":
        raise VozIndisponivel(f"OmniVoice {e['situacao']}: {e.get('erro')}")
    if carregou:
        try:
            motor.controle("unload")
            log("  OmniVoice liberado da GPU")
        except Exception as erro:  # não liberar só deixa a placa ocupada; a narração já está pronta (não usar "e": é o resultado)
            log(f"  não consegui liberar o OmniVoice da GPU: {str(erro)[:120]}")
    rev = e.get("revisao") or {}
    if rev.get("marcados"):
        log(f"  revisão Whisper: ouça os blocos {', '.join(map(str, rev['marcados']))} (marcados como fora da curva ou com falha)")
    run_ffmpeg(["-i", painel.arquivo(job), "-c:a", "pcm_s16le", str(destino)])  # só garante WAV 16 bits; reamostra na GPU
    return {"provedor": "vozlab_omnivoice", **voz_usada(perfil, vc), "job": job, "geracao_s": e.get("segundos"),
            "blocos": e.get("blocos_total"), "revisao": rev}


LIMITE_PEDIDO = 45_000  # o painel do VozLab aceita 50.000 caracteres por pedido; roteiros maiores vão em partes


def partes_do_texto(texto: str, limite: int = LIMITE_PEDIDO, medida=len) -> list[str]:
    """Divide nos parágrafos (ou frases) sem cortar palavra; nada do texto se perde. `medida` mede cada pedaço (padrão:
    caracteres)."""
    if medida(texto) <= limite:
        return [texto]
    blocos = [b for b in re.split(r"\n\s*\n", texto) if b.strip()]
    # shortcut: uma frase sozinha maior que o limite (sem .!?… nem 。！？) vai inteira; cortar em 、/vírgula se um dia aparecer
    blocos = [f for b in blocos for f in (re.split(r"(?<=[.!?…])\s+|(?<=[。！？])", b) if medida(b) > limite else [b]) if f]  # japonês: sem espaço depois do 。
    partes, atual = [], ""
    for b in blocos:
        if atual and medida(atual) + medida(b) + 2 > limite:
            partes.append(atual)
            atual = ""
        atual = (atual + "\n\n" + b).strip() if atual else b.strip()
    if atual:
        partes.append(atual)
    return partes


def narrar_em_partes(texto: str, destino, gerar, limite: int = LIMITE_PEDIDO, voz: str = "", medida=len) -> dict:
    """Narra em partes e junta. Na retomada, a parte já narrada só é reaproveitada se o texto dela e a voz (`voz`) são os
    mesmos (áudio velho com texto novo e, com todas reaproveitadas, info vazia caía em KeyError 'provedor')."""
    from ..util import sha
    partes = partes_do_texto(texto, limite, medida)
    if len(partes) == 1:
        return com_nova_tentativa(gerar, texto, destino)
    log(f"  roteiro com {len(texto)} caracteres: narrando em {len(partes)} partes")
    arquivos, info = [], {}
    for k, parte in enumerate(partes, 1):
        arq = destino.with_name(f"{destino.stem}_parte{k}.wav")
        marca, chave = arq.with_suffix(".json"), sha(f"{voz}|{parte}")
        guardado = ler_json(marca) or {} if arq.exists() else {}
        if guardado.get("chave") == chave and guardado.get("info"):  # retomada: parte igual já narrada não é refeita
            info = info or guardado["info"]
        else:
            log(f"  parte {k}/{len(partes)} ({len(parte)} caracteres)")
            info = com_nova_tentativa(gerar, parte, arq)
            gravar_json(marca, {"chave": chave, "info": info})
        arquivos.append(arq)
    lista = destino.with_name("partes.txt")
    lista.write_text("".join(f"file '{a.name}'\n" for a in arquivos), encoding="utf-8")
    run_ffmpeg(["-f", "concat", "-safe", "0", "-i", str(lista), "-c:a", "pcm_s16le", str(destino)])  # só junta PCM
    return {**info, "partes": len(partes)}


# ---------- Fish Audio (voz na nuvem) ----------
# docs.fish.audio (14/11): POST /v1/tts, chave em "Authorization: Bearer", o modelo no cabeçalho "model"; nome fora da
# lista cai calado no s2.1-pro (pago). A voz é a mesma da clonagem local: a amostra da biblioteca vai junto no pedido
# (clonagem sem modelo salvo na conta), em MessagePack, que é o formato que a API aceita para áudio dentro do pedido.
FISH_URL = "https://api.fish.audio/v1/tts"
FISH_MODELOS = ("s1", "s2-pro", "s2.1-pro", "s2.1-pro-free", "drama-3")
FISH_LIMITE = 4000  # caracteres por pedido (em parágrafos inteiros): pedido menor volta mais rápido e falha sozinho


def fish_liberada(hoje: str | None = None) -> str | None:
    """None se a Fish pode narrar; senão o motivo, que vira pendência visível (nunca outra voz calada)."""
    c = cfg()
    if not str(c.get("fish_chave") or "").strip():
        return "FISH_SEM_CHAVE: a voz Fish Audio não tem chave em Configurar APIs (fish_chave). Ponha a chave ou escolha outra voz."
    modelo = str(c.get("fish_modelo") or "")
    if modelo not in FISH_MODELOS:
        return (f"FISH_MODELO: '{modelo}' não é um modelo da Fish Audio ({', '.join(FISH_MODELOS)}). Com um nome que ela não "
                "conhece, a Fish narra no s2.1-pro, que é pago. Corrija fish_modelo em Configurar APIs.")
    ate = str(c.get("fish_ate") or "")
    if ate and (hoje or time.strftime("%Y-%m-%d")) > ate:
        return (f"FISH_PRAZO: a voz Fish Audio ({modelo}) estava liberada até {ate}. Depois disso ela é recusada para não "
                "gastar crédito pago. Escolha outra voz ou mude fish_ate em Configurar APIs.")
    return None


def _msgpack(o) -> bytes:
    """MessagePack (msgpack.org) do que o pedido da Fish usa: dict, lista, texto, bytes, número, sim/não e nulo."""
    import struct
    if o is None or isinstance(o, bool):
        return {None: b"\xc0", False: b"\xc2", True: b"\xc3"}[o]
    if isinstance(o, int):
        return bytes([o]) if 0 <= o < 128 else b"\xd3" + struct.pack(">q", o)
    if isinstance(o, float):
        return b"\xcb" + struct.pack(">d", o)
    if isinstance(o, str):
        b = o.encode("utf-8")
        n = len(b)
        return (bytes([0xA0 | n]) if n < 32 else b"\xd9" + bytes([n]) if n < 256 else b"\xda" + struct.pack(">H", n) if n < 65536
                else b"\xdb" + struct.pack(">I", n)) + b
    if isinstance(o, (bytes, bytearray)):
        n = len(o)
        return (b"\xc4" + bytes([n]) if n < 256 else b"\xc5" + struct.pack(">H", n) if n < 65536 else b"\xc6" + struct.pack(">I", n)) + bytes(o)
    if isinstance(o, (list, tuple)):
        n = len(o)
        return (bytes([0x90 | n]) if n < 16 else b"\xdc" + struct.pack(">H", n)) + b"".join(_msgpack(x) for x in o)
    if isinstance(o, dict):
        n = len(o)
        return (bytes([0x80 | n]) if n < 16 else b"\xde" + struct.pack(">H", n)) + b"".join(_msgpack(k) + _msgpack(v) for k, v in o.items())
    raise TypeError(f"MessagePack: tipo {type(o).__name__}")


def _fish_gerar(texto: str, destino, perfil: str | None, vc: dict | None) -> dict:
    """Narra na Fish Audio com a voz escolhida na tela de Voz (a mesma amostra da clonagem local)."""
    from .omnivoice import painel
    motivo = fish_liberada()
    if motivo:
        raise VozIndisponivel(motivo)
    c, vc = cfg(), vc or {}
    try:
        ref, ref_txt = painel._resolver_voz(pedido_omnivoice("", perfil, vc))
    except ValueError as e:
        raise VozIndisponivel(f"FISH_SEM_VOZ: {e}")
    corpo = {"text": texto, "references": [{"audio": Path(ref).read_bytes(), "text": ref_txt or ""}], "format": "wav",
             "latency": "normal", "normalize": True, "chunk_length": 300}
    if vc.get("idioma") and vc["idioma"] != "auto":
        corpo["language"] = vc["idioma"]  # só a leitura de números e datas por extenso
    t0 = time.time()
    try:
        r = requests.post(FISH_URL, data=_msgpack(corpo), timeout=900, headers={
            "Authorization": f"Bearer {c['fish_chave']}", "model": c["fish_modelo"], "Content-Type": "application/msgpack"})
    except requests.RequestException as e:
        raise VozSemRede(f"FISH_FORA: a Fish Audio não respondeu ({type(e).__name__}: {str(e)[:120]})")
    if r.status_code != 200:  # 401 chave, 402 sem crédito, 503 serviço: pendência, nunca outra voz calada
        raise erro_de_resposta(r.status_code, f"FISH_RECUSOU: a Fish Audio respondeu {r.status_code}: {r.text[:200]}")
    bruto = destino.with_suffix(".fish.wav")
    bruto.write_bytes(r.content)
    run_ffmpeg(["-i", str(bruto), "-c:a", "pcm_s16le", str(destino)])  # só garante WAV 16 bits; reamostra na GPU
    seg = round(time.time() - t0, 1)
    log(f"  Fish Audio ({c['fish_modelo']}): {len(texto)} caracteres em {seg} s")
    return {"provedor": "fish_audio", "modelo": c["fish_modelo"], **voz_usada(perfil, vc), "geracao_s": seg}


# ---------- ElevenLabs (voz na nuvem, API oficial) ----------
# api.elevenlabs.io/v1: chave no cabeçalho "xi-api-key"; GET /voices lista as vozes da conta; POST /text-to-speech/<voz>
# devolve MP3. A voz é uma das vozes da conta do usuário (não a amostra da biblioteca do PANDORA, como na Fish).
ELEVEN_URL = "https://api.elevenlabs.io/v1"
ELEVEN_MODELOS = ("eleven_multilingual_v2", "eleven_v3", "eleven_flash_v2_5", "eleven_turbo_v2_5")
ELEVEN_LIMITE = 2500  # caracteres por pedido (em parágrafos inteiros): abaixo do limite de todos os modelos da lista


def eleven_liberada() -> str | None:
    """None se a ElevenLabs pode narrar; senão o motivo, que vira pendência visível (nunca outra voz calada)."""
    c = cfg()
    if not str(c.get("eleven_chave") or "").strip():
        return "ELEVEN_SEM_CHAVE: a voz ElevenLabs não tem chave em Conexões → Vozes por API. Ponha a chave ou escolha outra voz."
    if c.get("eleven_modelo") not in ELEVEN_MODELOS:
        return f"ELEVEN_MODELO: '{c.get('eleven_modelo')}' não é um modelo da lista ({', '.join(ELEVEN_MODELOS)}). Corrija em Conexões."
    return None


def _eleven_erro(r) -> str:
    """Motivo legível de uma resposta de erro (sem crédito, chave recusada, outro)."""
    try:
        d = r.json().get("detail")
    except ValueError:
        d = None
    status, msg = (d.get("status"), d.get("message")) if isinstance(d, dict) else (None, d or r.text)
    if status == "quota_exceeded" or r.status_code == 402:
        return f"ELEVEN_SEM_CREDITO: a conta da ElevenLabs está sem créditos ({str(msg)[:160]}). Recarregue ou escolha outra voz."
    if r.status_code == 401:
        return f"ELEVEN_CHAVE: a ElevenLabs recusou a chave ({str(msg)[:160]}). Confira a chave em Conexões → Vozes por API."
    return f"ELEVEN_RECUSOU: a ElevenLabs respondeu {r.status_code}: {str(msg)[:200]}"


def eleven_vozes() -> list[dict]:
    """As vozes da conta (para escolher no projeto). Erro vira ValueError com o motivo, para a tela mostrar."""
    if not str(cfg().get("eleven_chave") or "").strip():
        raise ValueError("Ponha a chave da ElevenLabs em Conexões → Vozes por API.")
    try:
        r = requests.get(f"{ELEVEN_URL}/voices", headers={"xi-api-key": cfg()["eleven_chave"]}, timeout=30)
    except requests.RequestException as e:
        raise ValueError(f"A ElevenLabs não respondeu ({type(e).__name__}).")
    if r.status_code != 200:
        raise ValueError(_eleven_erro(r).split(": ", 1)[-1])
    return [{"id": v.get("voice_id"), "nome": v.get("name"), "categoria": v.get("category"),
             "detalhes": ", ".join(str(x) for x in (v.get("labels") or {}).values() if x)[:80], "amostra": v.get("preview_url")}
            for v in r.json().get("voices", []) if v.get("voice_id")]


def _eleven_gerar(texto: str, destino, voz: dict | None) -> dict:
    """Narra na ElevenLabs com a voz da conta escolhida no projeto (voz_eleven: {"id", "nome"})."""
    motivo = eleven_liberada()
    if motivo:
        raise VozIndisponivel(motivo)
    voz, c = voz or {}, cfg()
    if not voz.get("id"):
        raise VozIndisponivel("ELEVEN_SEM_VOZ: escolha uma voz da ElevenLabs na etapa Voz do projeto.")
    t0 = time.time()
    try:
        r = requests.post(f"{ELEVEN_URL}/text-to-speech/{voz['id']}", params={"output_format": "mp3_44100_128"}, timeout=600,
                          headers={"xi-api-key": c["eleven_chave"], "Content-Type": "application/json"},
                          json={"text": texto, "model_id": c["eleven_modelo"]})
    except requests.RequestException as e:
        raise VozSemRede(f"ELEVEN_FORA: a ElevenLabs não respondeu ({type(e).__name__}: {str(e)[:120]})")
    if r.status_code != 200:  # sem crédito, chave, voz apagada: pendência, nunca outra voz calada
        raise erro_de_resposta(r.status_code, _eleven_erro(r))
    mp3 = destino.with_suffix(".eleven.mp3")
    mp3.write_bytes(r.content)
    run_ffmpeg(["-i", str(mp3), "-c:a", "pcm_s16le", str(destino)])  # só decodifica; reamostra na GPU
    seg = round(time.time() - t0, 1)
    log(f"  ElevenLabs ({c['eleven_modelo']}, {voz.get('nome') or voz['id']}): {len(texto)} caracteres em {seg} s")
    return {"provedor": "elevenlabs", "modelo": c["eleven_modelo"], "voz_id": voz["id"], "voz_nome": voz.get("nome"), "geracao_s": seg}


# ---------- Google Cloud Text-to-Speech (voz na nuvem, API oficial) ----------
# texttospeech.googleapis.com/v1 (04/12/2026): chave no cabeçalho "x-goog-api-key"; GET /voices?languageCode= lista as
# vozes; POST /text:synthesize devolve o áudio em base64 (LINEAR16 = WAV com cabeçalho). Cobrado na conta Google Cloud
# da pessoa (faturamento ativo; cota grátis por mês e depois cobra sozinho): a tela avisa antes, o PANDORA não paga nada.
GOOGLE_URL = "https://texttospeech.googleapis.com/v1"
GOOGLE_IDIOMA = "pt-BR"
GOOGLE_LIMITE = 2400  # o Google aceita até 5000 bytes por pedido; letra com acento ocupa 2 bytes, então 2400 caracteres cabem


def google_medida(s: str) -> int:
    """O limite do Google é em bytes: japonês ocupa 3 por letra (2400 letras = 7200 bytes, recusado). Medida
    >= metade dos bytes, então 2400 garante <= 4800 bytes; no português (<= 2 bytes por letra) é a contagem de sempre."""
    return max(len(s), (len(s.encode("utf-8")) + 1) // 2)


GOOGLE_VOZ = re.compile(r"[a-z]{2,3}-[A-Z]{2}-[A-Za-z0-9-]{1,60}")  # ex.: pt-BR-Chirp3-HD-Achernar, pt-BR-Neural2-A
_GOOGLE_FAMILIA = (("Chirp3-HD", "Chirp 3 HD"), ("Chirp-HD", "Chirp HD"), ("Studio", "Studio"), ("Neural2", "Neural2"),
                   ("Wavenet", "WaveNet"), ("Standard", "Standard"))
_GOOGLE_GENERO = {"FEMALE": "feminina", "MALE": "masculina", "NEUTRAL": "neutra"}


def google_liberada() -> str | None:
    """None se a voz do Google pode narrar; senão o motivo, que vira pendência visível (nunca outra voz calada)."""
    if not str(cfg().get("google_tts_chave") or "").strip():
        return "GOOGLE_SEM_CHAVE: a voz do Google não tem chave em Conexões → Vozes por API. Ponha a chave ou escolha outra voz."
    return None


def _google_erro(r) -> str:
    """Motivo legível de uma resposta de erro do Google (chave, API desligada, faturamento, cota, outro)."""
    try:
        e = r.json().get("error") or {}
    except (ValueError, AttributeError):
        e = {}
    msg = str(e.get("message") or r.text or "")[:200]
    tudo = f"{e.get('status')} {e.get('details')} {msg}"
    if "API_KEY_INVALID" in tudo or "API key not valid" in tudo:
        return "GOOGLE_CHAVE: o Google recusou a chave. Confira a chave em Conexões → Vozes por API."
    if "API keys are not supported" in tudo or r.status_code == 401:
        return ("GOOGLE_SO_LOGIN: o Google não aceitou chave de API para a voz e pediu outro tipo de acesso, que o PANDORA "
                f"ainda não tem ({msg[:120]}). Escolha outra voz.")
    if "API_KEY_SERVICE_BLOCKED" in tudo or "are blocked" in tudo:
        return ("GOOGLE_CHAVE_RESTRITA: a chave está presa a outras APIs. Nas restrições da chave, no Google Cloud, inclua a "
                "Cloud Text-to-Speech API.")
    if "BILLING" in tudo or "billing" in tudo.lower():
        return ("GOOGLE_COBRANCA: o Google pede o faturamento (cobrança) ativo no projeto do Google Cloud desta chave. Ative "
                "em console.cloud.google.com/billing ou escolha outra voz.")
    if "SERVICE_DISABLED" in tudo or "has not been used" in tudo or "is disabled" in tudo:
        return ("GOOGLE_API_DESLIGADA: a Cloud Text-to-Speech API não está ativada no projeto desta chave. Ative em "
                "console.cloud.google.com/apis/library/texttospeech.googleapis.com e tente de novo.")
    if r.status_code == 429 or "RESOURCE_EXHAUSTED" in tudo:
        return f"GOOGLE_COTA: o Google recusou por limite de uso ({msg[:120]}). Espere ou aumente a cota no Google Cloud."
    return f"GOOGLE_RECUSOU: o Google respondeu {r.status_code}: {msg}"


def _familia(nome: str) -> str:
    return next((rotulo for chave, rotulo in _GOOGLE_FAMILIA if f"-{chave}-" in f"{nome}-"), "outra")


def _nome_google(nome: str, idioma: str) -> str:
    """Nome legível: Chirp 3 HD tem nome de estrela ("Achernar"); as outras viram família + letra ("WaveNet A")."""
    for chave, rotulo in _GOOGLE_FAMILIA:
        if f"-{chave}-" in nome:
            resto = nome.split(f"-{chave}-", 1)[1]
            return resto if rotulo == "Chirp 3 HD" else f"{rotulo} {resto}"
    return nome[len(idioma) + 1:]


def _motivo(m: str) -> str:  # o texto depois do código, com a primeira letra maiúscula, para a tela
    m = m.split(": ", 1)[-1]
    return m[:1].upper() + m[1:]


def google_vozes(idioma: str = GOOGLE_IDIOMA) -> list[dict]:
    """As vozes do Google no idioma (Chirp 3 HD primeiro). Erro vira ValueError com o motivo, para a tela mostrar."""
    if motivo := google_liberada():
        raise ValueError(_motivo(motivo))
    try:
        r = requests.get(f"{GOOGLE_URL}/voices", params={"languageCode": idioma}, timeout=30,
                         headers={"x-goog-api-key": cfg()["google_tts_chave"]})
    except requests.RequestException as e:
        raise ValueError(f"O Google não respondeu ({type(e).__name__}).")
    if r.status_code != 200:
        raise ValueError(_motivo(_google_erro(r)))
    ordem = [rotulo for _, rotulo in _GOOGLE_FAMILIA]
    vozes = [{"id": v["name"], "nome": _nome_google(v["name"], idioma),
              "familia": _familia(v["name"]), "detalhes": _GOOGLE_GENERO.get(v.get("ssmlGender"), "")}
             for v in (r.json() or {}).get("voices", []) if GOOGLE_VOZ.fullmatch(str(v.get("name") or ""))]
    return sorted(vozes, key=lambda v: (ordem.index(v["familia"]) if v["familia"] in ordem else len(ordem), v["nome"]))


def google_gerar(texto: str, destino, voz: dict | None) -> dict:
    """Narra no Google com a voz escolhida no projeto (voz_google: {"id": "pt-BR-...", "nome"})."""
    import base64
    if motivo := google_liberada():
        raise VozIndisponivel(motivo)
    voz = voz or {}
    if not GOOGLE_VOZ.fullmatch(str(voz.get("id") or "")):
        raise VozIndisponivel("GOOGLE_SEM_VOZ: escolha uma voz do Google na etapa Voz do projeto.")
    t0 = time.time()
    try:
        r = requests.post(f"{GOOGLE_URL}/text:synthesize", timeout=600, headers={"x-goog-api-key": cfg()["google_tts_chave"]},
                          json={"input": {"text": texto}, "voice": {"languageCode": "-".join(voz["id"].split("-")[:2]), "name": voz["id"]},
                                "audioConfig": {"audioEncoding": "LINEAR16"}})
    except requests.RequestException as e:
        raise VozSemRede(f"GOOGLE_FORA: o Google não respondeu ({type(e).__name__}: {str(e)[:120]})")
    if r.status_code != 200:  # chave, API desligada, faturamento, cota: pendência, nunca outra voz calada
        raise erro_de_resposta(r.status_code, _google_erro(r))
    try:
        audio = base64.b64decode((r.json() or {}).get("audioContent") or "")
    except (ValueError, AttributeError):
        audio = b""
    if not audio:
        raise VozIndisponivel("GOOGLE_VAZIO: o Google respondeu sem áudio. Tente narrar de novo ou escolha outra voz.")
    wav = destino.with_suffix(".google.wav")
    wav.write_bytes(audio)
    run_ffmpeg(["-i", str(wav), "-c:a", "pcm_s16le", str(destino)])  # só garante WAV 16 bits; reamostra na GPU
    seg = round(time.time() - t0, 1)
    log(f"  Google ({voz.get('nome') or voz['id']}): {len(texto)} caracteres em {seg} s")
    return {"provedor": "google_tts", "voz_id": voz["id"], "voz_nome": voz.get("nome"), "geracao_s": seg}


# ---------- Edge TTS ----------

def edge_liberada() -> str | None:
    """None se a voz da nuvem pode narrar; senão o motivo, que vira pendência visível."""
    import importlib.util
    if importlib.util.find_spec("edge_tts"):
        return None
    return "EDGE_AUSENTE: Falta instalar o pacote da voz da nuvem (edge-tts) neste PC. Rode INSTALAR_PANDORA.bat uma vez ou escolha outra voz em Conexões → Quem atende."


EDGE_PRAZO_S = 120  # uma parte de até 4000 caracteres volta em segundos; passou disso, pendurou


def _edge_gerar(texto: str, destino, voz: str | None = None) -> dict:
    if motivo := edge_liberada():
        raise VozIndisponivel(motivo)
    import aiohttp
    import edge_tts

    voz = voz or cfg()["edge_voz"]
    log(f"  Edge TTS ({voz})")
    mp3 = destino.with_suffix(".mp3")

    async def narrar():
        await asyncio.wait_for(edge_tts.Communicate(texto, voz, rate="+0%").save(str(mp3)), EDGE_PRAZO_S)
    try:
        asyncio.run(narrar())
    except (asyncio.TimeoutError, OSError, aiohttp.ClientError, edge_tts.exceptions.EdgeTTSException) as e:  # rede, prazo, sem áudio
        raise VozSemRede(f"EDGE_FORA: a voz da nuvem não respondeu ({type(e).__name__}).") from e
    run_ffmpeg(["-i", str(mp3), "-c:a", "pcm_s16le", str(destino)])  # só decodifica; reamostra na GPU
    mp3.unlink(missing_ok=True)
    return {"provedor": "edge_tts", "voz": voz}


# ---------- pós-processamento (GPU) ----------

def limpar_temporarios(destino) -> None:
    """Apaga o que a voz por API deixa ao lado do áudio (.mp3 e *.fish.wav, *.google.wav...). Ficam as partes
    (_parteN.wav/.json) e partes.txt, que a retomada reaproveita."""
    for f in destino.parent.glob(destino.stem + "*"):
        if f.suffix == ".mp3" or "." in f.stem:
            f.unlink(missing_ok=True)


def aviso_revisao(p, info: dict) -> None:
    """Trecho que a revisão Whisper marcou (fora da curva ou com falha) vira pendência visível na Revisão: antes ficava só
    no log e o vídeo saía sem ninguém ouvir (achado T027 do beta tester, 10/11)."""
    marcados = (info.get("revisao") or {}).get("marcados") or []
    if marcados:
        p.aviso("VOZ_OUVIR", f"ouça os trechos {', '.join(map(str, marcados))} da narração: a revisão Whisper marcou como "
                "fora da curva ou com falha")


_DIGITO_KANJI = "〇一二三四五六七八九"
_ANO_KANJI = re.compile(f"[{_DIGITO_KANJI}]{{4}}(?=年)|[{_DIGITO_KANJI}]*〇[{_DIGITO_KANJI}]*")


_ROMANO = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def _romano(r: str) -> int:
    v = [_ROMANO[c] for c in r]
    return sum(-x if i + 1 < len(v) and x < v[i + 1] else x for i, x in enumerate(v))


def numeros_fr(texto: str) -> str:
    """Francês para a voz (17/11): os algarismos por extenso, com os casos que o motor errava ou cortava:
    ano ("mille huit cent seize"), 70/80/90, milhar com espaço ("1 819"), ordinal ("1er", "1re", "19e", "XIXe siècle"),
    "n° 4884", "491 × 716 cm". A tela e a legenda continuam com o roteiro (algarismos); só a voz lê assim."""
    from num2words import num2words

    def n(x) -> str:
        return num2words(int(x), lang="fr")

    def ordinal(x: int, fem: bool) -> str:
        return ("première" if fem else "premier") if x == 1 else num2words(x, to="ordinal", lang="fr")
    t = re.sub(r"(?<![\d,])\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?![\d,])", lambda m: re.sub(r"\D", "", m.group()), texto)
    # "Le", "Ce" e "De" não são romanos: o romano começa com I, V ou X, ou tem mais de uma letra
    t = re.sub(r"\b([IVX][IVXLC]*|[LC][IVXLC]+)(er|re|e|ème)\b", lambda m: ordinal(_romano(m.group(1)), m.group(2) == "re"), t)
    t = re.sub(r"\b(\d+)(er|re|e|ème)\b", lambda m: ordinal(int(m.group(1)), m.group(2) == "re"), t)
    t = re.sub(r"\b[nN]°\s*", "numéro ", t)
    t = re.sub(r"(?<=\d)\s*[×x]\s*(?=\d)", " sur ", t)
    t = re.sub(r"(?<=\d)\s*(cm|km|m|kg|%)(?![\w])", lambda m: " " + {"cm": "centimètres", "km": "kilomètres", "m": "mètres",
                                                                  "kg": "kilos", "%": "pour cent"}[m.group(1)], t)
    t = re.sub(r"\b(\d+),(\d+)\b", lambda m: f"{n(m.group(1))} virgule {n(m.group(2))}", t)
    return re.sub(r"\d+", lambda m: n(m.group()), t)


def texto_para_voz(texto: str, idioma: str, leituras: dict | None = None) -> str:
    """O que a voz lê; a tela e os tempos continuam com o roteiro. Japonês: ano escrito algarismo por
    algarismo em kanji (二〇二〇年) vira 2020, porque a Fish lia o 〇 como outra palavra; e nome próprio em kanji vai na
    leitura em kana (roteiro.json "leituras"), porque os dois motores erravam nome de lugar."""
    if str(idioma or "").split("-")[0] == "fr":
        return numeros_fr(texto)
    if str(idioma or "").split("-")[0] != "ja":
        return texto
    for escrita, kana in sorted((leituras or {}).items(), key=lambda x: -len(x[0])):  # o nome mais longo primeiro
        texto = texto.replace(escrita, kana)
    tabela = str.maketrans(_DIGITO_KANJI, "0123456789")
    return _ANO_KANJI.sub(lambda m: m.group().translate(tabela) if len(m.group()) > 1 and m.group().strip("〇") else m.group(), texto)


def _voz_vozlab(e, fala, bruto) -> dict:
    vc = e.get("voz_cfg") or {}
    perfil = e.get("voz_perfil") or cfg().get("vozlab_perfil")
    precisa_perfil = (vc.get("modo") or "clone") == "clone" and not vc.get("voz_id")
    motor_vozlab = cfg().get("vozlab_motor", "omnivoice")
    usa_omni = motor_vozlab == "omnivoice" or bool(vc)
    # serviço ausente para a produção (pendência visível); trocar de voz escondido seria simular sucesso
    from ..pc_fraco import ligado
    if usa_omni and ligado():  # modo PC fraco: a voz local é da placa (no processador levaria horas)
        from ..requisitos import SO_NA_PLACA
        raise RuntimeError("PC_FRACO_SO_NA_PLACA: " + SO_NA_PLACA)
    if usa_omni and not vozlab_ok():
        raise RuntimeError("OMNIVOICE_AUSENTE: o OmniVoice interno não foi encontrado (falta o Python da placa do "
                           "OmniVoice). Rode o instalador de novo ou escolha uma voz por API (a do Gemini é grátis) "
                           "na etapa Voz e produza de novo.")
    if not usa_omni and not _vozlab_aberto():
        raise RuntimeError("VOZLAB_DESLIGADO: o motor 'voicebox' roda no VozLab, que não respondeu. Abra o VozLab.exe "
                           "ou escolha o OmniVoice interno e produza de novo.")
    if precisa_perfil and not perfil:  # instalação sem voz padrão: a primeira da biblioteca vira a padrão (nunca troca uma escolhida)
        from .omnivoice.vozes import garantir_padrao
        perfil = garantir_padrao()
    if precisa_perfil and not perfil:
        raise RuntimeError("VOZLAB_SEM_PERFIL: nenhuma voz escolhida. Escolha uma voz na tela de Voz e produza de novo.")
    # projeto em outro idioma que não passou pela etapa Voz: a fala segue o idioma do projeto (e entra na chave das partes)
    if not vc.get("idioma") and (e.get("idioma_voz") or "pt") != "pt":
        vc = {**vc, "idioma": e["idioma_voz"]}
    with TravaGPU(f"narração {motor_vozlab}"):  # o OmniVoice também ocupa a GPU
        gerar = ((lambda t, d: _omnivoice_gerar(t, d, perfil, vc)) if usa_omni
                 else (lambda t, d: _vozlab_gerar(t, d, perfil)))
        return narrar_em_partes(fala, bruto, gerar, voz=repr((motor_vozlab, perfil, vc)))


def _voz_fish(e, fala, bruto) -> dict:  # nuvem: sem a trava da placa; o que não puder narrar vira pendência, nunca outra voz
    motivo = fish_liberada()
    if motivo:
        raise RuntimeError(motivo)
    vc, perfil = e.get("voz_cfg") or {}, e.get("voz_perfil") or cfg().get("vozlab_perfil")
    t0 = time.time()
    info = narrar_em_partes(fala, bruto, lambda t, d: _fish_gerar(t, d, perfil, vc), FISH_LIMITE, voz=repr(("fish", perfil, vc)))
    info["geracao_s"] = round(time.time() - t0, 1)
    return info


def _voz_elevenlabs(e, fala, bruto) -> dict:  # nuvem: sem a trava da placa; crédito acabou ou chave recusada viram pendência
    motivo = eleven_liberada()
    if motivo:
        raise RuntimeError(motivo)
    ve = e.get("voz_eleven") or {}
    return narrar_em_partes(fala, bruto, lambda t, d: _eleven_gerar(t, d, ve), ELEVEN_LIMITE,
                             voz=repr(("elevenlabs", ve.get("id"), cfg().get("eleven_modelo"))))


def _voz_google(e, fala, bruto) -> dict:  # nuvem: sem a trava da placa; chave, faturamento ou cota viram pendência
    if motivo := google_liberada():
        raise RuntimeError(motivo)
    vg = e.get("voz_google") or {}
    return narrar_em_partes(fala, bruto, lambda t, d: google_gerar(t, d, vg), GOOGLE_LIMITE, voz=repr(("google_tts", vg.get("id"))),
                            medida=google_medida)


def _voz_edge(e, fala, bruto) -> dict:
    voz = e.get("voz_edge_usada") or cfg()["edge_voz"]
    return narrar_em_partes(fala, bruto, lambda t, d: _edge_gerar(t, d, voz), 4000, voz=repr(("edge", voz)))


def _voz_gemini(e, fala, bruto) -> dict:  # nuvem, chave grátis do AI Studio: chave ou cota viram pendência
    from . import gemini, gemini_vozes
    if motivo := gemini.liberada():
        raise RuntimeError(motivo)
    vg, idioma = e.get("voz_gemini") or {}, e.get("idioma_voz") or "pt"
    if idioma == "auto" and vg.get("sotaque"):  # a tela ofereceu o sotaque pelo idioma do projeto: a narração usa o mesmo
        from ..epidemic import idioma_da_voz
        idioma = idioma_da_voz(e)
    estilo = gemini_vozes.estilo(vg, idioma)
    info = narrar_em_partes(fala, bruto, lambda t, d: gemini.falar(t, d, vg.get("id") or "", idioma, estilo), gemini.LIMITE,
                            voz=gemini_vozes.chave(vg, idioma))
    return {**info, "voz_nome": gemini_vozes.rotulo(vg, idioma)}


EPIDEMIC_LIMITE = 1000  # caracteres por pedido (em parágrafos inteiros): a parte que falhar é refeita sozinha


def _epidemic_gerar(texto: str, destino, voz: dict, idioma: str) -> dict:
    from .. import epidemic
    t0 = time.time()
    mp3 = destino.with_suffix(".epidemic.mp3")
    try:
        r = epidemic.gerar_voz(texto, mp3, voz.get("id"), idioma)
    except epidemic.ErroEpidemic as x:
        raise VozIndisponivel(f"EPIDEMIC: {x}")
    run_ffmpeg(["-i", str(mp3), "-c:a", "pcm_s16le", str(destino)])
    seg = round(time.time() - t0, 1)
    nome = voz.get("nome") or "sua voz"
    log(f"  Epidemic Sound ({nome}): {len(texto)} caracteres em {seg} s")
    return {"provedor": "epidemic_sound", "voz_id": r["voz_id"], "voz_nome": nome, "geracao_s": seg}


def _voz_epidemic(e, fala, bruto) -> dict:  # nuvem: sem a trava da placa
    from .. import epidemic
    if motivo := epidemic.liberada():
        raise RuntimeError(motivo)
    ve = e.get("voz_epidemic") or {}
    idioma = e.get("idioma_voz") or "pt"
    return narrar_em_partes(fala, bruto, lambda t, d: _epidemic_gerar(t, d, ve, idioma), EPIDEMIC_LIMITE,
                             voz=repr(("epidemic", ve.get("id"), idioma)))


_MOTORES = {"vozlab": _voz_vozlab, "fish": _voz_fish, "elevenlabs": _voz_elevenlabs, "google_tts": _voz_google, "edge": _voz_edge,
            "gemini_tts": _voz_gemini, "epidemic": _voz_epidemic}


def etapa_voz(p) -> str:
    roteiro = ler_json(p.caminho("roteiro.json"))
    texto = roteiro["texto"]
    e = p.entrada
    from ..idioma_tela import codigo
    from .idioma_fala import do_roteiro, exigir_idioma  # sem voz configurada vale o idioma do roteiro: o da tela só conhece 8 e o resto saía em português
    idioma = (e.get("voz_cfg") or {}).get("idioma") or do_roteiro(e, texto) or codigo(e)
    fala = texto_para_voz(texto, idioma, roteiro.get("leituras"))
    bruto = p.caminho("audio", "narracao_bruta.wav")
    final = p.caminho("audio", "narracao.wav")

    if e.get("audio_importado"):
        run_ffmpeg(["-i", e["audio_importado"], "-c:a", "pcm_s16le", str(bruto)])  # só decodifica
        info = {"provedor": "importado", "arquivo": e["audio_importado"]}
    else:
        exigir_idioma(e, texto, idioma)  # roteiro em outra língua com o projeto em português: para antes de gastar a narração
        motor = e.get("voz") or cfg().get("voz_motor") or "vozlab"  # o projeto escolhe; sem escolha, o padrão das Configurações
        from ..pc_fraco import ligado as _pc_fraco_ligado
        sem_gemini = motor == "gemini_tts" and not cfg().get("gemini_chave")
        if (motor == "vozlab" or sem_gemini) and _pc_fraco_ligado() and edge_liberada() is None:
            motor = "edge"
            log("  modo PC fraco sem voz por API escolhida: usando Edge TTS na nuvem (grátis, sem chave)")
            p.aviso("VOZ_PC_FRACO_EDGE", "Modo PC fraco: a voz escolhida não roda neste PC (precisa da placa de vídeo ou de uma chave), então a narração saiu no Edge TTS, "
                    "grátis e sem chave. O texto do roteiro foi enviado pela internet ao serviço de voz da Microsoft. Para outra voz, escolha uma por API na etapa Voz (a do Gemini é grátis).")
        gerar_motor = _MOTORES.get(motor) if isinstance(motor, str) else None
        if gerar_motor is None:  # motor que não existe: pendência, nunca uma voz qualquer no lugar
            raise RuntimeError(f"VOZ_MOTOR: o motor de voz '{motor}' não existe. Escolha a voz de novo na etapa Voz.")
        if motor == "edge":
            from . import edge_voz
            e = {**e, "voz_edge_usada": edge_voz.escolher(p, cfg()["edge_voz"], idioma)}
        try:
            info = gerar_motor({**e, "idioma_voz": "pt" if idioma == "xx" else idioma}, fala, bruto)  # idioma sem nome: como antes
        finally:
            limpar_temporarios(bruto)

    # volume -14 LUFS (unidade de volume percebido), teto de pico e pausas longas encurtadas: na GPU (no PC fraco, pelo FFmpeg)
    medidas = p.caminho("audio", "normalizacao.json")
    normalizar_narracao(bruto, final, bool(e.get("cortar_silencios", True)), medidas)
    m = ler_json(medidas)
    from ..util import sha
    info.update(duracao=m["duracao"], amostras=m["amostras"], silencio_removido_s=m["silencio_removido_s"],
                lufs=m["lufs_depois"], sha=sha_arquivo(final), roteiro_sha=sha(texto), quando=time.strftime("%Y-%m-%d %H:%M"))
    aviso_revisao(p, info)
    hist = ler_json(p.caminho("audio", "historico.json"), []) or []  # cada narração aprovada fica ligada à versão do roteiro
    hist.append({k: info.get(k) for k in ("quando", "provedor", "perfil", "voz_nome", "duracao", "lufs", "roteiro_sha", "sha")})
    gravar_json(p.caminho("audio", "historico.json"), hist[-30:])
    gravar_json(p.caminho("audio", "voz.json"), info)
    from ..producao.roteiro import registrar_ritmo_voz
    if idioma == "pt" and info.get("provedor") not in ("elevenlabs", "google_tts", "gemini_tts", "epidemic_sound"):  # a voz da conta não é a da biblioteca  # versão em outro idioma não mexe na medida do português
        registrar_ritmo_voz(e, len(texto), info["duracao"])  # calibra os "minutos" do roteiro pela velocidade real da voz
    from ..pc_fraco import ligado
    log(f"  narração: {info['duracao']:.1f}s via {info['provedor']} | {m['lufs_antes']} → {m['lufs_depois']} LUFS | "
        f"pausas encurtadas: {m['silencio_removido_s']:.1f}s ({'processador' if ligado() else 'GPU'})")
    return info["sha"]


def listar_vozes() -> None:
    if not vozlab_ok():
        print("OmniVoice interno não encontrado (falta o Python com ROCm do OmniVoice).")
        return
    for v in vozlab_perfis():
        print(f"{v['id']}  {v.get('name', '?'):30}  idioma={v.get('language', '?')}  motor={v.get('default_engine') or v.get('engine', '')}")
