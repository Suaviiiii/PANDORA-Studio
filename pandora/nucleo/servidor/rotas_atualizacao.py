# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Buscar atualização, só na versão grátis (pedido do Suavi, 10/12): o botão da barra da esquerda confere o GitHub e,
se houver versão nova, avança a pasta até ela (git fetch + merge --ff-only), o mesmo que o ATUALIZAR_PANDORA.bat faz.

- POST /api/atualizacao/buscar  -> {mudou, msg, reinstalar}
Projetos, vozes, configuração e programas instalados ficam fora do git (.gitignore): atualizar não mexe neles. Com
produção rodando, só avisa que há versão nova: trocar o código no meio estragaria a produção."""
from __future__ import annotations

import os
import subprocess
import threading
from pathlib import Path

from ..util import PROGRAMA, rodar_com_prazo

ZIP = ("Esta pasta veio de um ZIP, sem o git. Para atualizar, baixe o ZIP novo no GitHub e copie o conteúdo da pasta de "
       "dentro dele por cima desta, aceitando substituir. Projetos, vozes e configuração não são tocados.")
_TRAVA = threading.Lock()


def _git(pasta: Path, *args) -> tuple[bool, str]:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")  # o repositório é público: sem isto, um pedido de senha travaria o git
    r = rodar_com_prazo(["git", "-C", str(pasta), *args], text=True, encoding="utf-8", errors="replace", timeout=180, env=env)
    return r.returncode == 0, (r.stdout if r.returncode == 0 else r.stderr or r.stdout or "").strip()


def _rodando() -> list[str]:
    """Produções vivas: as da interface (execucao.pid) e as do terminal, que não gravam o pid. Como no Reinado, todo
    `-m pandora` que não é o servidor nem a ponte pode estar produzindo."""
    from ..reinado.estado import _SO_SERVE
    from ..reinado.leitura import processos
    from .web import PASTA_PROJETOS, _pid_vivo
    vivos = [a.parent.name for a in PASTA_PROJETOS.glob("*/execucao.pid") if _pid_vivo(a.parent)]
    terminal = any("-m pandora" in v["cmd"] and not _SO_SERVE.search(v["cmd"]) for v in (processos(forcar=True) or {}).values())
    return vivos or (["aberta pelo terminal"] if terminal else [])


def _versao(pasta: Path) -> str:
    try:
        return (pasta / "VERSAO.txt").read_text(encoding="utf-8").splitlines()[0].strip()
    except (OSError, IndexError):
        return "a versão nova"


def _buscar(pasta: Path) -> dict:
    nada = lambda msg: {"mudou": False, "msg": msg}  # noqa: E731
    if not (pasta / ".git").exists():
        return nada(ZIP)
    ok, saida = _git(pasta, "fetch", "--quiet")
    if not ok:
        return nada("Não consegui falar com o GitHub (sem internet ou o GitHub fora do ar). Nada foi mudado. "
                    "Mensagem do git: " + " ".join(saida.split())[:400])
    ok, novas = _git(pasta, "rev-list", "--count", "HEAD..@{u}")
    if not ok:
        return nada("Não achei de onde esta pasta veio no GitHub. Nada foi mudado. Mensagem do git: " + " ".join(novas.split())[:400])
    if novas == "0":
        return nada("Não há mudanças: você já está na versão mais nova.")
    from .web import _TRAVA_INICIAR  # a mesma trava de iniciar produção: nenhuma começa no meio da troca do código
    with _TRAVA_INICIAR:
        vivos = _rodando()
        if vivos:
            return nada(f"Há uma versão nova, mas há produção rodando ({', '.join(vivos)}). Espere terminar e clique de novo.")
        _, de = _git(pasta, "rev-parse", "HEAD")
        ok, saida = _git(pasta, "merge", "--ff-only", "--quiet", "@{u}")  # só local: o fetch acima já baixou tudo
    if not ok:
        return nada("Não atualizei: algum arquivo do programa foi mudado nesta pasta, ou o git recusou. Nada foi apagado. "
                    "Se não entender, mostre esta mensagem à sua IA: " + " ".join(saida.split())[:400])
    # o que o instalar.ps1 lê: mudou, a versão nova pede programa, pacote ou voz que esta pasta ainda não tem
    _, pede = _git(pasta, "diff", "--name-only", de, "HEAD", "--", "requirements.txt", "instalador", "INSTALAR_PANDORA.bat",
                   "motor_html/package.json", "motor_html/package-lock.json", "pacotes/vozes-prontas.zip")
    msg = f"Atualizado para {_versao(pasta)}. Feche o PANDORA e abra de novo para usar a versão nova."
    if pede:
        msg += " Antes de abrir, rode INSTALAR_PANDORA.bat: a versão nova pede programas novos, e ele só baixa o que faltar."
    return {"mudou": True, "msg": msg, "reinstalar": bool(pede)}


def buscar(pasta: Path = PROGRAMA) -> dict:
    if not _TRAVA.acquire(blocking=False):
        return {"mudou": False, "msg": "Já estou buscando a atualização. Espere a resposta."}
    try:
        return _buscar(pasta)
    except FileNotFoundError:
        return {"mudou": False, "msg": "Falta o programa git neste PC (site oficial: git-scm.com). Nada foi mudado."}
    except subprocess.TimeoutExpired:
        return {"mudou": False, "msg": "O GitHub demorou demais para responder. Nada foi mudado; tente de novo daqui a pouco."}
    finally:
        _TRAVA.release()


def POST(partes, dados, h):
    if partes == ["api", "atualizacao", "buscar"]:
        return buscar()
    return None
