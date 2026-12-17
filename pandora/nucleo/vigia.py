# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Processos com vigia (auditoria 11/12): o FFmpeg com prazo e sinal de vida pelo -progress, o FFmpeg curto com prazo
e a saída da IA de linha de comando lida linha a linha (calada além do limite = encerrada). Os nomes continuam valendo
em util (util.run_ffmpeg, util.ffmpeg_curto...); os de util entram na hora da chamada, sem import circular."""
from __future__ import annotations

import os
import re
import subprocess
import threading
import time
from pathlib import Path

FFMPEG_SILENCIO_S = 300  # FFmpeg que não conta progresso por 5 min está pendurado (driver da placa, arquivo estragado)
_PROGRESSO = re.compile(r"^[a-z_0-9]+=\S*$")  # as linhas do -progress (frame=, out_time=...): fora da mensagem de erro
AVISO_ESPERA_S = 300  # espera longa escreve uma linha no registro a cada 5 min: quem olha vê que não travou


def _hardware() -> tuple[set[str], set[str]]:
    """(codificadores, opções) que só o chip de vídeo entende: saem das tabelas que montam os argumentos (util.PLACAS,
    pc_fraco.GRAVADORES e o perfil medido da placa), para a troca para o processador não deixar sobrar nenhuma."""
    from .config import cfg
    from .pc_fraco import GRAVADORES
    from .util import PLACAS
    fontes = [*PLACAS.values(), *GRAVADORES]
    listas = [*(g.get("args", []) + g.get("perfil", []) for g in fontes), (cfg().get("perfil_gpu") or {}).get("args") or []]
    return {g[c] for g in fontes for c in ("h264", "hevc")}, {str(a) for lista in listas for a in lista if str(a).startswith("-")}


DECODIFICACAO = ("-hwaccel", "-hwaccel_output_format", "-extra_hw_frames", "-hwaccel_device")  # opções que leem o vídeo pela placa


def leitura_pela_placa(formato: bool = False) -> list[str]:
    """Opções do FFmpeg para ler o vídeo pela placa: d3d11va no Windows; fora dele, nada ainda (o VAAPI do Linux só
    entra depois de validado; sem acelerar, o FFmpeg lê no processador). `formato` deixa os quadros presos à placa,
    menos no modo PC fraco: sem o formato preso, o FFmpeg decodifica sem a placa se ela faltar."""
    if os.name != "nt":
        return []
    from .pc_fraco import ligado
    return ["-hwaccel", "d3d11va", *(["-hwaccel_output_format", "d3d11"] if formato and not ligado() else [])]


def sem_decodificacao_da_placa(args: list) -> list:
    """A mesma lista sem as opções de decodificação pela placa (cada opção leva o valor seguinte junto)."""
    out, i = [], 0
    while i < len(args):
        pula = str(args[i]) in DECODIFICACAO and i + 1 < len(args)
        out += [] if pula else [args[i]]
        i += 2 if pula else 1
    return out


def _trocar_para_cpu(args: list[str], threads: int) -> tuple[str, list[str]] | None:
    """Troca o codificador do chip de vídeo que falhou pelo do processador (-preset veryfast) e tira as opções dele,
    inclusive a decodificação pela placa (com o formato de saída preso à placa o processador não lê os quadros)."""
    cods, opcoes = _hardware()
    hw = next((str(a) for a in args if str(a) in cods), None)
    if not hw:
        return None
    from .pc_fraco import PROCESSADOR
    cpu = PROCESSADOR["hevc" if hw.startswith("hevc_") else "h264"]
    args = sem_decodificacao_da_placa(args)
    out, i = [], 0
    while i < len(args):
        s = str(args[i])
        if s == hw:
            out += [cpu, "-preset", "veryfast", "-threads", str(threads)]
            i += 1
        elif s in opcoes and i + 1 < len(args):
            i += 2
        else:
            out.append(args[i])
            i += 1
    return hw, out


def run_ffmpeg(args: list[str], *, entrada: bytes | None = None, prazo: float = 4 * 3600) -> None:
    """FFmpeg com vigia (auditoria 11/12): o -progress conta o andamento a cada meio segundo; calado por 5 min ou passou
    do `prazo`, a árvore é encerrada e sai um erro claro (antes a produção ficava parada sem fim e sem aviso).
    Falhou: tenta 1 vez sem a decodificação pela placa (se a lista a usa) e depois, se o codificador do chip de vídeo
    for a causa (driver, limite de sessões NVENC), 1 vez no processador: até duas repetições, sempre com linha no registro."""
    from .util import CODIFICADORES_CPU, ErroGPU, ffmpeg_exe, log, rodar_com_prazo
    from .pc_fraco import PROCESSADOR, ligado, limites
    if os.name != "nt":  # shortcut: fora do Windows tira toda leitura pela placa (não há d3d11va); rever quando o VAAPI ler
        args = sem_decodificacao_da_placa(args)
    proibidos = [a for a in args if str(a) in CODIFICADORES_CPU]
    # regra do estúdio: vídeo só no codificador da placa (AMF ou NVENC); processador só com permissão da pessoa. A exceção é
    # o modo PC fraco sem chip de vídeo: o gravador do processador, limitado (o último da escada, 11/12). No Linux, a segunda
    # exceção é a gravada pelo instalador ("codificador_linux": "cpu" = a placa não tem caminho de hardware nesta versão).
    from .config import cfg
    permitido_cpu = os.name != "nt" and cfg().get("codificador_linux") == "cpu"

    if proibidos and not permitido_cpu and not (ligado() and all(a in (PROCESSADOR["h264"], PROCESSADOR["hevc"]) for a in proibidos)):
        raise ErroGPU(f"codificador de processador {proibidos} bloqueado: use o da placa (util.codificador) ou peça permissão ao dono")

    def _exec(lista):
        cmd = [ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:2", "-y", *lista]
        try:
            return rodar_com_prazo(cmd, input=entrada, timeout=prazo, silencio=FFMPEG_SILENCIO_S, rotulo="FFmpeg", sinal=andou_ffmpeg())
        except subprocess.TimeoutExpired as e:
            porque = f"parou de andar ({e.timeout / 60:.0f} min sem progresso)" if e.timeout < prazo else f"passou do prazo de {prazo / 3600:g} h"
            raise RuntimeError(f"FFmpeg {porque} e foi encerrado: tente de novo; se repetir, reinicie o PC (o driver da placa "
                               "de vídeo pode ter travado)") from None

    def _erro(proc):
        return "\n".join(x for x in proc.stderr.decode("utf-8", "replace").splitlines() if not _PROGRESSO.match(x.strip()))

    p = _exec(args)
    if p.returncode != 0:
        erro = _erro(p)
        if "No such file" not in erro and (sem := sem_decodificacao_da_placa(args)) != args:
            # a causa não é sabida (pode nem ser a leitura): o aviso diz só o que é feito
            log(f"  AVISO: o FFmpeg falhou ({erro[-120:].strip()}); repetindo uma vez sem a decodificação da placa (a leitura do vídeo passa para o processador; o gravador continua o mesmo)")
            p = _exec(sem)
            if p.returncode == 0:
                return
            erro = _erro(p)
        # falhou no codificador do chip de vídeo (e não por arquivo ausente): tenta 1 vez no processador para não perder o vídeo
        if "No such file" not in erro and (troca := _trocar_para_cpu(args, limites()[1])):
            hw, args_cpu = troca
            log(f"  AVISO: o codificador do chip de vídeo ({hw}) falhou ({erro[-120:].strip()}); gravando este trecho no processador, mais devagar, sem a decodificação da placa, para não perder o vídeo")
            p2 = _exec(args_cpu)
            if p2.returncode == 0:
                return
            raise RuntimeError(f"FFmpeg falhou ({p2.returncode}, reserva no processador após {hw}): {_erro(p2)[-1500:]}")
        raise RuntimeError(f"FFmpeg falhou ({p.returncode}): {erro[-1500:]}")


def andou_ffmpeg():
    """Sinal de vida do FFmpeg: o quadro, o tempo ou o tamanho da saída mudou. O FFmpeg 7 escreve o -progress a cada meio
    segundo mesmo parado (codificador pendurado): a linha repetida não conta (revisão da auditoria 11/12)."""
    visto = {}

    def andou(linha) -> bool:
        k, _, v = (linha.decode("utf-8", "replace") if isinstance(linha, bytes) else str(linha)).strip().partition("=")
        if not _PROGRESSO.match(f"{k}={v}"):  # linha de erro ou aviso: o FFmpeg está fazendo algo
            return True
        if k not in ("frame", "out_time_us", "total_size"):
            return False
        mudou, visto[k] = visto.get(k) != v, v
        return mudou
    return andou


def ffmpeg_curto(cmd: list, prazo: float = 120, check: bool = False) -> subprocess.CompletedProcess:
    """FFmpeg de um quadro ou de uma conferência (`cmd` completo, com o executável), com prazo: decodificador da placa
    pendurado ou arquivo estragado não prende a produção (auditoria 11/12). Estourou: encerrado, com uma linha no
    registro, e volta código -1 (ou o erro, com check). Falha com a decodificação da placa: repete uma vez sem ela, com
    linha no registro (prazo estourado não repete: dobraria a espera)."""
    from .util import log
    if os.name != "nt":  # o mesmo do run_ffmpeg: sem isto cada comando gastava uma tentativa que falha
        cmd = sem_decodificacao_da_placa(cmd)

    def rodar(lista):
        try:
            return subprocess.run(lista, capture_output=True, timeout=prazo)
        except subprocess.TimeoutExpired:
            log(f"  FFmpeg não respondeu em {prazo:.0f} s ({Path(str(cmd[-1])).name}); encerrado")
            return subprocess.CompletedProcess(lista, -1, b"", f"FFmpeg não respondeu em {prazo:.0f} s".encode())
    p = rodar(cmd)
    if p.returncode > 0 and (sem := sem_decodificacao_da_placa(cmd)) != cmd:  # -1 é o prazo estourado
        log(f"  AVISO: o FFmpeg falhou ({Path(str(cmd[-1])).name}); repetindo uma vez sem a decodificação da placa (a leitura do vídeo passa para o processador)")
        p = rodar(sem)
    if check and p.returncode != 0:
        raise subprocess.CalledProcessError(p.returncode, cmd, p.stdout, p.stderr)
    return p


def prazo_video(caminho: Path, vezes: float = 2.0, minimo: float = 120.0) -> float:
    """Prazo para o FFmpeg ler ou decodificar um vídeo inteiro: proporcional à duração (desconhecida: 30 min)."""
    from .util import duracao_midia
    d = duracao_midia(caminho)
    return max(minimo, vezes * d) if d else 1800.0


def vigiar_saida(p: subprocess.Popen, args, entrada, timeout, silencio: float, rotulo: str, sinal=None) -> subprocess.CompletedProcess:
    """O communicate() do rodar_com_prazo com vigia: cada linha (saída ou erro) é sinal de vida, ou só as que `sinal` aceita."""
    from .util import matar_arvore, log
    partes, ultimo = {"out": [], "err": []}, [time.monotonic()]

    def ler(fluxo, qual):
        for linha in fluxo:
            partes[qual].append(linha)
            if sinal is None or sinal(linha):
                ultimo[0] = time.monotonic()

    def escrever():
        try:
            if entrada is not None:
                p.stdin.write(entrada)
            p.stdin.close()
        except (OSError, ValueError):
            pass  # o processo já saiu: o código de saída conta a história
    fios = [threading.Thread(target=ler, args=(p.stdout, "out"), daemon=True),
            threading.Thread(target=ler, args=(p.stderr, "err"), daemon=True)]
    fios += [threading.Thread(target=escrever, daemon=True)] if p.stdin else []
    for f in fios:
        f.start()
    inicio = avisado = time.monotonic()
    try:
        while True:
            try:
                p.wait(timeout=2)
                break
            except subprocess.TimeoutExpired:
                agora = time.monotonic()
                if agora - ultimo[0] > silencio:
                    log(f"  {rotulo}: {silencio / 60:.0f} min sem dar sinal; encerrado")
                    raise subprocess.TimeoutExpired(args, silencio)
                if timeout is not None and agora - inicio > timeout:
                    raise subprocess.TimeoutExpired(args, timeout)
                if agora - avisado >= AVISO_ESPERA_S:
                    avisado = agora
                    log(f"  {rotulo}: aguardando a resposta há {(agora - inicio) / 60:.0f} min "
                        f"(último sinal há {(agora - ultimo[0]) / 60:.0f} min)")
    except BaseException:
        matar_arvore(p)
        raise
    finally:
        for f in fios:
            f.join(timeout=10)  # neto com a saída aberta: não espera para sempre
    vazio = "" if getattr(p, "text_mode", False) else b""
    return subprocess.CompletedProcess(args, p.returncode, vazio.join(partes["out"]), vazio.join(partes["err"]))
