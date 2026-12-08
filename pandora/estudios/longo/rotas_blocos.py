# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Rotas da produção em blocos ao vivo (pandora/nucleo/producao/blocos.py), para a interface ligar.

- GET  /api/blocos/<projeto>                   modo e lista dos blocos (estado, decisão, prévia, tempo)
- POST /api/blocos/<projeto>/modo              {modo: "manual" | "automatico" | null}  (null = produção inteira, como antes)
- POST /api/blocos/<projeto>/automatico        {ligado}: a chave "100% automático / Passo a passo" (roteiro, blocos e
                                                montagem); vale na próxima porta e, parado esperando, retoma sozinho
- POST /api/blocos/<projeto>/<n>/aprovar       aprova o bloco n (1, 2, ...) e segue a produção
- POST /api/blocos/<projeto>/<n>/reprovar      {desde: "voz" | "direcao" | "midia" | ...}  refaz só aquele bloco;
                                                {planos: true}: só os planos recusados pelo revisor visual, desde a mídia
"""
from __future__ import annotations

from ...nucleo.producao import blocos
from ...nucleo.projeto import Projeto


def campos(d: dict, out: dict) -> None:
    if "blocos_ao_vivo" in d:
        out["blocos_ao_vivo"] = d["blocos_ao_vivo"] if d["blocos_ao_vivo"] in blocos.MODOS else None


def _seguir(nome: str) -> bool:
    """Retoma a produção; se ela já está rodando, o laço dela lê a decisão nova sozinho."""
    from ...nucleo.servidor.web import _iniciar
    try:
        _iniciar(nome)
        return True
    except ValueError:
        return False


def esperando(p) -> bool:
    """Parado numa porta: roteiro sem aprovação, bloco pronto sem decisão ou cenas prontas antes da montagem."""
    from ...nucleo.servidor.web import _pid_vivo
    if _pid_vivo(p.pasta):
        return False
    ok = lambda n: (p.m["etapas"].get(n) or {}).get("status") == "ok"  # noqa: E731
    if ok("montagem"):
        return False
    return (ok("roteiro") and not ok("voz")) or ok("render_cenas") or any(b.get("estado") == "pronto" and not b.get("decisao") for b in blocos.ler(p))


def chave(pasta, nome: str, ligado: bool) -> dict:
    from ...nucleo.projeto import CHAVE_PRODUCAO
    from ...nucleo.util import gravar_json
    from ...nucleo.servidor.web import _configurar, _pid_vivo
    import time
    gravar_json(pasta / CHAVE_PRODUCAO, {"automatico": ligado, "quando": time.strftime("%Y-%m-%d %H:%M:%S")})
    if not _pid_vivo(pasta):  # parado: a entrada também fica igual à chave (rodando, o processo regravaria por cima)
        campos = {"revisao": "direto" if ligado else "parar"}
        if blocos.modo(Projeto(pasta)) in blocos.MODOS:  # projeto antigo que narrou inteiro continua inteiro
            campos["blocos_ao_vivo"] = "automatico" if ligado else "manual"
        _configurar(pasta, campos)
    seguiu = ligado and esperando(Projeto(pasta)) and _seguir(nome)
    return {"ok": True, "automatico": ligado, "seguiu": bool(seguiu)}


def GET(partes, dados, h):
    if len(partes) == 3 and partes[:2] == ["api", "blocos"]:
        p = Projeto(h._projeto(partes[2]))
        bs, t = blocos.ler(p), 0.0
        from ...nucleo.producao.revisor_visual import _pasta_bloco
        from ...nucleo.util import ler_json
        for k, b in enumerate(bs):  # linha do tempo: onde cada bloco começa no vídeo final (None até os anteriores terem voz)
            b["inicio_s"] = b.get("inicio_s", None if t is None else round(t, 2))  # o exato da junção, quando já houve
            if b.get("revisao"):  # quantos planos o revisor visual já mandou refazer (o automático refaz sozinho)
                cenas = ler_json(_pasta_bloco(p, k) / "direcao" / "cenas.json") or []
                b["revisao"]["refeitos"] = sum(1 for c in cenas if c.get("revisor_tentativas"))
            t = None if t is None or b.get("duracao") is None else t + b["duracao"]
        restante = blocos.previsao(bs)
        return {"modo": blocos.modo(p), "ligado": blocos.ligado(p), "blocos": bs, "total_s": t, "restante_min": restante}
    return None


def POST(partes, dados, h):
    if partes[:2] != ["api", "blocos"] or len(partes) < 4:
        return None
    pasta = h._projeto(partes[2])
    if len(partes) == 4 and partes[3] == "automatico":
        return chave(pasta, partes[2], bool(dados.get("ligado")))
    if len(partes) == 4 and partes[3] == "modo":
        from ...nucleo.servidor.web import _configurar
        _configurar(pasta, {"blocos_ao_vivo": dados.get("modo")})
        p = Projeto(pasta)
        return {"ok": True, "modo": p.entrada.get("blocos_ao_vivo"), "ligado": blocos.ligado(p)}
    if len(partes) == 5 and partes[3].isdigit() and partes[4] in ("aprovar", "reprovar"):
        p, k = Projeto(pasta), int(partes[3]) - 1
        bs = blocos.ler(p)
        if not 0 <= k < len(bs) or bs[k].get("estado") != "pronto":
            raise ValueError(f"O bloco {k + 1} ainda não tem prévia pronta para decidir.")
        if partes[4] == "aprovar":
            b = blocos.mexer(p, k, decisao="aprovado")
        else:
            desde = dados.get("desde") or "voz"
            if desde not in blocos.DESDE:
                raise ValueError(f"Refazer desde onde? Use um destes: {', '.join(blocos.DESDE)}.")
            if dados.get("planos"):  # "Refazer estes planos": só os planos recusados pelo revisor visual, desde a mídia
                from ...nucleo.producao.revisor_visual import marcar_refazer
                if not (bs[k].get("revisao") or {}).get("refazer") or not marcar_refazer(p, k, bs[k]["revisao"]):
                    raise ValueError("Nenhum plano deste bloco para refazer (ou já foi refeito o máximo de vezes: veja as pendências).")
                desde = "midia"
            b = blocos.mexer(p, k, decisao="reprovado", desde=desde)
        return {"ok": True, "bloco": b, "retomou": _seguir(pasta.name)}
    return None
