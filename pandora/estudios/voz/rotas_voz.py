# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Rotas da área VOZ (etapa 2): ponte fechada para o que o proxy /api/vozlab não cobre e campos novos da etapa.

- /api/voz/favoritos          favoritas da biblioteca de vozes do PANDORA (vozes/config/favoritos.json)
- /api/voz/elevenlabs/vozes  vozes da conta da ElevenLabs (Vozes por API)
- /api/voz/google/vozes      vozes do Google Text-to-Speech em português do Brasil (Vozes por API)
- /api/voz/gemini/vozes      as 30 vozes prontas do Gemini (chave grátis do Google AI Studio)
- /api/voz/api/narrar        tela Vozes, "Voz por API": narra o texto colado no Gemini ou no Google, sem a placa
- /api/voz/api/<id>[/audio]  situação e áudio dessa narração
- /api/voz/<projeto>/sessao   lista "Nesta sessão" guardada no projeto (o VozLab só guarda até fechar)
- /api/voz/<projeto>/audio-original   usa a fala de um vídeo/áudio já no disco como narração (V02)
"""
from __future__ import annotations

import re
import secrets
import sys
import threading
import time
from pathlib import Path


from ...nucleo.config import cfg
from ...nucleo.util import gravar_json, ler_json

ALINHAMENTOS = ("roteiro", "transcricao")
FONTES = ("omni", "importar", "original")
_ID = re.compile(r"[\w\-]{1,80}")


def _sessao(pasta: Path) -> Path:
    return pasta / "audio" / "sessao_omnivoice.json"


def _item(x: dict) -> dict | None:
    if not isinstance(x, dict) or not _ID.fullmatch(str(x.get("id") or "")):
        return None
    num = lambda k: round(float(x[k]), 2) if isinstance(x.get(k), (int, float)) else None
    return {"id": x["id"], "texto": str(x.get("texto") or "")[:50_000], "rotulo": str(x.get("rotulo") or "")[:120],
            "duracao": num("duracao"), "segundos": num("segundos"), "hora": str(x.get("hora") or "")[:20],
            "roteiro": bool(x.get("roteiro")), "cfg": x.get("cfg") if isinstance(x.get("cfg"), dict) else None}


_API: dict[str, dict] = {}  # narrações por API desde que o servidor abriu (a tela pergunta a situação)


def _pasta_api(tid: str) -> Path:
    from ...nucleo.util import RAIZ
    return RAIZ / "vozes" / "por_api" / tid


def _narrar_api(tid: str, provedor: str, voz: dict, texto: str, idioma: str) -> None:
    from ...nucleo.util import duracao_midia, sem_chaves
    from ...nucleo.voz import gemini, narracao
    t, t0, destino = _API[tid], time.time(), _pasta_api(tid) / "narracao.wav"
    destino.parent.mkdir(parents=True, exist_ok=True)
    gerar, limite = (((lambda x, d: gemini.falar(x, d, voz["id"], idioma)), gemini.LIMITE) if provedor == "gemini_tts"
                     else ((lambda x, d: narracao._google_gerar(x, d, voz)), narracao.GOOGLE_LIMITE))
    try:
        narracao._narrar_em_partes(texto, destino, gerar, limite, voz=repr((provedor, voz["id"])))
        t.update(situacao="pronto", duracao_s=round(duracao_midia(destino) or 0, 1), segundos=round(time.time() - t0))
    except Exception as e:  # noqa: BLE001  chave, cota, rede: a tela mostra o motivo
        t.update(situacao="falhou", erro=sem_chaves(str(e).split(": ", 1)[-1])[:300])


def _pedir_api(d: dict) -> dict:
    from ...nucleo.voz import gemini, narracao
    provedor, voz, texto = d.get("provedor"), dict(d.get("voz") or {}), str(d.get("texto") or "").strip()
    if provedor not in ("gemini_tts", "google_tts"):
        raise ValueError("Escolha o Gemini ou o Google.")
    if not (voz.get("id") in gemini.VOZES if provedor == "gemini_tts" else narracao._GOOGLE_VOZ.fullmatch(str(voz.get("id") or ""))):
        raise ValueError("Escolha uma voz da lista.")
    if not texto or len(texto) > 50_000:
        raise ValueError("Cole o texto que a voz vai falar (até 50.000 caracteres).")
    if motivo := (gemini.liberada() if provedor == "gemini_tts" else narracao.google_liberada()):
        raise ValueError(motivo.split(": ", 1)[-1])
    tid = time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(3)
    _API[tid] = {"situacao": "gerando", "provedor": provedor, "voz": str(voz.get("nome") or voz["id"])[:80], "caracteres": len(texto)}
    threading.Thread(target=_narrar_api, args=(tid, provedor, {"id": voz["id"], "nome": str(voz.get("nome") or "")[:80]}, texto,
                                               str(d.get("idioma") or "pt")[:8]), daemon=True).start()
    return {"id": tid}


def GET(partes, dados, h):
    if partes[:2] != ["api", "voz"]:
        return None
    if partes[2:] == ["gemini", "vozes"]:  # as vozes prontas; sem chave, o motivo vai para a tela
        from ...nucleo.voz import gemini
        if motivo := gemini.liberada():
            raise ValueError(motivo.split(": ", 1)[-1])
        return {"vozes": [{"id": v, "nome": v, "familia": "Gemini", "detalhes": ""} for v in gemini.VOZES]}
    if len(partes) in (4, 5) and partes[2] == "api" and partes[3] in _API:
        if len(partes) == 5 and partes[4] == "audio":
            h._arquivo(_pasta_api(partes[3]), "narracao.wav")
            return True
        return _API[partes[3]]
    if partes[2:] == ["favoritos"]:
        from ...nucleo.voz.omnivoice import vozes
        return {"ids": list(vozes.favoritos().get("ids") or []), "online": True}
    if partes[2:] == ["elevenlabs", "vozes"]:  # vozes da conta (a chave fica no servidor)
        from ...nucleo.voz.narracao import eleven_vozes
        return {"vozes": eleven_vozes()}
    if partes[2:] == ["google", "vozes"]:  # vozes do Google em português do Brasil (a chave fica no servidor)
        from ...nucleo.voz.narracao import google_vozes
        return {"vozes": google_vozes()}
    if len(partes) == 4 and partes[3] == "sessao":
        return {"itens": ler_json(_sessao(h._projeto(partes[2])), []) or []}
    return None


def POST(partes, dados, h):
    if partes[:2] != ["api", "voz"]:
        return None
    if partes[2:] == ["api", "narrar"]:
        return _pedir_api(dados)
    if partes[2:] == ["favoritos"]:
        vid = str(dados.get("id") or "")
        if not _ID.fullmatch(vid):
            raise ValueError("Voz inválida.")
        from ...nucleo.voz.omnivoice import vozes
        return {"ids": list(vozes.marcar_favorito(vid, bool(dados.get("marcar"))).get("ids") or [])}
    if len(partes) == 4 and partes[3] == "sessao":
        itens = [i for i in map(_item, list(dados.get("itens") or [])[:30]) if i]
        gravar_json(_sessao(h._projeto(partes[2])), itens)
        return {"ok": True, "n": len(itens)}
    if len(partes) == 4 and partes[3] == "audio-original":
        pasta = h._projeto(partes[2])
        web = sys.modules[type(h).__module__]  # usa as regras do servidor (formatos, fila), sem duplicá-las
        arq = Path(str(dados.get("caminho") or "").strip().strip('"')).expanduser()
        if not arq.is_absolute() or not arq.is_file():
            raise ValueError("Arquivo não encontrado. Cole o caminho completo (ex.: D:\\Videos\\gravacao.mp4).")
        if arq.suffix.lower() not in web.AUDIO_OK + web.VIDEO_OK:
            raise ValueError("Formato não aceito (vídeo MP4, MOV, MKV, WEBM, AVI ou áudio WAV, MP3, FLAC, OGG, M4A, AAC).")
        if arq.stat().st_size < 1000:
            raise ValueError("Arquivo vazio.")
        extra = {"voz_fonte": "original"}
        campos({"alinhamento": dados.get("alinhamento", "transcricao")}, extra)
        if "cortar_silencios" in dados:
            extra["cortar_silencios"] = bool(dados["cortar_silencios"])
        return web._narrar_arquivo(pasta, arq, extra)
    return None


AJUSTES = {"num_step": (4, 64), "guidance_scale": (0, 4), "speed": (0.5, 1.5), "duration": (0.5, 600), "seed": (0, 2**31 - 1),
           "t_shift": (0.01, 1), "position_temperature": (0, 20), "class_temperature": (0, 2), "layer_penalty_factor": (0, 10),
           "audio_chunk_duration": (5, 60), "audio_chunk_threshold": (10, 300)}
CHAVES_AJ = ("denoise", "preprocess_prompt", "postprocess_output")
DESIGN = ("genero", "idade", "tom", "estilo", "sotaque", "extra")


def _painel(v: dict) -> dict:
    """Estado do painel OmniVoice (escolhas da tela). Fica fora de CAMPOS: mexer num ajuste não invalida a narração
    já aprovada; o que vale para a produção é o voz_cfg gravado ao usar/narrar."""
    if v.get("modo") not in ("clone", "design", "auto") or v.get("origem") not in ("biblioteca", "catalogo", "arquivo") \
            or v.get("pausas") not in ("curtas", "padrao", "longas", "modelo"):
        raise ValueError("Escolhas do painel de voz inválidas.")
    aj = {}
    for k, (lo, hi) in AJUSTES.items():
        x = (v.get("ajustes") or {}).get(k)
        if x is not None:
            if isinstance(x, bool) or not isinstance(x, (int, float)) or not lo <= x <= hi:
                raise ValueError(f"Ajuste do OmniVoice fora da faixa: {k}.")
            aj[k] = x
    aj.update({k: bool((v.get("ajustes") or {})[k]) for k in CHAVES_AJ if k in (v.get("ajustes") or {})})
    design = v.get("design") if isinstance(v.get("design"), dict) else {}
    return {"modo": v["modo"], "origem": v["origem"], "pausas": v["pausas"],
            "voz_id": str(v.get("voz_id") or "")[:200] or None, "voz_nome": str(v.get("voz_nome") or "")[:200] or None,
            "idioma": str(v.get("idioma") or "pt")[:8], "texto_referencia": str(v.get("texto_referencia") or "")[:500],
            "design": {k: str(design.get(k) or "")[:500] for k in DESIGN}, "ajustes": aj,
            "revisao": {k: bool((v.get("revisao") or {}).get(k, k != "voz_com_sotaque")) for k in ("revisar", "refazer_sozinho", "voz_com_sotaque")}}


def campos(d: dict, out: dict) -> None:
    if "voz_painel" in d:
        out["voz_painel"] = _painel(dict(d["voz_painel"] or {}))
    if "alinhamento" in d:
        if d["alinhamento"] not in ALINHAMENTOS:
            raise ValueError("Texto da legenda inválido (roteiro ou transcrição).")
        out["alinhamento"] = d["alinhamento"]
    if "voz_fonte" in d:
        if d["voz_fonte"] not in FONTES:
            raise ValueError("Fonte de áudio inválida.")
        out["voz_fonte"] = d["voz_fonte"]
