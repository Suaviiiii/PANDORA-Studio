# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Referência do roteiro por link (tela da referência, t05): a fala do começo do vídeo vira texto.

- POST /api/referencia/link {url}: baixa só o áudio (yt-dlp, rede), o Whisper escreve na placa de vídeo
  (tempos.reconhecer → rodar_gpu, com a trava da placa). O mesmo link não é ouvido duas vezes (cache).
No processador fica só a conversão do áudio para o formato do Whisper (FFmpeg, leve)."""
from __future__ import annotations

import re

# shortcut: só os primeiros 30 min do vídeo (a IA lê o começo da referência por padrão); subir se pedirem o vídeo inteiro
MAX_S = 1800


def transcrever_link(d: dict) -> dict:
    from ...nucleo.voz.tempos import reconhecer
    from ...nucleo.util import RAIZ, ffmpeg_exe, ler_json, run_ffmpeg, sha
    from ...nucleo.midia.youtube import _ytdlp
    url = str(d.get("url") or "").strip()
    if not re.match(r"https?://\S+$", url):
        raise ValueError("Cole o link do vídeo (começa com http).")
    pasta = RAIZ / "cache" / "referencias_link"
    pasta.mkdir(parents=True, exist_ok=True)
    arq = pasta / f"{sha(url)}.json"
    if not arq.exists():
        base = f"{arq.stem}.fonte"
        r = _ytdlp("-q", "-f", "ba/b", "--download-sections", f"*0-{MAX_S}", "--ffmpeg-location", ffmpeg_exe(),
                   "--force-overwrites", "-o", str(pasta / f"{base}.%(ext)s"), url, timeout=900)
        fontes = sorted(pasta.glob(f"{base}.*"))
        wav = pasta / f"{arq.stem}.wav"
        try:
            if r.returncode != 0 or not fontes:
                raise RuntimeError(f"Não deu para baixar o áudio deste link: {(r.stderr or r.stdout or 'sem resposta')[-300:]}")
            run_ffmpeg(["-t", str(MAX_S), "-i", str(fontes[0]), "-vn", "-ac", "1", "-ar", "16000", str(wav)])
            reconhecer(wav, arq, "auto")
        finally:
            for f in (*fontes, wav):
                f.unlink(missing_ok=True)
    palavras = ler_json(arq).get("palavras") or []
    if len(palavras) < 20:
        raise ValueError("Este vídeo quase não tem fala: não há texto para usar como referência.")
    return {"texto": " ".join(p["t"] for p in palavras).strip(), "palavras": len(palavras),
            "minutos": round(palavras[-1]["fim"] / 60, 1), "limite_min": MAX_S // 60}


def POST(partes, dados, h):
    if partes == ["api", "referencia", "link"]:
        return transcrever_link(dados)
    return None
