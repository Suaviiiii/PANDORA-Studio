# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""A assinatura de cada cena no midia.json: por ela a mídia sabe se o que está pronto ainda é da cena que está na direção."""
from __future__ import annotations

from ..util import sha

ESTADOS = ("pendente", "aprovada", "rever")


def vale(assinatura: str | None, cena: dict) -> bool:
    """O que está pronto é desta cena? Aprovar, ou marcar a revisar, não muda a imagem: a cena aprovada era criada de novo.
    A assinatura gravada continua a da cena inteira, então a mídia feita antes desta versão também é reconhecida."""
    sem = {k: v for k, v in cena.items() if k != "estado"}
    return bool(assinatura) and any(assinatura == sha(repr(x)) for x in (cena, sem, *({**cena, "estado": e} for e in ESTADOS)))
