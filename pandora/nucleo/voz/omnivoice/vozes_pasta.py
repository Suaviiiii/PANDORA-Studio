# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Importar vozes de uma pasta do computador: áudios soltos e, ao lado de cada um, um .txt de mesmo nome.

Mesma regra do pacote .zip (vozes.py): mesmo áudio = mesma voz, então importar de novo nunca duplica.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from ...util import log
from . import vozes

MAX_AUDIOS = 500


def _pasta(txt: str) -> Path:
    p = Path(txt.strip()) if txt.strip() else Path("")
    if not txt.strip() or not p.is_dir():
        raise ValueError("Essa pasta não existe.")
    return p


def _itens(pasta: Path) -> list[dict]:
    arqs = [f for f in sorted(pasta.iterdir())
            if f.is_file() and not f.is_symlink() and f.suffix.lower() in vozes.EXTENSOES and not f.name.startswith(".")]
    if len(arqs) > MAX_AUDIOS:
        raise ValueError(f"A pasta tem mais de {MAX_AUDIOS} áudios; separe em pastas menores.")
    if sum(f.stat().st_size for f in arqs) > vozes.PACOTE_MAX:  # confere antes de ler
        raise ValueError("A pasta passa de 300 MB; separe em pastas menores.")
    ja = {v["id"] for v in vozes._todas()}
    out = []
    for f in arqs:
        if f.stat().st_size > vozes.AUDIO_MAX:
            out.append({"arquivo": f.name, "nome": f.stem, "estado": "invalida", "motivo": "áudio maior que 50 MB"})
            continue
        dados = f.read_bytes()
        vid = "pacote-" + hashlib.sha256(dados).hexdigest()[:16]
        txt = f.with_suffix(".txt")
        out.append({"arquivo": f.name, "id": vid, "nome": f.stem, "mb": round(len(dados) / 1e6, 1),
                    "texto": txt.read_text(encoding="utf-8", errors="replace")[:20000].strip()
                    if txt.is_file() and not txt.is_symlink() else "",
                    "estado": "ja_existe" if vid in ja else "nova"})
    return out


def previa(pasta: str) -> dict:
    """O que entraria na biblioteca. Nada é copiado aqui."""
    p = _pasta(pasta)
    itens = _itens(p)
    return {"nome": p.name, "vozes": itens, "novas": sum(i["estado"] == "nova" for i in itens)}


def importar(pasta: str, idioma: str = "pt", autorizo: bool = False) -> dict:
    """Importa só as vozes novas. Só com a autorização marcada pelo usuário."""
    if autorizo is not True:
        raise ValueError("Confirme que você tem autorização de cada pessoa para usar essas vozes.")
    p = _pasta(pasta)
    novas = [i for i in _itens(p) if i["estado"] == "nova"]
    for i in novas:
        vozes.registrar_propria(i["id"], i["nome"], p / i["arquivo"], i["texto"], idioma or "pt",
                                descricao=f"Importada da pasta {p.name}.")
    log(f"  vozes de uma pasta: {len(novas)} voz(es) nova(s) na biblioteca")
    return {"importadas": len(novas)}
