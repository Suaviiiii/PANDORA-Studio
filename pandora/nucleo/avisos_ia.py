# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""O vídeo parou por causa de uma IA de texto: a frase para quem não é técnico (16/12, com os relatos do Discord): qual
IA, por quê e onde resolver no PANDORA. A etapa grava a frase no campo "erro_simples"; o "erro" técnico fica como era
(o plugue, o Registro e o suporte leem ele).

O erro final do llm.perguntar junta as IAs da fila assim: "Nenhuma IA de '<função>' conseguiu responder em '<etapa>':
<IA> <o que houve>: <detalhe> | <IA> <o que houve>: <detalhe>". Os lugares citados são os nomes que a tela mostra.
"""
from __future__ import annotations

import re

CONTINUAR = "Depois, continue o vídeo de onde parou."
CONTAS = 'Ajustes › IA de texto › Suas contas (botão "Verificar login" e, se pedir, "Entrar na minha conta")'
QUEM_FAZ = "Ajustes › IA de texto › Quem faz cada função"
PROGRAMAS = "Ajustes › Conexões › Programas de IA no PC"
CHAVES = "Ajustes › Conexões › Serviços por chave"
PLUGUE = "Ajustes › Conexões › IAs conectadas"

_JUNTO = re.compile(r"conseguiu responder em '[^']*': ")
_PEDACO = re.compile(r"(?P<ia>.+?) (?P<oque>sem cota|não respondeu no prazo|indisponível|deu erro): (?P<det>.*)", re.S)
# a régua de login do servidor e da tela (llm._LOGIN_VENCEU, RE_LOGIN), mais o "sem login" que o PANDORA escreve
_LOGIN = re.compile(r"sem login|not (logged|signed) in|log ?in required|please (log|sign) ?in|unauthori[sz]ed|\b401\b|"
                    r"fail(ed|ure)? to authenticate|authentication (failed|error|required|expired)|session expired|"
                    r"token (has )?expired|o login do \w+ venceu", re.I)
_SEM_PROGRAMA = re.compile(r"não encontrad|instalado com defeito|instalad[ao] à parte|não está neste PC|"
                           r"Só existe o Claude Code que vem dentro", re.I)
_VOLTA = re.compile(r"\(volta (?:em|às) [^)]+\)")
PROGRAMAS_DE_IA = (("Claude", "Claude Code"), ("Codex", "Codex"), ("Antigravity", "Antigravity"), ("OpenCode", "OpenCode"))


def _programa(ia: str) -> tuple[str, str]:
    """("Claude Code", "Claude") pelo nome que o llm.nome_ia escreve; ("", "IA guia") = plugue; (nome, "") = o resto."""
    if ia.startswith("IA guia") or "plugue" in ia:
        return "", "IA guia"
    return next(((longo, curto) for curto, longo in PROGRAMAS_DE_IA if ia.startswith(curto)), (ia, ""))


def _causa(oque: str, det: str, curto: str) -> str:
    if curto == "IA guia":
        return "plugue"
    if oque == "sem cota" or "a cota de uso da IA acabou" in det:
        return "cota"
    if _LOGIN.search(det):
        return "login"
    if "não tem mais o modelo" in det:
        return "modelo"
    if _SEM_PROGRAMA.search(det):
        return "falta"
    return "prazo" if oque == "não respondeu no prazo" else "erro"


def _frase(prog: str, curto: str, causa: str, det: str, outra: str) -> tuple[str, str]:
    """(o que houve, o que fazer) em português simples; `outra` = a saída por outra IA."""
    if causa == "plugue":  # parou de pegar ou nunca ligou: as duas saídas servem
        return ("a sua IA ligada pelo plugue do PANDORA não está pegando as tarefas",
                'Na janela em que você ligou a sua IA ao PANDORA (Claude Code, Codex, Antigravity ou OpenCode), escreva '
                f'"continue" (se ainda não ligou nenhuma, veja como em {PLUGUE}); ou desligue "A IA conectada escreve" '
                "lá mesmo, para o PANDORA chamar sozinho as IAs do seu PC.")
    if not curto and prog != "modelo local":  # serviço por chave (OpenAI, OpenRouter, Gemini...)
        if causa == "cota":
            return f"o saldo ou o limite da sua chave de {prog} acabou", f"Confira a chave em {CHAVES} ou {outra}."
        return f"a sua chave de {prog} não funcionou ou está faltando", f"Confira a chave em {CHAVES} ou {outra}."
    if not curto:  # o modelo local: não tem login, cota nem programa a instalar
        causa = "prazo" if causa == "prazo" else "erro"
    if causa == "login":
        return (f"o {prog} do seu PC não está conectado na sua conta (o login do {curto} venceu ou não foi feito)",
                f"Entre de novo na sua conta em {CONTAS}.")
    if causa == "cota":
        volta = _VOLTA.search(det)
        return (f"a cota do seu plano no {prog} acabou por agora" + (f" {volta.group(0)}" if volta else ""),
                f"Espere a cota voltar ou {outra}.")
    if causa == "modelo":
        return f"o modelo escolhido no {prog} não existe mais na sua conta", "Escolha outro modelo em Ajustes › IA de texto."
    if causa == "falta":
        return (f"o {prog} não está instalado por inteiro (ou não abre) neste PC",
                f"Veja o que falta em {PROGRAMAS} ou {outra}.")
    o_que = "demorou demais para responder" if causa == "prazo" else "respondeu com um erro"
    return f"o {prog} {o_que}", f"Tente de novo; se repetir, {outra}."


def leigo(texto: str, etapa: str = "") -> str:
    """A frase simples ("" = o erro não diz qual IA falhou nem por quê: vale só o texto técnico)."""
    junto = _JUNTO.search(texto)
    if junto:
        pedacos = [m.groupdict() for p in texto[junto.end():].split(" | ") if (m := _PEDACO.fullmatch(p.strip()))]
    else:  # erro de uma IA só, sem a fila ("Claude sem login: ..."): só quando começa pelo nome dela e a causa é certa
        prog = next((curto for curto, _ in PROGRAMAS_DE_IA if texto.lower().startswith(curto.lower())), "")
        pedacos = [{"ia": prog, "oque": "", "det": texto}] if prog else []
    animado = "animado" in etapa  # só o Claude Code e a IA do plugue gravam as cenas: trocar de IA não serve
    outra = f"ligue a sua IA pelo plugue do PANDORA em {PLUGUE}" if animado else f"escolha outra IA em {QUEM_FAZ}"
    vistos, ditos = set(), []
    for p in pedacos:
        prog, curto = _programa(p["ia"])
        causa = _causa(p["oque"], p["det"], curto)
        if not junto and causa not in ("login", "cota", "falta"):
            continue
        if (prog, causa) not in vistos:  # o Opus e o Sonnet sem login são o mesmo Claude Code sem login
            vistos.add((prog, causa))
            ditos.append(_frase(prog, curto, causa, p["det"], outra))
    if not ditos:
        return ""
    fazer = list(dict.fromkeys(f for _, f in ditos))[:2]
    return ("A produção parou porque " + "; e ".join(h for h, _ in ditos) + ". "
            + ("O vídeo 100% animado precisa do Claude Code ou de uma IA ligada pelo plugue: só elas gravam as cenas. "
               if animado else "") + " ".join(fazer) + f" {CONTINUAR}")


def frase_simples(texto: str, ia: str | None, etapa: str = "") -> str:
    """O campo "erro_simples" da etapa que parou: a frase quando parou por uma IA (ia = projeto.falha_da_ia), senão ""."""
    return leigo(texto, etapa) if ia else ""
