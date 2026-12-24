# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""PANDORA: título/ideia/roteiro → vídeo faceless pronto."""
import sys

__version__ = "0.1.0"

if sys.platform == "win32":  # beta F02: programa quebrado vira erro calado (os filhos herdam), nunca aviso do Windows na tela
    import ctypes
    ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002 | 0x8000)  # FAILCRITICALERRORS | NOGPFAULTERRORBOX | NOOPENFILEERRORBOX
    import os
    # o Python 3.12 pergunta ao Windows (WMI) o nome e a versão do PC numa linha nativa e só espera 0,1 s: com o PC ocupado
    # ele desiste, a linha continua escrevendo na memória de quem perguntou e o PANDORA fecha calado (0xC0000005) ao abrir
    # (22/12). Sem a pergunta, o módulo platform dá a mesma resposta por outro caminho; o dele abre um cmd escondido a cada
    # programa só para ler a versão, e o próprio Python já sabe (23/12: 70 ms viram 11, com a mesma resposta).
    import platform

    def _sem_wmi(*_):
        raise OSError("consulta ao WMI desligada: derruba o Python 3.12")

    def _versao_sem_cmd(system="", release="", version="", *_):
        return system or "Windows", release, "%d.%d.%d" % sys.getwindowsversion()[:3]

    platform._wmi_query, platform._syscmd_ver = _sem_wmi, _versao_sem_cmd
    # quem já tem Python no Windows guarda bibliotecas em %APPDATA%\Python, e elas entravam nos ambientes da placa e da voz na
    # frente das do PANDORA: a instalação parava pedindo peça de programa que não é daqui, e a versão errada de uma
    # biblioteca podia derrubar um trabalhador da placa no meio do vídeo (relato de 23/12). Os filhos herdam.
    os.environ["PYTHONNOUSERSITE"] = "1"
    for _de_fora in ("PYTHONPATH", "PYTHONHOME"):
        os.environ.pop(_de_fora, None)
    # o compilador da AMD dentro do PyTorch (comgr) mede o disco da pasta de cache dele com a função antiga do Windows, que
    # estraga o acento: com o usuário do Windows acentuado ("João") a placa caía em "LLVM ERROR: Can't get available size"
    # (17/12). Sem o cache ele compila de novo quando precisa; nome sem acento não muda nada. Os filhos herdam.
    if not os.environ.get("LOCALAPPDATA", "").isascii():
        os.environ.setdefault("AMD_COMGR_CACHE", "0")
