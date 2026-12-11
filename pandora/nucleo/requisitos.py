# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Requisitos mínimos do PANDORA e o estado da placa de vídeo desta instalação (decisão do dono, 11/12/2026).

O instalador nunca para por causa da placa: ele grava `placa_compativel` (true/false) e `placa_aviso` (o motivo) no config.json.
Placa fora do mínimo = instala só o estúdio, abre, avisa na tela e NÃO grava vídeo; nunca passa o trabalho para o processador.
Instalação antiga (sem a chave) conta como placa boa. Este é o único lugar onde o texto dos requisitos está escrito no programa.
"""
from __future__ import annotations

REQUISITOS = ("Windows 10 ou 11 de 64 bits; placa de vídeo AMD Radeon RX 7000 ou 9000, ou NVIDIA GeForce GTX 1050 Ti com 4 GB ou melhor "
              "(na NVIDIA, driver 551.76 ou mais novo); 16 GB de memória RAM (com menos de 13 GB grava devagar e o PC pode travar); 25 GB livres no disco.")


def placa_ok() -> bool:
    from .config import cfg
    return cfg().get("placa_compativel", True) is not False


def aviso_placa() -> str:
    """Frase para leigo: o motivo gravado pelo instalador, os requisitos e o que o PANDORA faz (e não faz) nesta máquina."""
    from .config import cfg
    motivo = str(cfg().get("placa_aviso") or "").strip()
    return ((f"Esta placa de vídeo não grava vídeo no PANDORA. {motivo} " if motivo else "Esta placa de vídeo não grava vídeo no PANDORA. ")
            + f"O que o PANDORA pede: {REQUISITOS} "
            "Aqui o estúdio abre e você escreve roteiros, mas o vídeo não sai, e o PANDORA nunca usa o processador no lugar da placa. "
            "Depois de trocar a placa ou atualizar o driver, rode o instalador de novo para instalar o resto.")


def exigir_placa_ok() -> None:
    from .util import ErroGPU
    if not placa_ok():
        raise ErroGPU("PLACA_FORA_DO_MINIMO: " + aviso_placa())
