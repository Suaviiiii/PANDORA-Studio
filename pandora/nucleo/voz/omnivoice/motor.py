# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Motor OmniVoice do PANDORA: liga o serviço sozinho (porta 17495), carrega e libera a placa.

Se o serviço já estiver no ar (o do PANDORA ou o original do VozLab), usa esse mesmo: é o mesmo motor e a placa só
aguenta um. A fila única, o cancelamento e o descarregamento após 10 min parado são do próprio serviço.
"""
from __future__ import annotations

import os
import socket
import subprocess
import threading
import time
from pathlib import Path

import requests

from ...config import cfg
from ...util import MODELOS_HUB, PROGRAMA, RAIZ, RUNTIME, TRAVA_GPU, exigir_placa, hsa_override, log, placa

URL = "http://127.0.0.1:17495"
MOTOR_DIR = PROGRAMA / "omnivoice_motor"
PYTHON_PADRAO = RUNTIME / "venv_omnivoice" / "Scripts" / "python.exe"  # Python 3.12 + torch ROCm já testado na RX 7600


def python_motor() -> Path:
    return Path(cfg().get("omnivoice_python") or PYTHON_PADRAO)


def instalado() -> bool:
    return (MOTOR_DIR / "omnivoice_service.py").exists() and python_motor().exists()


def _porta_aberta() -> bool:
    # no Windows, conectar numa porta fechada pelo HTTP leva ~2 s; o socket responde na hora
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", 17495)) == 0


def saude() -> dict | None:
    if not _porta_aberta():
        return None
    try:
        r = requests.get(f"{URL}/health", timeout=3)
        return r.json() if r.ok else None
    except requests.RequestException:
        return None


def status() -> dict:
    """Mesmo formato do /omnivoice/status do VozLab (a tela e a produção já entendem)."""
    d = saude()
    if d:
        return {"status": "online", "message": "Motor OmniVoice do PANDORA operacional.", "device": d.get("device"),
                "gpu_available": d.get("gpu_available", False), "vram_used_mb": d.get("vram_used_mb", 0.0),
                "model_loaded": d.get("model_loaded", False), "version": d.get("version"), "service_url": URL}
    return {"status": "offline", "service_url": URL, "launcher_available": instalado(),
            "message": "Motor OmniVoice desligado: ele liga sozinho ao gerar, ou clique em Ligar." if instalado()
            else f"Motor OmniVoice não encontrado: falta {python_motor()} (Python com ROCm do OmniVoice)."}


TRAVA_LIGAR = TRAVA_GPU.parent / "omnivoice_ligar"  # uma pasta para todos os PANDORA (worktrees): um ligar() por vez


def copias() -> list:
    """Processos do serviço do PANDORA (qualquer pasta do PANDORA, também worktree velho). Reconhece pela pasta
    'omnivoice_motor' do script: o serviço do VozLab mora em outra pasta e nunca entra aqui."""
    import psutil
    out = []
    for pr in psutil.process_iter(["cmdline"]):
        cmd = pr.info.get("cmdline") or []
        if any(Path(a).name == "omnivoice_service.py" and Path(a).parent.name == "omnivoice_motor" for a in cmd):
            out.append(pr)
    return out


def _encerrar_copias() -> int:
    """Cópias do serviço do PANDORA travadas (sem responder ou sem carregar): encerra cada uma com a árvore dela."""
    import psutil
    n = 0
    for pr in copias():
        try:
            for f in pr.children(recursive=True) + [pr]:
                f.kill()
            n += 1
        except psutil.Error:
            pass
    return n


def ligar(espera_s: float = 90) -> dict:
    if saude():
        return {"status": "already_running", "message": "O motor OmniVoice já está ligado."}
    exigir_placa()  # placa fora do mínimo: o motor de voz nem sobe
    if not instalado():
        raise RuntimeError(status()["message"])
    TRAVA_LIGAR.parent.mkdir(parents=True, exist_ok=True)
    fim = time.time() + espera_s
    while True:  # dois ligar() ao mesmo tempo abriam duas cópias (11/11: eram 6); a pasta é criada por um só
        try:
            TRAVA_LIGAR.mkdir()
            break
        except FileExistsError:
            try:
                if time.time() - TRAVA_LIGAR.stat().st_mtime > 600:  # quem ligava morreu sem soltar
                    os.rmdir(TRAVA_LIGAR)
                    continue
            except FileNotFoundError:  # o outro pedido soltou a trava neste instante: tenta pegar de novo
                continue
            if time.time() > fim:
                return {"status": "starting", "message": "Outro pedido está ligando o motor."}
            time.sleep(1)
            if saude():
                return {"status": "started", "message": "Motor OmniVoice ligado."}
    try:
        if saude():
            return {"status": "started", "message": "Motor OmniVoice ligado."}
        if copias():  # já tem uma subindo (ou presa na porta): espera ela em vez de abrir outra
            log("  o motor OmniVoice já está subindo; esperando")
            if _esperar_saude(fim):
                return {"status": "started", "message": "Motor OmniVoice ligado."}
            log(f"  o motor OmniVoice não respondeu em {espera_s:.0f} s; encerrando {_encerrar_copias()} cópia(s) travada(s)")
            time.sleep(2)
            fim = time.time() + espera_s
        _abrir_servico()
        if _esperar_saude(fim):
            return {"status": "started", "message": "Motor OmniVoice ligado."}
        return {"status": "starting", "message": "O motor está ligando em segundo plano."}
    finally:
        try:
            os.rmdir(TRAVA_LIGAR)
        except OSError:
            pass


def _esperar_saude(fim: float) -> bool:
    while time.time() < fim:
        time.sleep(0.5)
        if saude():
            return True
    return False


def _abrir_servico() -> None:
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV")}
    if "HSA_OVERRIDE_GFX_VERSION" not in env and hsa_override():  # só na AMD, valor pelo modelo (util.hsa_override)
        env["HSA_OVERRIDE_GFX_VERSION"] = hsa_override()
    env.setdefault("HIP_VISIBLE_DEVICES" if placa() == "amd" else "CUDA_VISIBLE_DEVICES", "0")  # quem já escolheu a placa (PC com duas) manda
    env.update(PYTHONIOENCODING="utf-8",
               HF_HOME=str(MODELOS_HUB.parent), HF_HUB_CACHE=str(MODELOS_HUB))  # modelos dentro do PANDORA
    env["HF_HUB_OFFLINE"] = "1"  # o motor pede o modelo pelo nome: sem isso ele baixa 3 GB de novo se o site tiver versão mais nova
    registro = RAIZ / "cache" / "logs" / "omnivoice_motor.log"
    registro.parent.mkdir(parents=True, exist_ok=True)
    with open(registro, "ab") as saida:  # sem console: a saída vai para o registro (sem isso o serviço trava ao subir)
        # caminho verdadeiro do Python (sem passar por atalho de pasta): o motor fica ligado por horas e serve todas as
        # cópias do PANDORA; aberto por um atalho que depois some, ele não abria mais o trabalhador da placa (11/11)
        subprocess.Popen([str(python_motor().resolve()), str(MOTOR_DIR / "omnivoice_service.py")], cwd=str(MOTOR_DIR), env=env,
                         stdin=subprocess.DEVNULL, stdout=saida, stderr=subprocess.STDOUT, close_fds=True,
                         creationflags=0x08000000 if os.name == "nt" else 0)  # sem janela (sozinha: ver PANDORA.pyw)
    log("  ligando o motor OmniVoice do PANDORA")


def garantir_ligado() -> None:
    if saude():
        return
    if ligar(120)["status"] != "started":
        raise RuntimeError("o motor OmniVoice não ligou em 2 minutos (veja cache/logs/omnivoice_motor.log)")


def _aquecer() -> None:
    """Frase curtíssima no modo automático logo depois de carregar: a 1ª geração real fica ~4 s mais rápida
    (medido no VozLab). Roda em segundo plano, pela fila do serviço; se falhar, nada muda."""
    try:
        requests.post(f"{URL}/v2/gerar_bloco", timeout=120,
                      json={"mode": "auto", "text": "Olá.", "language": "pt", "num_step": 16, "seed": 42})
    except requests.RequestException:
        pass


def controle(acao: str) -> dict:
    acao = (acao or "").lower()
    if acao == "start":
        return ligar(8)  # a tela não fica presa: o estado é conferido de novo a cada 5 s
    if acao not in ("load", "unload"):
        raise ValueError("Ação desconhecida: use load, unload ou start.")
    if not saude():
        if acao == "unload":
            return {"status": "offline", "message": "O motor já está desligado."}
        garantir_ligado()
    try:
        r = requests.post(f"{URL}/{acao}", timeout=900 if acao == "load" else 30)  # carregar: ~25 s; 1ª vez pode baixar o modelo
    except requests.Timeout:
        if acao != "load":
            raise
        # o motor respondia mas não carregava em 15 min (11/11: cópia velha presa na porta): reinicia uma vez e tenta de novo
        log(f"  o motor OmniVoice não carregou o modelo; encerrando {_encerrar_copias()} cópia(s) e ligando de novo")
        time.sleep(2)
        garantir_ligado()
        r = requests.post(f"{URL}/load", timeout=900)
    try:
        corpo = r.json()
    except ValueError:  # resposta que não é JSON (erro em texto puro, ou outro programa na porta) é falha, com o motivo
        return {"detail": r.text[:300], "ok": False}
    if not r.ok:  # o motor responde 500 {"detail": ...} quando não carrega: sem "ok" a narração seguia e falhava bloco a bloco
        return {**(corpo if isinstance(corpo, dict) else {"detail": corpo}), "ok": False}
    if acao == "load":
        threading.Thread(target=_aquecer, daemon=True).start()
    return corpo


def gpu_estado() -> dict:
    servico = None
    if _porta_aberta():
        try:
            r = requests.get(f"{URL}/gpu/estado", timeout=3)
            servico = r.json() if r.ok else None
        except requests.RequestException:
            servico = None
    return {"vozlab_gerando": False, "vozlab": None, "omnivoice": servico}
