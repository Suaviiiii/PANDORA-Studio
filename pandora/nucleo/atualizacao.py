# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Buscar atualização e número da versão, só na versão grátis (núcleo; as rotas ficam em servidor/rotas_atualizacao.py).
se houver versão nova, avança a pasta até ela (git fetch + merge --ff-only), o mesmo que o ATUALIZAR_PANDORA.bat faz.

- POST /api/atualizacao/buscar  -> {mudou, msg, reinstalar} ou, sem nada para baixar, {mudou, em_dia, msg}
- GET  /api/atualizacao/versao   -> {estado, curta, msg, reabrir, local, publicada}: a última conferência (a cada 30 min)
- POST /api/atualizacao/conferir -> o mesmo, conferindo agora
- GET  /api/atualizacao/novidades -> {atual, notas, abrir}: as notas do NOVIDADES.md (janela O que mudou)
- POST /api/atualizacao/novidades/vistas -> marca que a janela já mostrou as notas desta versão
estado: "atualizado", "nova" ou "sem_conferir". Nunca "atualizado" sem ter lido a versão publicada: sem internet, sem
resposta do GitHub ou sem número para comparar, a tela diz que não conseguiu conferir.
Projetos, vozes, configuração e programas instalados ficam fora do git (.gitignore): atualizar não mexe neles. Com
produção rodando, só avisa que há versão nova: trocar o código no meio estragaria a produção."""
from __future__ import annotations

import filecmp
import http.client
import os
import re
import shutil
import stat
import subprocess
import tempfile
import threading
import time
import urllib.request
import zipfile
from pathlib import Path

from .execucao import rodando
from .util import PROGRAMA, RAIZ, rodar_com_prazo

ZIP_URL = "https://github.com/Suaviiiii/PANDORA-Studio/archive/refs/heads/main.zip"
_PEDE_INSTALADOR = ("requirements.txt", "instalador", "INSTALAR_PANDORA.bat",
                    "motor_html/package.json", "motor_html/package-lock.json", "pacotes/vozes-prontas.zip")
_PRESERVAR_ZIP = frozenset({"projetos", "vozes", "cache", ".venv", "logs", "dados", "config.json",
                            ".git", "biblioteca", "reinado_dados", "runtime", "biblioteca_audio"})
_TRAVA = threading.Lock()


def _git(pasta: Path, *args) -> tuple[bool, str]:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")  # o repositório é público: sem isto, um pedido de senha travaria o git
    # pastas clonadas por Codex Sandbox / outro usuário disparam "dubious ownership" no Git do Windows: libera só esta pasta
    seguro = pasta.resolve().as_posix()
    r = rodar_com_prazo(["git", "-c", f"safe.directory={seguro}", "-C", str(pasta), *args],
                        text=True, encoding="utf-8", errors="replace", timeout=180, env=env)
    return r.returncode == 0, (r.stdout if r.returncode == 0 else r.stderr or r.stdout or "").strip()


def _ler_versao(pasta: Path) -> str:
    try:
        return (pasta / "VERSAO.txt").read_text(encoding="utf-8").splitlines()[0].strip()
    except (OSError, IndexError):
        return ""


def _versao(pasta: Path) -> str:
    return _ler_versao(pasta) or "a versão nova"


# só lê o arquivo público da versão (o mesmo que qualquer pessoa vê no GitHub); o pedido não leva nada do PC
PUBLICADA = "https://raw.githubusercontent.com/Suaviiiii/PANDORA-Studio/main/VERSAO.txt"
CONFERE_A_CADA_S, TENTA_DE_NOVO_S = 30 * 60, 5 * 60
_CONFERIDA: dict = {}
# a versão que este programa carregou ao abrir: a pasta pode mudar por baixo (Buscar atualização, ATUALIZAR_PANDORA.bat)
_PARTIDA: dict = {str(PROGRAMA): _ler_versao(PROGRAMA)}
_TRAVA_VERSAO = threading.Lock()


def numero_da_versao(texto: str) -> tuple[int, int, int] | None:
    """A versão que a montagem carimba no VERSAO.txt ("PANDORA Gratuito 2026-12-11 · versão 1.0.0"): conserto sobe o
    último número, função nova o do meio, mudança grande o primeiro."""
    m = re.search(r"\bversão (\d+)\.(\d+)\.(\d+)\b", texto or "")
    return tuple(int(x) for x in m.groups()) if m else None


def _numero(texto: str) -> str:
    return ".".join(map(str, numero_da_versao(texto) or ()))


def _aberta_e_na_pasta(pasta: Path) -> tuple[str, str, bool]:
    """O número do programa que está aberto, o do que está na pasta e se falta reabrir (a pasta mudou depois de abrir)."""
    local = _ler_versao(pasta)
    partida = _PARTIDA.setdefault(str(pasta), local)
    return _numero(partida), _numero(local), partida != local


def _sem_mudancas(pasta: Path) -> dict:
    """A resposta do clique leva o número: é ele que a pessoa confere e manda para quem ajuda."""
    aberta, na_pasta, reabrir = _aberta_e_na_pasta(pasta)
    if reabrir:
        return {"mudou": False, "em_dia": False, "msg": f"Não há mudanças para baixar: a versão {na_pasta or 'nova'} já está na pasta, "
                f"mas a que está aberta ainda é a {aberta or 'antiga'}. Feche o PANDORA e abra de novo para usar a nova."}
    return {"mudou": False, "em_dia": True,
            "msg": "Não há mudanças: você já está na versão mais nova" + (f" ({na_pasta})." if na_pasta else ".")}


def _curta(r: dict, aberta: str, na_pasta: str) -> str:
    """A linha embaixo do botão Buscar atualização. O número da versão aberta aparece em todas."""
    if r["estado"] == "nova":
        return f"Versão nova disponível: {_numero(r['publicada'])}" + (f" (a sua é a {aberta})" if aberta else "")
    if r["reabrir"]:
        return f"Versão {aberta or 'antiga'} aberta. Feche o PANDORA e abra de novo para usar a {na_pasta or 'nova'}."
    if r["estado"] == "atualizado":
        return f"Versão {aberta} · ✓ Atualizado"
    return f"Versão {aberta} · não consegui conferir se há uma nova" if aberta else "Não consegui conferir a versão"


def _ler_publicada() -> str:
    ped = urllib.request.Request(PUBLICADA, headers={"User-Agent": "PANDORA"})
    with urllib.request.urlopen(ped, timeout=10) as r:
        return r.read(400).decode("utf-8", "replace").splitlines()[0].strip()


def conferir_versao(agora: bool = False, pasta: Path = PROGRAMA) -> dict:
    """Esta pasta é a versão mais nova publicada? A resposta fica guardada: 30 min quando conferiu, 5 quando não deu. Se a
    pasta mudou por fora (ATUALIZAR_PANDORA.bat com o programa aberto), confere de novo na hora."""
    with _TRAVA_VERSAO:
        local = _ler_versao(pasta)
        r = _CONFERIDA.get("r")
        if r and not agora and _CONFERIDA["da_pasta"] == local:
            prazo = TENTA_DE_NOVO_S if r["estado"] == "sem_conferir" else CONFERE_A_CADA_S
            if time.time() - _CONFERIDA["quando"] < prazo:
                return r
        aberta, na_pasta, reabrir = _aberta_e_na_pasta(pasta)
        r = {"local": local or "sem número", "publicada": None, "reabrir": reabrir}
        try:
            r["publicada"] = pub = _ler_publicada()
        except (OSError, ValueError, IndexError, http.client.HTTPException):  # sem internet, GitHub fora ou mais de 10 s
            r.update(estado="sem_conferir", msg="Não consegui conferir se há versão nova (sem internet ou o GitHub não "
                                                 "respondeu). Confiro de novo daqui a alguns minutos.")
        else:
            n_pub, n_local = numero_da_versao(pub), numero_da_versao(local)
            if n_pub is None:
                r.update(estado="sem_conferir", msg="A versão publicada ainda não tem número: não dá para comparar.")
            elif n_local is None or n_pub > n_local:
                r.update(estado="nova", msg=f"Versão nova disponível: {pub}. " + (f"A sua é a {aberta}. " if aberta else "")
                         + "Clique em Buscar atualização.")
            else:
                r.update(estado="atualizado", msg=f"Atualizado: esta é a versão mais nova publicada ({pub}).")
                if reabrir:  # a pasta já é a nova, o programa aberto ainda é o antigo
                    r["msg"] += " Feche o PANDORA e abra de novo para usar a versão nova."
        r["curta"] = _curta(r, aberta, na_pasta)
        _CONFERIDA.update(quando=time.time(), r=r, da_pasta=local)
        return r


VISTAS = RAIZ / "cache" / "novidades_vistas.txt"  # a última versão cujas notas a janela O que mudou já mostrou


def _ja_usou() -> bool:
    from .execucao import PASTA_PROJETOS
    try:
        return any(p.is_dir() for p in PASTA_PROJETOS.iterdir())
    except OSError:
        return False


def marcar_vistas(versao: str | None, vistas: Path = VISTAS) -> dict:
    if not versao:
        return {"ok": False}
    try:
        vistas.parent.mkdir(parents=True, exist_ok=True)
        vistas.write_text(versao, encoding="utf-8")
    except OSError:  # disco cheio ou pasta sem permissão: a janela abre de novo, mas a rota não cai
        return {"ok": False}
    return {"ok": True}


def novidades(pasta: Path = PROGRAMA, vistas: Path = VISTAS) -> dict:
    """As notas do NOVIDADES.md, a mais nova primeiro, e se a janela O que mudou abre sozinha: só na primeira vez
    depois de atualizar. Instalação nova (nenhum projeto ainda) não tem o que comparar: só marca a versão como vista."""
    try:
        texto = (pasta / "NOVIDADES.md").read_text(encoding="utf-8")
    except OSError:
        texto = ""
    notas = [{"versao": v, "itens": [" ".join(i.split()) for i in re.split(r"^- ", corpo, flags=re.M)[1:]]}
             for v, corpo in re.findall(r"^##[ \t]*(\d+\.\d+\.\d+)[ \t]*$(.*?)(?=^## |\Z)", texto, re.M | re.S)]
    atual = _numero(_ler_versao(pasta)) or None
    try:
        vista = vistas.read_text(encoding="utf-8").strip()
    except OSError:
        vista = ""
    abrir = bool(notas and atual and vista != atual)
    if abrir and not vista and not _ja_usou():
        abrir = not marcar_vistas(atual, vistas)["ok"]  # sem conseguir marcar, mostra as notas em vez de calar
    return {"atual": atual, "notas": notas, "abrir": abrir}


def _baixar_zip(destino: Path) -> None:
    ped = urllib.request.Request(ZIP_URL, headers={"User-Agent": "PANDORA"})
    with urllib.request.urlopen(ped, timeout=180) as r, destino.open("wb") as f:
        while bloco := r.read(65536):
            f.write(bloco)


def _itens_zip(zf: zipfile.ZipFile, pasta: Path) -> list[tuple[zipfile.ZipInfo, str, Path]]:
    base = pasta.resolve()
    itens, tem_versao = [], False
    for info in zf.infolist():
        if (info.external_attr >> 16) & 0o170000 == 0o120000:
            raise ValueError("link simbólico no ZIP")
        partes = [p for p in info.filename.replace("\\", "/").split("/") if p and p != "."]
        if len(partes) <= 1:
            continue
        rel_p = partes[1:]
        if any(p == ".." or ":" in p for p in rel_p):
            raise ValueError("caminho inválido no ZIP")
        if rel_p[0] in _PRESERVAR_ZIP or info.is_dir():
            continue
        alvo = (base / Path(*rel_p)).resolve()
        if not alvo.is_relative_to(base):
            raise ValueError("caminho fora da pasta")
        rel = "/".join(rel_p)
        if rel == "VERSAO.txt":
            tem_versao = True
        itens.append((info, rel, alvo))
    if not tem_versao:
        raise ValueError("ZIP sem VERSAO.txt")
    return itens


def _msg_atualizado(pasta: Path, pede) -> str:
    msg = f"Atualizado para {_versao(pasta)}. Feche o PANDORA e abra de novo para usar a versão nova."
    if pede:
        msg += " Antes de abrir, rode INSTALAR_PANDORA.bat: a versão nova pede programas novos, e ele só baixa o que faltar."
    return msg


def _soltar(alvo: Path) -> None:
    """Arquivo do programa marcado como só leitura travava a troca e o desfazer: tira a marca antes de gravar por cima."""
    if alvo.is_file():
        os.chmod(alvo, alvo.stat().st_mode | stat.S_IWRITE)


def _trocar_zip(pasta: Path, novo: Path, itens: list, pede: bool) -> dict:
    """Troca com cópia de segurança e desfaz tudo se falhar (o desfazer só usa copy2 e unlink, nunca o caminho da troca).
    cache/arquivos_zip.txt lista o que a atualização anterior pôs: o que sumiu da versão nova é retirado; sem a lista
    (primeira atualização por ZIP) nada é retirado. Dados da pessoa (_PRESERVAR_ZIP) nunca são trocados nem apagados."""
    base, cache = pasta.resolve(), pasta / "cache"
    lista, guarda, marca = cache / "arquivos_zip.txt", cache / "versao_anterior_zip", cache / "troca_zip_em_andamento"
    alvos = {rel: alvo for _, rel, alvo in itens}
    try:
        antigos = set(lista.read_text(encoding="utf-8").splitlines())
    except OSError:
        antigos = set()
    saiu = []
    for rel in sorted(antigos - alvos.keys()):
        alvo = (base / rel).resolve()
        partes = alvo.relative_to(base).parts if alvo.is_relative_to(base) else ()
        if partes and partes[0] not in _PRESERVAR_ZIP and alvo.is_file():
            saiu.append(alvo)
    # a marca sobrou e a versão da pasta ainda é a da guarda: a troca anterior morreu no meio (queda de luz) e a guarda tem
    # os originais; apagá-la deixaria só a mistura de velho com novo para desfazer
    morreu = marca.exists() and _ler_versao(guarda) != "" and _ler_versao(guarda) == _ler_versao(pasta)
    if not morreu:
        shutil.rmtree(guarda, ignore_errors=True)
    criados = []
    for alvo in [*alvos.values(), *saiu]:
        copia = guarda / alvo.relative_to(base)
        if not alvo.is_file():
            criados.append(alvo)
        elif not copia.is_file():
            # shortcut: na retomada, arquivo que a troca morta criou entra na guarda como se fosse antigo e fica na pasta se
            # esta troca também falhar (sobra sem uso); guardar a lista dos criados na marca se isso incomodar
            copia.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copyfile(alvo, copia)  # sem os atributos: a guarda nunca fica só leitura
            except OSError:
                copia.unlink(missing_ok=True)  # cópia pela metade não pode passar por original guardado na retomada
                raise
    marca.write_text("", encoding="utf-8")
    try:
        for rel in sorted(alvos, key=lambda r: r == "VERSAO.txt"):  # a versão por último: se parar no meio, o próximo clique tenta de novo
            alvo = alvos[rel]
            alvo.parent.mkdir(parents=True, exist_ok=True)
            provisorio = alvo.with_name(alvo.name + ".novo")
            shutil.copyfile(novo / rel, provisorio)
            _soltar(alvo)
            os.replace(provisorio, alvo)
            if alvo.stat().st_size != (novo / rel).stat().st_size:
                raise OSError(f"{rel} ficou com tamanho diferente do esperado")
        for alvo in saiu:
            _soltar(alvo)
            alvo.unlink(missing_ok=True)
        marca.unlink(missing_ok=True)
        lista.write_text("\n".join(alvos) + "\n", encoding="utf-8")
    except Exception as e:  # noqa: BLE001 - qualquer falha da troca volta atrás
        try:
            for alvo in criados:
                alvo.unlink(missing_ok=True)
            for alvo in alvos.values():
                alvo.with_name(alvo.name + ".novo").unlink(missing_ok=True)
            for f in guarda.rglob("*"):
                if f.is_file():
                    _soltar(base / f.relative_to(guarda))
                    shutil.copy2(f, base / f.relative_to(guarda))
            marca.unlink(missing_ok=True)
        except OSError:
            return {"mudou": False, "msg": "A atualização falhou no meio e não consegui desfazer sozinho. A cópia do que existia está em "
                    "cache\\versao_anterior_zip; mostre esta mensagem à sua IA."}
        motivo = ("Um arquivo estava em uso. Feche o PANDORA (a janela do navegador e esta janela) e clique em Buscar atualização de novo."
                  if isinstance(e, PermissionError) else f"Motivo: {e}.")
        return {"mudou": False, "msg": f"A atualização falhou no meio e foi desfeita: sua pasta voltou ao que era. {motivo}"}
    msg = _msg_atualizado(pasta, pede)
    if saiu:
        msg += f" ({len(saiu)} arquivos antigos retirados.)"
    msg += " A cópia dos arquivos trocados fica em cache\\versao_anterior_zip até a próxima atualização; se você mexeu em arquivo do programa, a sua versão está lá."
    return {"mudou": True, "msg": msg, "reinstalar": bool(pede)}


def _buscar_zip(pasta: Path) -> dict:
    nada = lambda msg: {"mudou": False, "msg": msg}  # noqa: E731
    try:
        pub = _ler_publicada()
    except (OSError, ValueError, IndexError, http.client.HTTPException):
        return nada("Não consegui falar com o GitHub (sem internet ou o GitHub fora do ar). Nada foi mudado.")
    n_pub, n_local = numero_da_versao(pub), numero_da_versao(_ler_versao(pasta))
    if n_pub and n_local and n_pub <= n_local:
        return _sem_mudancas(pasta)
    vivos = rodando()
    if vivos:
        return nada(f"Há uma versão nova, mas há produção rodando ({', '.join(vivos)}). Espere terminar e clique de novo.")
    from .execucao import TRAVA_INICIAR
    try:
        (pasta / "cache").mkdir(parents=True, exist_ok=True)  # a pasta de trabalho fica aqui, não no TEMP do sistema (pode ser o C:)
        with tempfile.TemporaryDirectory(prefix="pandora_att_", dir=pasta / "cache") as tmp:
            tmp = Path(tmp)
            try:
                _baixar_zip(tmp / "pandora.zip")
            except (OSError, ValueError, http.client.HTTPException):
                return nada("Não consegui baixar a atualização do GitHub. Nada foi mudado; tente de novo em alguns minutos.")
            with zipfile.ZipFile(tmp / "pandora.zip") as zf:
                if zf.testzip():
                    raise zipfile.BadZipFile("CRC")
                itens = _itens_zip(zf, pasta)
                with next(zf.open(i) for i, rel, _ in itens if rel == "VERSAO.txt") as f:
                    n_zip = numero_da_versao(f.read(400).decode("utf-8", "replace"))
                if n_pub and (n_zip is None or n_zip < n_pub):  # o endereço do ZIP pode estar atrasado em relação ao do número
                    return nada(f"O arquivo baixado é de uma versão mais velha que a publicada ({pub}). Nada foi mudado; tente de novo daqui a pouco.")
                if n_local and n_zip and n_zip <= n_local:
                    return _sem_mudancas(pasta)
                pede = False
                for info, rel, alvo in itens:
                    dest = tmp / "novo" / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info) as o, dest.open("wb") as f:
                        shutil.copyfileobj(o, f)
                    if dest.stat().st_size != info.file_size:
                        raise OSError(f"{rel} veio incompleto")
                    if not pede and any(rel == p or rel.startswith(p + "/") for p in _PEDE_INSTALADOR):
                        pede = not alvo.is_file() or not filecmp.cmp(alvo, dest, shallow=False)  # antes da troca: depois, alvo já é o novo
            with TRAVA_INICIAR:
                vivos = rodando()
                if vivos:
                    return nada(f"Há uma versão nova, mas há produção rodando ({', '.join(vivos)}). Espere terminar e clique de novo.")
                r = _trocar_zip(pasta, tmp / "novo", itens, pede)
    except (zipfile.BadZipFile, ValueError):
        return nada("O arquivo baixado do GitHub veio incompleto ou inválido. Nada foi mudado; tente de novo.")
    except OSError as e:  # só antes da troca (ela trata os próprios erros): a pasta do programa não foi tocada
        return nada(f"Não consegui preparar a atualização (disco cheio, caminho longo demais ou arquivo em uso): {e}. Nada foi mudado.")
    if r["mudou"]:
        _CONFERIDA.clear()
    return r


def _buscar(pasta: Path) -> dict:
    nada = lambda msg: {"mudou": False, "msg": msg}  # noqa: E731
    if not (pasta / ".git").exists():
        return _buscar_zip(pasta)
    ok, saida = _git(pasta, "fetch", "--quiet")
    if not ok:
        return nada("Não consegui falar com o GitHub (sem internet ou o GitHub fora do ar). Nada foi mudado. "
                    "Mensagem do git: " + " ".join(saida.split())[:400])
    ok, novas = _git(pasta, "rev-list", "--count", "HEAD..@{u}")
    if not ok:
        return nada("Não achei de onde esta pasta veio no GitHub. Nada foi mudado. Mensagem do git: " + " ".join(novas.split())[:400])
    if novas == "0":
        return _sem_mudancas(pasta)
    from .execucao import TRAVA_INICIAR  # a mesma trava de iniciar produção: nenhuma começa no meio da troca do código
    with TRAVA_INICIAR:
        vivos = rodando()
        if vivos:
            return nada(f"Há uma versão nova, mas há produção rodando ({', '.join(vivos)}). Espere terminar e clique de novo.")
        _, de = _git(pasta, "rev-parse", "HEAD")
        ok, saida = _git(pasta, "merge", "--ff-only", "--quiet", "@{u}")  # só local: o fetch acima já baixou tudo
    if not ok:
        return nada("Não atualizei: algum arquivo do programa foi mudado nesta pasta, ou o git recusou. Nada foi apagado. "
                    "Se não entender, mostre esta mensagem à sua IA: " + " ".join(saida.split())[:400])
    # o que o instalar.ps1 lê: mudou, a versão nova pede programa, pacote ou voz que esta pasta ainda não tem
    _, pede = _git(pasta, "diff", "--name-only", de, "HEAD", "--", *_PEDE_INSTALADOR)
    _CONFERIDA.clear()  # a próxima conferência lê de novo a versão desta pasta
    return {"mudou": True, "msg": _msg_atualizado(pasta, pede), "reinstalar": bool(pede)}


def buscar(pasta: Path = PROGRAMA) -> dict:
    if not _TRAVA.acquire(blocking=False):
        return {"mudou": False, "msg": "Já estou buscando a atualização. Espere a resposta."}
    try:
        return _buscar(pasta)
    except OSError as e:
        if isinstance(e, FileNotFoundError) and (pasta / ".git").exists():
            return {"mudou": False, "msg": "Falta o programa git neste PC (site oficial: git-scm.com). Nada foi mudado."}
        return {"mudou": False, "msg": f"Não consegui gravar (disco cheio, caminho longo demais ou arquivo em uso): {e}. Nada foi apagado."}
    except subprocess.TimeoutExpired:
        return {"mudou": False, "msg": "O GitHub demorou demais para responder. Nada foi mudado; tente de novo daqui a pouco."}
    finally:
        _TRAVA.release()
