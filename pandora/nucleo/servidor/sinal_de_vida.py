# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Vigia de silêncio da produção (auditoria 11/12): quando ela deu sinal de vida pela última vez. Os nomes continuam
valendo em web (web.ultimo_sinal, web.CPU_VISTA)."""
from __future__ import annotations

import os
import re
import time
from pathlib import Path

from ..midia import mesma_cena
from ..producao.blocos import DENTRO
from ..util import ler_json

_RE_PARTE = re.compile(r"\b(\d+)\s*/\s*(\d+)\b")
_RE_LOG = re.compile(r"^\[\d{2}:\d{2}:\d{2}\]\s*")
_PASSOS_ROTEIRO = (
    ("pesquisando", 0.15),
    ("planejando", 0.28),
    ("sem planejamento", 0.28),
    ("Pandora Nerd: procurando", 0.82),
    ("Pandora Nerd: deixando", 0.90),
    ("tamanho ", 0.90),
    ("passe de voz", 0.92),
    ("ideias:", 0.95),
)


def andamento_etapa(pasta: Path, etapa: str | None) -> tuple[float, str]:
    """Fração estimada (0..0.95) e último passo legível da etapa atual lidos do fim de execucao.log."""
    if not etapa:
        return 0.0, ""
    log = pasta / "execucao.log"
    if not log.is_file():
        return 0.0, ""
    try:
        tam = log.stat().st_size
        with log.open("rb") as f:
            if tam > 8192:
                f.seek(tam - 8192)
            bloco = f.read().decode("utf-8", errors="replace")
    except OSError:
        return 0.0, ""
    linhas = [_RE_LOG.sub("", x).strip() for x in bloco.splitlines() if x.strip()]
    inicio = -1
    for i, ln in enumerate(linhas):
        if ln.startswith("▶ ") and etapa in ln:
            inicio = i
    recorte = linhas[inicio + 1:] if inicio >= 0 else linhas[-20:]
    if not recorte:
        return 0.0, ""
    passo, frac = "", 0.0
    for ln in recorte:
        if ln.startswith(("=====", "Projeto:", "processador:", "aviso:", "AVISO ", "✔ ", "✖ ", "⏸ ")):
            continue
        passo = ln[:90]
        if etapa == "roteiro":
            m = _RE_PARTE.search(ln) if "escrevendo parte" in ln.lower() else None
            if m and int(m.group(2)) > 0:
                k, n = min(int(m.group(1)), int(m.group(2))), int(m.group(2))
                frac = max(frac, round(0.30 + 0.45 * (k / n), 3))
            else:
                low = ln.lower()
                for chave, valor in _PASSOS_ROTEIRO:
                    if chave.lower() in low:
                        frac = max(frac, valor)
                        break
        else:
            m = _RE_PARTE.search(ln)
            if m and int(m.group(2)) > 0:
                k, n = min(int(m.group(1)), int(m.group(2))), int(m.group(2))
                frac = max(frac, round(min(0.95, max(0.05, k / n)), 3))
    if passo and frac == 0.0:
        frac = 0.08
    return min(0.95, frac), passo


# a ordem das etapas do vídeo (pandora/__main__.py, ETAPAS): com duas rodando no mesmo bloco, vale a mais adiante
ORDEM_NO_BLOCO = ("voz", "tempos", "direcao", "cenas_claude", "midia", "render_cenas", "legenda", "montagem", "miniatura", "animado")


def _cenas_prontas(pasta: Path) -> tuple[int, int]:
    """Cenas com mídia pronta para a direção de agora. Na refação ou na retomada o midia.json guarda as entradas da
    rodada anterior até cada cena ser refeita: só conta a entrada cuja assinatura bate com a cena (etapa_midia)."""
    cenas = ler_json(pasta / "direcao" / "cenas.json", []) or []
    por_n = {c.get("n"): c for c in cenas}
    prontas = sum(1 for r in ler_json(pasta / "midia" / "midia.json", []) or []
                  if r.get("n") in por_n and mesma_cena.vale(r.get("assinatura"), por_n[r["n"]]))
    return prontas, len(cenas)


def bloco_rodando(pasta: Path, bs: list) -> dict | None:
    """O que roda agora na produção em blocos. Relato de 11/12 (Discord): 15 min de mídia e a tela em "0 de 10", porque o
    contador só sobe com o bloco inteiro pronto. Vem da etapa marcada "rodando" no bloco; na mídia, das cenas prontas
    contra as da direção. O bloco da fila principal vem antes dos adiantados (voz e mídia do próximo correm ao lado)."""
    achados = []
    for k, b in enumerate(bs):
        dele = pasta / b["pasta"]
        try:
            etapas = (ler_json(dele / "projeto.json", {}) or {}).get("etapas") or {}
        except (OSError, ValueError):  # um arquivo preso ou defeituoso num bloco não derruba a lista de blocos
            continue
        rodando = [e for e, r in etapas.items() if (r or {}).get("status") == "rodando"]
        if rodando:
            e = max(rodando, key=lambda x: ORDEM_NO_BLOCO.index(x) if x in ORDEM_NO_BLOCO else -1)
            achados.append((b.get("estado") != "produzindo", k, e, dele))
    if not achados:
        return None
    adiantado, k, e, dele = min(achados)
    a = {"bloco": k + 1, "etapa": e, **({"adiantado": True} if adiantado else {})}
    if e == "midia":
        try:
            a["cena"], a["de"] = _cenas_prontas(dele)
        except (OSError, ValueError):
            pass
    return a


def andamento_dos_blocos(pasta: Path, ordem: list, etapas: dict) -> dict | None:
    """Produção em blocos (relato de 15/12 no Discord: "para no 10%"): o projeto principal só marca o roteiro enquanto cada
    bloco narra e faz as cenas na pasta dele, então a tela ficava em "produzindo em andamento" e 10% por horas. Devolve
    quanto das etapas dos blocos já ficou pronto (em etapas do vídeo), a etapa que roda num bloco e o passo legível."""
    # roteiro sendo refeito, ou uma etapa dos blocos rodando no próprio principal (produção inteira): a pasta de blocos é
    # velha. A marca da voz não serve: uma narração inteira que falhou antes fica sem ela durante os blocos (revisão de 15/12).
    # um "rodando" velho no principal (produção inteira que morreu e depois seguiu em blocos) é apagado pela produção ao começar
    # os blocos (Projeto.esquecer_rodando). shortcut: no render da produção inteira os blocos velhos ainda somam um pouco
    if (etapas.get("roteiro") or {}).get("status") != "ok" or any((etapas.get(x) or {}).get("status") == "rodando" for x in DENTRO if x != "render_cenas"):
        return None
    try:  # arquivo defeituoso ou preso: a tela fica como antes, sem derrubar o resumo do projeto
        bs = (ler_json(pasta / "blocos" / "blocos.json", {}) or {}).get("blocos") or []
    except (OSError, ValueError):
        return None
    if not bs:
        return None
    dentro = [x for x in ordem if x in DENTRO and (etapas.get(x) or {}).get("status") != "ok"]  # o principal ainda não marcou
    prontas = 0
    for b in bs if dentro else []:
        try:
            dele = (ler_json(pasta / b["pasta"] / "projeto.json", {}) or {}).get("etapas") or {}
        except (OSError, ValueError):
            continue
        prontas += sum(1 for x in dentro if (dele.get(x) or {}).get("status") == "ok")
    a, frac, passo = bloco_rodando(pasta, bs), 0.0, ""
    if a and "de" in a:  # na mídia: as cenas prontas contra as da direção
        frac, passo = a["cena"] / max(1, a["de"]), f"cena {a['cena']} de {a['de']}"
    elif a:  # os blocos escrevem no registro do projeto principal
        frac, passo = andamento_etapa(pasta, a["etapa"])
    if a:
        passo = f"bloco {a['bloco']} de {len(bs)}" + (f" · {passo}" if passo else "")
    conta = a is not None and a["etapa"] in dentro  # a parte da etapa que roda só conta se o principal ainda não a marcou
    return {"feitas": (prontas + (frac if conta else 0.0)) / len(bs), "etapa": a["etapa"] if a and a["etapa"] in DENTRO else None,
            "passo": passo}


CPU_VISTA: dict[int, list] = {}  # pid da produção -> [processador somado da árvore, quando subiu por último]


def ultimo_sinal(pasta: Path, pid: int) -> float:
    """Quando a produção deu sinal de vida pela última vez (auditoria 11/12: 2h26 muda com a tela dizendo "rodando"):
    arquivo novo no projeto ou nas pastas de trabalho (o registro ganha uma linha a cada 5 min nas esperas longas),
    a trava da placa com um processo desta produção (o trabalho na placa tem vigia próprio) ou processador andando."""
    import psutil
    from ..util import dono_da_trava
    t = 0.0
    # + cada bloco, as pastas de trabalho dele e a pasta de cada cena da mídia (relato de 11/12: o trabalho do bloco fica
    # um e dois níveis abaixo, e as esperas de rede da voz, da direção e dos downloads não gastam processador)
    fundo = [x for g in ("blocos/*", "blocos/*/*", "blocos/*/midia/*", "midia/*") for x in pasta.glob(g) if x.is_dir()]
    for d in [pasta] + [x for x in pasta.iterdir() if x.is_dir()] + fundo:
        try:
            with os.scandir(d) as it:
                t = max([t] + [x.stat().st_mtime for x in it if x.is_file()])
        except OSError:
            pass
    try:  # o registro fica aberto durante a produção: no Windows a data lida pela pasta atrasa; a do arquivo não
        t = max(t, os.stat(pasta / "execucao.log").st_mtime)
    except OSError:
        pass
    try:
        pai = psutil.Process(pid)
        arvore = [pai] + pai.children(recursive=True)
        if int(dono_da_trava().get("pid") or 0) in {x.pid for x in arvore}:
            t = max(t, float(dono_da_trava().get("atualizado") or 0))
        cpu = 0.0
        for x in arvore:
            try:
                cpu += sum(x.cpu_times()[:2])
            except psutil.Error:
                pass
        visto = CPU_VISTA.get(pid)
        if not visto:  # 1ª leitura (estúdio recém-aberto): só a base; não conta como sinal agora
            CPU_VISTA[pid] = [cpu, 0.0]
        elif cpu > visto[0] + 2:  # 2 s de processador desde a última subida: FFmpeg, Node ou Python trabalhando
            CPU_VISTA[pid] = [cpu, time.time()]
        elif cpu < visto[0]:  # um filho pesado terminou e a soma caiu: nova base, sem mexer na hora
            visto[0] = cpu
        t = max(t, CPU_VISTA[pid][1])
    except (psutil.Error, ValueError):
        pass
    return t
