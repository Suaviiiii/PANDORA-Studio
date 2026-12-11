# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""A frase do registro quando a RAM fica perto do limite ao abrir um trabalhador da placa, e os programas que mais ocupam a
memória (separados de util.py, que tem teto de linhas; util reexporta maiores_programas)."""
from __future__ import annotations


def maiores_programas(n: int = 3) -> str:
    """Os n programas que mais ocupam a RAM agora ('nome X GB, ...'); vazio se a leitura falhar."""
    try:
        import psutil
        lidos = []
        for pr in psutil.process_iter(["name", "memory_info"]):
            mem = pr.info.get("memory_info")
            if mem:  # sem permissão de leitura volta None: fica de fora
                lidos.append((mem.rss, pr.info.get("name") or "?"))
        lidos.sort(reverse=True)
        return ", ".join(f"{nome} {rss / 2**30:.1f} GB" for rss, nome in lidos[:n])
    except Exception:
        return ""


def frase_ram(script: str) -> str:
    """'RAM perto do limite ao abrir X: em uso, total, limite e os maiores programas'; sem os números se a leitura falhar."""
    try:
        import psutil
        from .config import cfg
        vm = psutil.virtual_memory()
        gb = lambda b: f"{b / 2**30:.1f}".replace(".", ",")
        limite = vm.total * int(cfg().get("limite_ram_pct", 80)) / 100
        quem = maiores_programas()
        numeros = f": {gb(vm.total - vm.available)} GB em uso de {gb(vm.total)} GB, limite de {gb(limite)} GB" \
                  + (f"; os que mais ocupam: {quem}" if quem else "")
    except Exception:  # a frase nunca derruba a produção
        numeros = ""
    return f"  RAM perto do limite ao abrir {script}{numeros}. Feche o que puder"
