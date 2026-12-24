# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Amostra curta de uma voz do Gemini, para a pessoa ouvir antes de escolher. Cada amostra nova gasta um pedido da cota
grátis; por isso ela fica guardada em cache/amostras_gemini e pedir a mesma de novo só toca o arquivo."""
from __future__ import annotations

import re
import tempfile
import threading
from pathlib import Path

GUARDADAS = 120  # cerca de 300 KB cada uma; passou disso, a mais antiga sai
PRAZO = 120  # segundos: a frase é curta, e a pessoa está esperando na tela
# a frase em português tem R no fim da sílaba, S antes de consoante e T/D antes de I, que é onde o sotaque aparece
FRASES = {
    "pt": "Olá! É assim que eu vou contar a sua história: porta aberta, olhos atentos e dois detalhes que mudam tudo. Vamos começar?",
    "en": "Hello! This is how I will tell your story: one step at a time, with every detail in its place. Shall we begin?",
    "es": "¡Hola! Así voy a contar tu historia: paso a paso, con cada detalle en su lugar. ¿Empezamos?",
    "fr": "Bonjour ! Voici comment je vais raconter votre histoire : pas à pas, avec chaque détail à sa place. On commence ?",
    "de": "Hallo! So werde ich deine Geschichte erzählen: Schritt für Schritt, mit jedem Detail an seinem Platz. Fangen wir an?",
    "it": "Ciao! Ecco come racconterò la tua storia: passo dopo passo, con ogni dettaglio al suo posto. Cominciamo?",
    "ja": "こんにちは。あなたの物語を、このような声でお届けします。それでは、始めましょう。",
    "pl": "Cześć! Tak opowiem twoją historię: krok po kroku, z każdym szczegółem na swoim miejscu. Zaczynamy?",
}
_TRAVA = threading.Lock()  # dois cliques na mesma amostra: o segundo espera e toca a do primeiro, sem gastar outro pedido


def _pasta() -> Path:
    from ..util import RAIZ
    return RAIZ / "cache" / "amostras_gemini"


def frase(idioma: str, texto: str = "") -> str:
    """A frase pronta do idioma; sem ela, o começo do texto da pessoa (até 160 caracteres, sem cortar palavra)."""
    pronta = FRASES.get((idioma or "pt").lower().split("-")[0])
    if pronta:
        return pronta
    texto = " ".join(texto.split())
    return texto if len(texto) <= 160 else texto[:160].rsplit(" ", 1)[0]


def achar(aid: str) -> Path | None:
    arq = _pasta() / f"{aid}.wav"
    return arq if re.fullmatch(r"[0-9a-f]{16}", aid) and arq.is_file() else None


def gerar(voz, idioma: str, texto: str = "") -> dict:
    """{"id", "nova"}: nova diz se este pedido gastou a cota. Falha = ValueError com o motivo, para a tela."""
    from ..util import sem_chaves, sha
    from . import gemini, gemini_vozes
    voz = gemini_vozes.escolha(voz)
    fala, como = frase(idioma, texto), gemini_vozes.estilo(voz, idioma)
    if not fala:
        raise ValueError("Escolha o idioma do texto, ou cole o texto, para ouvir a amostra." if idioma == "auto" else
                         "Não tenho uma frase de amostra neste idioma. Com o texto escrito, a amostra usa o começo dele.")
    aid = sha(repr((gemini.FALA, voz["id"], como, fala)))
    if achar(aid):  # a guardada toca na hora, mesmo com outra sendo feita
        return {"id": aid, "nova": False}
    with _TRAVA:
        if achar(aid):
            return {"id": aid, "nova": False}
        if motivo := gemini.liberada():
            raise ValueError(motivo.split(": ", 1)[-1])
        pasta = _pasta()
        pasta.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=pasta) as tmp:  # só entra na pasta a amostra inteira
            parte = Path(tmp) / "amostra.wav"
            try:
                gemini.falar(fala, parte, voz["id"], idioma, como, PRAZO)
            except RuntimeError as e:  # chave, cota, rede: o motivo já vem escrito para a pessoa
                raise ValueError(sem_chaves(str(e).split(": ", 1)[-1])[:300]) from e
            parte.replace(pasta / f"{aid}.wav")
        for velha in sorted(pasta.glob("*.wav"), key=lambda a: a.stat().st_mtime)[:-GUARDADAS]:
            velha.unlink(missing_ok=True)
    return {"id": aid, "nova": True}
