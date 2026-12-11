# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Referência do roteiro por link (tela da referência, t05): a fala do começo do vídeo vira texto.

- POST /api/referencia/link {url}: baixa só o áudio (yt-dlp, rede), o Whisper escreve na placa de vídeo
  (tempos.reconhecer → rodar_gpu, com a trava da placa). O mesmo link não é ouvido duas vezes (cache).
- GET /api/referencia/link: em que passo está o "Ouvir o link" em curso (a janela pergunta a cada 2 s).
No processador fica só a conversão do áudio para o formato do Whisper (FFmpeg, leve)."""
from __future__ import annotations

import os
import re
import subprocess
import threading
import time

# shortcut: só os primeiros 30 min do vídeo (a IA lê o começo da referência por padrão); subir se pedirem o vídeo inteiro
MAX_S = 1800
# o áudio vem inteiro pelo próprio yt-dlp e o corte dos 30 min é feito depois, no arquivo. Antes o corte ia no download
# (--download-sections, que baixa pelo FFmpeg): no YouTube de 11/12 ele quebrava ("ffmpeg exited with code ...") ou ia
# na velocidade do vídeo e estourava os 15 min, com o botão parado em "Ouvindo". Áudio leve (até 80 kbps) basta: a fala
# vira 16 kHz mono. Ao vivo fica de fora (não termina nunca) e o teto de tamanho segura vídeos de muitas horas.
# --no-playlist: um link de vídeo dentro de uma lista (&list=) baixava a lista inteira no mesmo arquivo.
FORMATO = "ba[protocol=https][abr<=80]/ba[protocol=https]/ba/b"
TETO = "400M"
ANDAMENTO = {"passo": "", "desde": 0.0}
_UM = threading.Lock()  # um link por vez: o andamento da janela é um só (o servidor atende em paralelo)
PASSOS = {"baixando": "Baixando o áudio do vídeo (só a internet; vídeo longo demora mais)",
          "preparando": "Preparando o áudio: separando os primeiros 30 min",
          "ouvindo": "Ouvindo na placa de vídeo: a fala vira texto (a 1ª vez carrega o modelo de fala)"}


def _passo(passo: str) -> None:
    ANDAMENTO.update(passo=passo, desde=time.time())


def andamento() -> dict:
    """O passo em curso. Na hora de ouvir, a placa pode estar com outra tarefa (uma produção): a trava diz quem."""
    from ...nucleo.util import _dono_da_trava
    passo = ANDAMENTO["passo"]
    if not passo:
        return {"passo": "", "segundos": 0}
    texto = PASSOS.get(passo, passo)
    dono = _dono_da_trava() if passo == "ouvindo" else {}
    if dono and (dono.get("pid") != os.getpid() or dono.get("tarefa") != "whisper_gpu.py"):
        texto = "Esperando a placa de vídeo: outra tarefa está usando (uma produção, por exemplo). Começa sozinho quando ela soltar"
    return {"passo": texto, "segundos": round(time.time() - ANDAMENTO["desde"])}


def _baixar(url: str, pasta, base: str):
    from ...nucleo.midia.youtube import _ytdlp
    from ...nucleo.util import ffmpeg_exe
    try:
        r = _ytdlp("-q", "--no-playlist", "-f", FORMATO, "--match-filter", "!is_live", "--max-filesize", TETO, "--ffmpeg-location", ffmpeg_exe(),
                   "--force-overwrites", "-o", str(pasta / f"{base}.%(ext)s"), url, timeout=900)
    except subprocess.TimeoutExpired:
        raise RuntimeError("O download do áudio passou de 15 min e foi parado: a internet está lenta ou o site segurou o "
                           "download. Tente de novo mais tarde, ou cole o texto do roteiro.") from None
    fontes = sorted(f for f in pasta.glob(f"{base}.*") if f.suffix != ".part")
    if r.returncode != 0 or not fontes:
        disse = (r.stderr or r.stdout or "").strip()[-300:]  # ao vivo e acima do teto saem caladas (código 0, sem arquivo)
        raise RuntimeError("Não deu para baixar o áudio deste link (vídeo ao vivo, privado, com mais de 400 MB, ou o site "
                           "recusou)." + (f" O que o site disse: {disse}" if disse else ""))
    return fontes


def transcrever_link(d: dict) -> dict:
    from ...nucleo.voz.tempos import reconhecer
    from ...nucleo.util import RAIZ, ler_json, run_ffmpeg, sha
    url = str(d.get("url") or "").strip()
    if not re.match(r"https?://\S+$", url):
        raise ValueError("Cole o link do vídeo (começa com http).")
    pasta = RAIZ / "cache" / "referencias_link"
    pasta.mkdir(parents=True, exist_ok=True)
    arq = pasta / f"{sha(url)}.json"
    if not arq.exists():
        if not _UM.acquire(blocking=False):
            raise ValueError("Já tem um link sendo ouvido agora: espere ele terminar para ouvir outro.")
        base = f"{arq.stem}.fonte"
        wav = pasta / f"{arq.stem}.wav"
        try:
            _passo("baixando")
            fontes = _baixar(url, pasta, base)
            _passo("preparando")
            run_ffmpeg(["-t", str(MAX_S), "-i", str(fontes[0]), "-vn", "-ac", "1", "-ar", "16000", str(wav)])
            _passo("ouvindo")
            reconhecer(wav, arq, "auto")
        finally:
            _passo("")
            for f in (*pasta.glob(f"{base}.*"), wav):
                f.unlink(missing_ok=True)
            _UM.release()
    palavras = ler_json(arq).get("palavras") or []
    if len(palavras) < 20:
        raise ValueError("Este vídeo quase não tem fala: não há texto para usar como referência.")
    return {"texto": " ".join(p["t"] for p in palavras).strip(), "palavras": len(palavras),
            "minutos": round(palavras[-1]["fim"] / 60, 1), "limite_min": MAX_S // 60}


def GET(partes, dados, h):
    if partes == ["api", "referencia", "link"]:
        return andamento()
    return None


def POST(partes, dados, h):
    if partes == ["api", "referencia", "link"]:
        return transcrever_link(dados)
    return None
