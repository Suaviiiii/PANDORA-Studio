# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""IA guia: qualquer IA conectada pelo MCP (Antigravity, Codex, Claude Code...) assume a produção.

Com o modo "IA guia escreve" ligado (áreas com modelo "agente" em Configurar APIs), cada pedido de texto do PANDORA
(pesquisa, plano, roteiro, revisão, direção, avaliação) vira uma tarefa em cache/tarefas_ia/: a IA conectada pega,
resolve com as próprias ferramentas e devolve no formato pedido. A produção espera a resposta. Os arquivos servem
para o servidor web, o processo da produção e o servidor MCP ao mesmo tempo.
"""
from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path

from .util import RAIZ, gravar_json, ler_json, log

PASTA = RAIZ / "cache" / "tarefas_ia"
ESTADO = RAIZ / "cache" / "ia_guia.json"
CONECTADA_S = 180  # sem sinal da IA há mais que isso: aparece como desconectada (o "aguardar" do plugue renova a cada minuto)
# sem nenhum sinal há mais que isso, a etapa entregue à IA guia falha na hora em vez de esperar 2 h (11/12): dá tempo de
# a pessoa ligar a produção na tela e depois pedir à IA dela para pegar as tarefas
VIVA_S = 1200
DESISTE_S = 600  # a tarefa que ninguém pegou em 10 min, com a IA calada: a reserva assume ou a etapa para com aviso (16/12)
ARMADILHAS = ["a produção fica parada até a sua resposta",
              "responda uma vez só: a resposta repetida é ignorada (vale a primeira)",
              "só o objeto JSON do formato_resposta, sem texto em volta e sem campo a mais",
              "não invente fato, número, data, citação ou link: o que não tem fonte vira pendência"]


def registrar_conexao(cliente: str) -> None:
    e = ler_json(ESTADO, {}) or {}
    agora = time.time()
    if e.get("cliente") != cliente or agora - e.get("ultimo", 0) > CONECTADA_S:
        e["desde"] = agora
    e.update(cliente=cliente[:80], ultimo=agora)
    gravar_json(ESTADO, e)


def viva() -> bool:
    """A IA do plugue deu sinal há menos de VIVA_S: pega a tarefa. A produção, a reserva e a conferência do vídeo animado
    usam esta mesma regra (13/12: a reserva olhava os 3 minutos da tela e recusava um plugue que a produção aceitaria)."""
    return time.time() - (estado().get("ultimo") or 0) <= VIVA_S


def estado() -> dict:
    e = ler_json(ESTADO, {}) or {}
    conectada = time.time() - e.get("ultimo", 0) < CONECTADA_S
    return {"conectada": conectada, "cliente": e.get("cliente"), "ultimo": e.get("ultimo"), "pendentes": len(pendentes())}


def criar(etapa: str, sistema: str | None, prompt: str, schema: dict, ferramentas: list | None, pasta: Path | None,
          projeto: str | None) -> str:
    tid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    gravar_json(PASTA / f"{tid}.json", {
        "id": tid, "etapa": etapa, "projeto": projeto, "criada": time.strftime("%Y-%m-%d %H:%M:%S"), "estado": "pendente",
        "pid": os.getpid(),  # quem espera a resposta: se esse processo acabou (produção cancelada), a tarefa é cancelada
        "sistema": sistema, "pedido": prompt, "formato_resposta": schema, "ferramentas_sugeridas": ferramentas or [],
        "pasta_de_arquivos": str(pasta) if pasta else None,
        # o trilho vai na própria tarefa: a IA que a pega não precisa lembrar das instruções (meta: IA barata, mesma qualidade)
        "proximo_passo": f"responder_tarefa com id='{tid}' e um objeto JSON com todos os campos obrigatórios do formato_resposta",
        "armadilhas": ARMADILHAS})
    return tid


class NinguemPegou(TimeoutError):
    """A IA do plugue encerrou a vez dela e ninguém pegou a tarefa: a reserva assume (16/12: o vídeo esperava 2 h)."""


def esperar(tid: str, timeout: int) -> dict:
    """Espera a IA guia responder. Avisa no registro o que fazer; a tarefa que ninguém pega em DESISTE_S é cancelada."""
    arq, resp = PASTA / f"{tid}.json", PASTA / f"{tid}.resposta.json"
    inicio = linha = time.time()
    fim, aviso = inicio + timeout, 0.0
    while time.time() < fim:
        if time.time() - linha >= 300:  # de 5 em 5 min no registro: espera longa não parece produção travada (11/12)
            linha = time.time()
            log(f"  aguardando a IA guia responder a tarefa {tid} há {(linha - inicio) / 60:.0f} min")
        if resp.exists():
            dados = ler_json(resp)
            t = ler_json(arq, {}) or {}
            t["estado"] = "respondida"
            gravar_json(arq, t)
            return dados
        ultimo = (ler_json(ESTADO, {}) or {}).get("ultimo") or 0
        calada = time.time() - ultimo >= CONECTADA_S
        pegada = calada and (ler_json(arq, {}) or {}).get("estado") == "pegada"
        if calada and not pegada and time.time() - inicio >= DESISTE_S:
            t = ler_json(arq, {}) or {}
            t["estado"] = "cancelada"  # a IA que voltar depois não responde uma tarefa que ninguém mais lê
            gravar_json(arq, t)
            raise NinguemPegou(f"a sua IA ligada pelo plugue do PANDORA parou de pegar as tarefas (último sinal há "
                               f"{(time.time() - ultimo) / 60:.0f} min) e ninguém pegou '{t.get('etapa')}' em {DESISTE_S // 60} min")
        if calada and time.time() - aviso >= 300:  # de 5 em 5 min, dizendo o que fazer
            if not pegada or time.time() - ultimo >= 600:  # pegou e está escrevendo: só depois de 10 min sem sinal
                aviso = time.time()
                ha = f"{(aviso - ultimo) / 60:.0f} min"
                log("  aguardando a IA guia: nenhuma IA está ligada pelo plugue do PANDORA. Abra a sua IA (Claude Code, Codex, "
                    "Antigravity ou OpenCode) e peça para ela pegar as tarefas do PANDORA" if not ultimo else
                    f"  a sua IA pegou a tarefa e está sem dar sinal há {ha}: se a janela dela estiver parada, escreva "
                    "\"continue\" nela" if pegada else
                    f"  a sua IA parou de pegar as tarefas (último sinal há {ha}): na janela em que você ligou a sua IA ao "
                    f"PANDORA (Claude Code, Codex, Antigravity ou OpenCode), escreva \"continue\". Se ninguém pegar em "
                    f"{DESISTE_S // 60} min, o PANDORA passa a tarefa para outra IA do seu PC ou para com aviso")
        time.sleep(2)
    t = ler_json(arq, {}) or {}
    t["estado"] = "expirada"
    gravar_json(arq, t)
    raise TimeoutError(f"a IA guia não respondeu a tarefa {tid} em {timeout // 60} min")


def _quem_espera_vivo(t: dict) -> bool:
    """O processo que criou a tarefa ainda espera a resposta? Tarefa antiga, sem pid, conta como viva (como antes)."""
    if not t.get("pid"):
        return True
    try:
        import psutil
        return psutil.pid_exists(int(t["pid"]))
    except (ImportError, ValueError, TypeError):
        return True


def pendentes() -> list[dict]:
    if not PASTA.exists():
        return []
    out = []
    for f in sorted(PASTA.glob("*.json")):
        if f.name.endswith(".resposta.json"):
            continue
        t = ler_json(f, {}) or {}
        if t.get("estado") in ("pendente", "pegada") and not (PASTA / f"{t['id']}.resposta.json").exists():
            if not _quem_espera_vivo(t):  # auditoria do amigo: tarefa de produção cancelada ficava pendente para sempre
                t["estado"] = "cancelada"
                gravar_json(f, t)
                continue
            out.append({k: t.get(k) for k in ("id", "etapa", "projeto", "criada", "estado")})
    return out


def pegar(tid: str | None = None) -> dict | None:
    """A próxima tarefa pendente (ou a pedida), inteira: instrução, pedido e formato da resposta."""
    lista = pendentes()
    if not lista:
        return None
    alvo = next((x for x in lista if x["id"] == tid), None) if tid else lista[0]
    if not alvo:
        return None
    arq = PASTA / f"{alvo['id']}.json"
    t = ler_json(arq)
    t["estado"] = "pegada"
    gravar_json(arq, t)
    return t


def responder(tid: str, resposta) -> dict:
    """Guarda a resposta depois de conferir os campos obrigatórios do formato pedido."""
    import os
    import re
    tid = str(tid or "")
    arq = PASTA / f"{tid}.json"
    if not re.fullmatch(r"[\w\-]+", tid) or not arq.exists():
        raise ValueError("Tarefa não encontrada.")
    if isinstance(resposta, str):
        try:
            resposta = json.loads(resposta)
        except ValueError:
            raise ValueError("A resposta precisa ser um objeto JSON no formato_resposta da tarefa.")
    t = ler_json(arq)
    final = PASTA / f"{tid}.resposta.json"
    repetida = {"ok": True, "id": tid, "repetida": True, "aviso": "esta tarefa já tinha resposta (ou já expirou): nada mudou"}
    if t.get("estado") in ("respondida", "expirada") or final.exists():
        # reenviar não duplica nem troca o que a produção já leu (ou vai ler): vale a primeira resposta
        return {**repetida, "restantes": len(pendentes())}
    if not isinstance(resposta, dict):
        raise ValueError("A resposta precisa ser um objeto JSON no formato_resposta da tarefa.")
    fmt = t.get("formato_resposta") or {}
    falta = [k for k in fmt.get("required", []) if k not in resposta]
    if falta:
        raise ValueError(f"Resposta incompleta: faltam os campos {falta} do formato_resposta.")
    if fmt.get("additionalProperties") is False:
        sobra = sorted(set(resposta) - set(fmt.get("properties") or {}))
        if sobra:
            raise ValueError(f"Campos fora do formato_resposta: {sobra}.")
    tmp = PASTA / f"{tid}.{uuid.uuid4().hex[:8]}.parcial"
    tmp.write_text(json.dumps(resposta, ensure_ascii=False), encoding="utf-8")
    try:
        os.rename(tmp, final)  # no Windows falha se outra resposta chegou antes: a primeira vale, e quem espera nunca lê pela metade
    except FileExistsError:
        tmp.unlink(missing_ok=True)
        return {**repetida, "restantes": len(pendentes())}
    return {"ok": True, "id": tid, "restantes": len(pendentes())}
