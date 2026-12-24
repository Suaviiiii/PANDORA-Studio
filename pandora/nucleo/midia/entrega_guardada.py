# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""A imagem gerada que já chegou e a nota que a IA deu a ela, até a cena entrar no registro. Pausar mata a produção na hora: sem isto
a cena voltava sem nada no registro e a mesma imagem era gerada (e paga) de novo."""
from __future__ import annotations

from concurrent.futures import FIRST_COMPLETED, wait
from pathlib import Path

from ..util import gravar_json, ler_json, log
from .fila_largada import tirar


def _ficha(arq: Path) -> Path:
    return arq.with_suffix(".ficha.json")


def de_antes(arq: Path, pedido: str) -> dict | None:
    """Os dados da imagem que chegou antes da pausa. `pedido` é tudo o que decide a imagem: mudou alguma coisa, não vale."""
    ficha = ler_json(_ficha(arq)) or {}
    if ficha.get("pedido") != pedido or not arq.is_file():
        return None
    log("  a imagem que já tinha chegado antes da pausa entrou (sem gerar outra)")
    return ficha["info"]


def gerar(arq: Path, pedido: str, gerador) -> dict:
    info = gerador()
    gravar_json(_ficha(arq), {"pedido": pedido, "info": info})
    return info


def nota(arq: Path, conferir) -> dict:
    """A resposta da IA sobre esta imagem. A que já foi dada vale na volta: perguntada de novo, ela muda as palavras, e a correção
    que vai no pedido da imagem seguinte não bateria com a que já foi paga."""
    ficha = ler_json(_ficha(arq)) or {}
    if "nota" not in ficha:
        ficha["nota"] = conferir()
        gravar_json(_ficha(arq), ficha)
    return ficha["nota"]


def esquecer(midia: Path, cenas) -> None:
    """A ficha só vale para a pausa no meio: a cena que entrou no registro pede outra imagem quando a pessoa mandar refazer."""
    for n in cenas:
        for ficha in (midia / f"{n:03d}").glob("ia*.ficha.json"):
            tirar(ficha)


def conforme_terminam(primeiras: list, reais: list, segunda_fase):
    """Entrega cada cena na hora em que ela termina, para entrar no registro: a imagem gerada ficava de fora até o fim de todo o
    material real, e pausar nesse meio a pagava de novo. A segunda fase começa quando os `reais` acabam, se nenhum falhou."""
    faltam, comecou = set(primeiras), False
    while faltam or not comecou:
        if not comecou and all(f.done() for f in reais):
            comecou = True
            if not any(f.exception() for f in reais):
                faltam |= set(segunda_fase())
        prontas, faltam = wait(faltam, return_when=FIRST_COMPLETED)
        yield from prontas
