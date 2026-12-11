# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Espera de memória do render fora da trava da placa (auditoria 11/12). Os nomes continuam valendo em util
(util.esperar_memoria_do_render, util._RamCurta, util._RESSALVA); os de util entram na hora da chamada, e o
mock.patch dos testes em util.ram_curta e util.maiores_programas continua valendo."""
from __future__ import annotations

import threading
import time

from . import ram_baixa


class _RamCurta(Exception):
    """O render não cabe na RAM agora: rodar_gpu solta a trava da placa e espera a memória fora dela."""


_RESSALVA = threading.local()  # ok=True: a espera do PC abaixo do recomendado acabou e o próximo render abre assim mesmo


def esperar_memoria_do_render(desde: float) -> None:
    """Espera a RAM para o render SEM a trava da placa (auditoria 11/12: dentro dela, a outra produção que precisava da
    placa para terminar a etapa pesada e soltar a memória nunca andava). Alivia a memória parada dos outros programas a
    cada minuto e escreve no registro a cada 5 min. Passou de ESPERA_RENDER_MAX_S (contado de `desde`): para com o
    pedido claro de fechar programas e retomar, em vez de segurar a produção por horas. Abaixo da RAM recomendada
    (ram_baixa) a memória nunca sobra: espera pouco e grava com a ressalva de que o PC pode ficar lento."""
    import psutil
    from .util import (ESPERA_RENDER_MAX_S, ESPERA_RENDER_S, RAM_POR_SCRIPT, ErroGPU, aliviar_ram, log,
                       maiores_programas, ram_a_liberar, ram_curta)
    precisa, pouca = RAM_POR_SCRIPT["render_gpu.py"], ram_baixa.pouca()
    if time.time() - desde < 1:  # uma linha por espera, não uma por volta
        log(f"  RAM no limite: o render solta a placa e espera a memória baixar (até "
            f"{(ram_baixa.ESPERA_S if pouca else ESPERA_RENDER_MAX_S) // 60} min); feche outros programas e abas do navegador se puder")
    avisos = int((time.time() - desde) // ESPERA_RENDER_S)
    boas = 0
    while boas < 3:  # 3 leituras seguidas com folga (~10 s): a memória que oscila no limite não vira roda de pega-e-solta
        if not ram_curta(precisa):
            boas += 1
            if boas < 3:
                time.sleep(5)
            continue
        boas = 0
        esperou = time.time() - desde
        if pouca and esperou >= ram_baixa.ESPERA_S:
            log(ram_baixa.aviso())  # a ressalva: grava, e o PC pode ficar lento ou travar enquanto grava
            _RESSALVA.ok = True
            return
        if esperou >= ESPERA_RENDER_MAX_S:
            quem = maiores_programas()
            raise ErroGPU(f"Memória RAM no limite: o render esperou {ESPERA_RENDER_MAX_S // 60} min e não abriu para não "
                          f"travar o PC (faltam liberar uns {f'{max(0.1, ram_a_liberar(precisa)):.1f}'.replace('.', ',')} GB). Feche outros programas e as abas "
                          "do navegador que não estiver usando e retome o projeto" + (f" (quem mais ocupa: {quem})." if quem else "."))
        if esperou >= (avisos + 1) * ESPERA_RENDER_S:
            avisos += 1
            quem = maiores_programas()
            log(f"  RAM no limite: o render espera a memória há {esperou / 60:.0f} min; livre "
                f"{psutil.virtual_memory().available / 2**30:.1f} GB, precisa {precisa:.1f} GB"
                + (f"; quem mais ocupa: {quem}" if quem else "") + ". Feche programas se puder")
        time.sleep(5)
        if int(time.time() - desde) % 60 < 5:  # os programas de fora voltam a crescer: alivia de novo a cada minuto
            aliviar_ram()
