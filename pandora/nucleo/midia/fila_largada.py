# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Os pedidos da fila do navegador que ninguém mais espera: a produção foi pausada, morreu ou desistiu. Aqui a fila é sempre a
pasta que quem chama passa (geracao.FILA_EXTERNA); `atrasadas`, dentro dela, guarda o que chegou ou ainda vai chegar."""
from __future__ import annotations

import os
import time
from pathlib import Path

import psutil

from ..util import gravar_json, ler_json

MIDIAS = (".jpg", ".png", ".webp"), (".mp4", ".webm")  # o que chega para um pedido de imagem e para um de vídeo
VIDEO_LARGADO_S = 16 * 60  # a extensão dá até 15 min a um vídeo


def quem_pede() -> list:
    """O processo e a hora em que ele nasceu: o Windows reaproveita o número."""
    return [os.getpid(), psutil.Process().create_time()]


def ainda_espera(x: dict) -> bool:
    """A produção que pôs este pedido na fila continua de pé?"""
    try:
        return abs(psutil.Process(x["dono"][0]).create_time() - x["dono"][1]) < 1
    except (KeyError, psutil.Error):
        return False


def tirar(arq: Path) -> None:
    """No Windows, o arquivo que o servidor está lendo não sai na hora: isso não pode derrubar a cena que já recebeu a imagem."""
    for _ in range(10):
        try:
            return arq.unlink(missing_ok=True)
        except OSError:
            time.sleep(0.1)


def recolher(fila: Path) -> None:
    """Pausar a produção mata o processo, e uma queda de luz também: ninguém tira o pedido da fila. Ele sai aqui, para o Flow não
    gastar a conta com quem não espera mais, e o que já chegou (ou ainda vai chegar) fica guardado para a mesma cena, na volta.
    Passa também pelos já recolhidos: a entrega pode ter caído na fila bem na hora em que o pedido saía dela."""
    atrasadas = fila / "atrasadas"
    for arq in (*fila.glob("*.json"), *atrasadas.glob("*.json")):
        recolhido, recusado = arq.parent == atrasadas, fila / f"{arq.stem}.recusado"
        try:
            x = ler_json(arq) or {}
            if not recolhido and (not x.get("dono") or ainda_espera(x)):
                continue
            veio = next((f for f in fila.glob(arq.stem + ".*") if f.suffix in MIDIAS[bool(x.get("video"))]), None)
            if veio:
                atrasadas.mkdir(exist_ok=True)
                veio.replace(atrasadas / (x["chave"] + veio.suffix))
            elif recolhido:
                continue
            elif not recusado.exists():
                gravar_json(atrasadas / arq.name, {k: x[k] for k in ("chave", "original", "video")})
            arq.unlink(missing_ok=True)
            recusado.unlink(missing_ok=True)
        except OSError:  # outra cena, ou o servidor, recolheu junto (ou está lendo): fica para a próxima leitura da fila
            pass


def ja_chegou(fila: Path, x: dict) -> bool:
    """O que este pedido espera já veio pelo pedido anterior da mesma cena: está guardado, ou a cena está pegando agora (.pega, ver
    geracao._atrasada). Se a extensão lesse o pedido neste instante, gerava de novo."""
    vieram = (*(fila / "atrasadas").glob(f"{x.get('chave')}.*"), *(fila / "atrasadas").glob(f"{x['id']}.pega.*"))
    return any(f.suffix in MIDIAS[bool(x.get("video"))] for f in vieram)


def falta_um_video(fila: Path) -> bool:
    """Um vídeo recolhido há pouco ainda não chegou: a extensão termina o que começou antes de pegar o próximo pedido."""
    try:
        return any((ler_json(f) or {}).get("video") and time.time() - f.stat().st_mtime < VIDEO_LARGADO_S for f in (fila / "atrasadas").glob("*.json"))
    except OSError:  # chegou neste instante
        return True
