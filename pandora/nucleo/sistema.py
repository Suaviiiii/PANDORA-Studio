# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""O que muda com o sistema operacional, num ponto só.

O PANDORA nasceu no Windows (PowerShell, registro, msvcrt). Este módulo guarda as respostas
de fora dele (Linux, no porte) para o que o resto do código pergunta: nomes das placas de
vídeo, memória livre da placa, abrir pasta no gerenciador, arquivo de fonte, a trava entre
processos e o gravador de vídeo. As funções com _linux no nome só rodam fora do Windows; as
outras sabem os dois lados (padrão `if os.name == "nt"`). O util.py repassa os nomes daqui.

"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path


def placas_linux() -> tuple[str, ...]:
    """Nomes das placas de vídeo que o Linux enxerga: do lspci (pciutils); sem ele, do driver
    vinculado à placa em /sys (o driver já diz a marca: amdgpu, nvidia...). Nunca levanta."""
    if os.name == "nt":
        return ()
    try:
        p = subprocess.run(["lspci"], capture_output=True, text=True, timeout=10)
        nomes = [l.split(":", 2)[-1].strip() for l in p.stdout.splitlines()
                 if " VGA compatible" in l or " 3D controller" in l or " Display controller" in l]
        return tuple(n for n in nomes if n)
    except (OSError, subprocess.TimeoutExpired):
        pass
    try:
        achados = set()
        for u in Path("/sys/class/drm").glob("card*/device/uevent"):
            try:
                texto = u.read_text()
            except OSError:
                continue
            d = next((l.split("=", 1)[1].strip() for l in texto.splitlines() if l.startswith("DRIVER=")), "")
            if d and d != "simpledrm":  # display sem placa real (mais de um card por placa): fora
                achados.add(d)
        return tuple(sorted(achados))
    except OSError:
        return ()


def vram_livre_linux() -> float | None:
    """VRAM livre da placa inteira (todos os programas), em MB, pelo nvidia-smi (NVIDIA) ou
    rocm-smi (AMD). None sem ferramenta de medição ou com saída que não decifra (o chamador
    espera como se fosse incerto, o mesmo contrato da medição do Windows)."""
    if os.name == "nt":
        return None
    try:
        p = subprocess.run(["nvidia-smi", "--query-gpu=memory.total,memory.used", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=10)
        if p.returncode == 0 and p.stdout.strip():
            total, usado = p.stdout.strip().splitlines()[0].split(",")[:2]
            return float(total) - float(usado)
    except (OSError, subprocess.TimeoutExpired, ValueError):
        pass
    try:  # rocm-smi: CSV com vram.total e vram.used em bytes
        p = subprocess.run(["rocm-smi", "--showmeminfo", "vram", "--csv"], capture_output=True, text=True, timeout=10)
        if p.returncode == 0:
            vals = {}
            for linha in p.stdout.splitlines():
                if "vram" not in linha.lower():
                    continue
                for chave, padrao in (("total", r"vram\.total\D+(\d+)"), ("used", r"vram\.used\D+(\d+)")):
                    if m := re.search(padrao, linha.lower()):
                        vals[chave] = int(m.group(1))
            if "total" in vals and "used" in vals:
                return (vals["total"] - vals["used"]) / 2**20
    except (OSError, subprocess.TimeoutExpired, ValueError):
        pass
    return None


def abrir_pasta_linux(caminho) -> bool:
    """Abre no gerenciador de arquivos pelo xdg-open. False sem nenhum (nada calado de erro)."""
    if os.name == "nt":
        return False
    exe = shutil.which("xdg-open")
    if not exe:
        return False
    subprocess.Popen([exe, str(caminho)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # noqa: S606
    return True


# navegador padrão do sistema (xdg-settings) → os nomes do programa no PATH; só os da família Chromium abrem a janela
_PADRAO_CHROMIUM = {"google-chrome": ("google-chrome-stable", "google-chrome"), "brave-browser": ("brave-browser-stable", "brave-browser", "brave"),
                    "brave_brave": ("brave",), "chromium": ("chromium", "chromium-browser"), "chromium_chromium": ("chromium",),
                    "chromium-browser": ("chromium-browser", "chromium"), "microsoft-edge": ("microsoft-edge-stable", "microsoft-edge")}
_CHROMIUMS = ("brave", "brave-browser-stable", "brave-browser", "chromium-browser", "chromium", "google-chrome-stable",
              "google-chrome", "microsoft-edge")


def navegadores_chromium_linux(do_config: str | None) -> list[str]:
    """Chromiums no Linux, na ordem: o do config.json (nome ou caminho: "janela_navegador" para a janela do PANDORA,
    "navegador_ia" para o ChatGPT/Flow), o navegador padrão do sistema (a escolha que a pessoa já fez) e os outros, com
    os do snap por último (antes, o primeiro do PATH: abria o Brave do snap de quem nem usa o Brave). Só a família
    Chromium: a janela abre em modo aplicativo e a automação do Flow é Chromium."""
    try:
        padrao = subprocess.run(["xdg-settings", "get", "default-web-browser"], capture_output=True, text=True,
                                timeout=5).stdout.strip().removesuffix(".desktop")
    except (OSError, subprocess.SubprocessError):
        padrao = ""
    meu = shutil.which(do_config) if do_config else None  # nome ou caminho: o which só devolve o que existe e roda
    padrao_do_pc = [shutil.which(n) for n in _PADRAO_CHROMIUM.get(padrao, ())]
    outros = sorted((shutil.which(n) for n in _CHROMIUMS), key=lambda c: bool(c) and c.startswith("/snap/"))
    return list(dict.fromkeys(c for c in (meu, *padrao_do_pc, *outros) if c))


def fonte_linux(nomes: list[str]) -> str:
    """Arquivo .ttf/.otf para desenhar texto no Linux: o fontconfig acha a família pedida (ou
    uma equivalente). Nunca devolve caminho de arquivo que não existe: quem desenha (render,
    satelite) passa o caminho direto ao FFmpeg. Sem fonte nenhuma no sistema: "" (vazio)."""
    if os.name == "nt":
        return ""
    for n in nomes:
        try:
            p = subprocess.run(["fc-match", "-f", "%{file}", n], capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            break
        f = p.stdout.strip()
        if p.returncode == 0 and f and Path(f).suffix.lower() in (".ttf", ".otf", ".ttc") and Path(f).is_file():
            return f
    try:  # fc-match ausente ou sem resposta: qualquer fonte que exista serve (o texto continua legível)
        pastas = (Path("/usr/share/fonts"), Path.home() / ".local/share/fonts", Path.home() / ".fonts")
        return next(str(f) for pasta in pastas if pasta.is_dir() for f in sorted(pasta.rglob("*.[to]tf")))
    except StopIteration:
        return ""


# --------------------------------------------- camada de compatibilidade do registro (winreg) ------------------------------------
# O Windows guarda no registro o que o Linux diz por arquivos e comandos do usuário (XDG, /proc). A camada abaixo é o
# ÚNICO lugar que sabe a diferença: cada uso do winreg no código passa por aqui, e cada consulta tem a resposta que o
# sistema da pessoa realmente tem. No Windows, nada muda (o winreg de lá é o mesmo de sempre).


def winreg():
    """O módulo do registro de Windows; None fora dele (o chamador trata como "sem registro")."""
    if os.name != "nt":
        return None
    import winreg
    return winreg


def pasta_downloads() -> Path:
    """A pasta Downloads de verdade (pode ter sido movida): pelo registro no Windows, pelo xdg-user-dirs fora dele."""
    reg = winreg()
    if reg is None:
        return pasta_downloads_linux()
    try:
        with reg.OpenKey(reg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders") as k:
            return Path(reg.QueryValueEx(k, "{374DE290-123F-4565-9164-39C4925E467B}")[0])
    except OSError:
        return Path.home() / "Downloads"


def pasta_downloads_linux() -> Path:
    """A pasta Downloads de verdade no Linux: o que o ambiente do usuário diz (xdg-user-dirs),
    e não a aposta ~/Downloads (a pasta pode ter outro nome, ex. "Transferências")."""
    try:
        p = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True, timeout=5)
        f = p.stdout.strip()
        if p.returncode == 0 and f and Path(f) != Path.home():
            return Path(f)  # sem pasta própria o xdg responde a pasta de casa: vale a aposta ~/Downloads
    except (OSError, subprocess.TimeoutExpired):
        pass
    cfg = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "user-dirs.dirs"
    try:  # XDG_DOWNLOAD_DIR="$HOME/Downloads" (pode ser outro nome ou outro disco)
        for linha in cfg.read_text(encoding="utf-8", errors="replace").splitlines():
            if linha.strip().startswith("XDG_DOWNLOAD_DIR"):
                t = linha.split("=", 1)[-1].strip().strip('"').replace("$HOME", str(Path.home()))
                return Path(t)
    except OSError:
        pass
    return Path.home() / "Downloads"


def nome_do_processador() -> str | None:
    """O nome do processador: pelo registro no Windows, pelo /proc fora dele; None se não der para ler."""
    reg = winreg()
    if reg is not None:
        try:
            with reg.OpenKey(reg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", 0,
                             reg.KEY_READ | reg.KEY_WOW64_64KEY) as k:
                return str(reg.QueryValueEx(k, "ProcessorNameString")[0]).strip() or None
        except OSError:
            return None
    try:
        for linha in Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace").splitlines():
            if linha.lower().startswith("model name") and ":" in linha:
                nome = linha.split(":", 1)[1].strip()
                return nome or None
    except OSError:
        pass
    return None


PLACAS = {  # Windows: o único lugar que sabe a diferença entre AMD e NVIDIA (codificador e nome do PyTorch da placa)
    "amd": {"nome": "AMD (ROCm + AMF)", "h264": "h264_amf", "hevc": "hevc_amf",
            # vbr_peak no modo quality: 229 fps medidos na RX 7600 e respeita a taxa (hqvbr fazia pré-análise lenta)
            "args": ["-quality", "quality", "-rc", "vbr_peak"]},
    "nvidia": {"nome": "NVIDIA (CUDA + NVENC)", "h264": "h264_nvenc", "hevc": "hevc_nvenc",
               # p5 + hq: equilíbrio velocidade/qualidade recomendado pela NVIDIA; vbr respeita -b:v/-maxrate
               "args": ["-preset", "p5", "-tune", "hq", "-rc", "vbr"]},
}


PLACAS_LINUX = {  # o que de verdade grava vídeo no Linux (o instalador testa com 3 quadros e grava no config.json):
    # a AMF do Windows não existe lá (o ffmpeg acha o codificador, mas falta a biblioteca do fabricante); a AMD grava
    # pelo VAAPI da Mesa, que na arquitetura RX 7000/9000 expõe o codificador de AV1 (h264/hevc hardware não aparecem).
    # "h264"/"hevc" apontam para o AV1 da placa: é o que ela tem de hardware; o arquivo continua .mp4 (o player lê).
    # A NVIDIA segue o NVENC, que existe igual no Linux.
    "amd": {"nome": "AMD (ROCm + VAAPI/AV1)", "h264": "av1_vaapi", "hevc": "av1_vaapi",
            "pre": ["-vaapi_device", "/dev/dri/renderD128", "-vf", "format=nv12,hwupload"], "args": []},
    "nvidia": {"nome": "NVIDIA (CUDA + NVENC)", "h264": "h264_nvenc", "hevc": "hevc_nvenc",
               "pre": [], "args": ["-preset", "p5", "-tune", "hq", "-rc", "vbr"]},
}


def placas_de() -> dict:
    """O dicionário da placa DESTE sistema: AMF/NVENC no Windows (PLACAS); VAAPI (AV1)/NVENC no Linux (PLACAS_LINUX)."""
    return PLACAS if os.name == "nt" else PLACAS_LINUX


def codificador_linux(placa: str, codec: str, args_do_perfil, sem_hardware: bool, processador: dict) -> list[str]:
    """Argumentos de gravação do vídeo no Linux. O VAAPI da AMD pede o dispositivo e o upload ANTES do -c:v: a ordem
    muda só aqui. `sem_hardware`: o instalador gravou que esta placa não tem caminho de hardware nesta versão (grava
    pelo processador, com os argumentos de `processador`, que é o pc_fraco.PROCESSADOR)."""
    if sem_hardware:
        return ["-c:v", processador[codec], *processador["args"]]
    pl = PLACAS_LINUX[placa]
    return [*pl["pre"], "-c:v", pl[codec], *(args_do_perfil or pl["args"])]


def trancar(f) -> None:
    """Trava de um por vez no arquivo aberto `f`, sem esperar: OSError se outro processo já segura. O sistema solta a
    trava sozinho se o processo morrer (no Windows e no Linux): não existe trava órfã."""
    if os.name == "nt":
        import msvcrt
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


def destrancar(f) -> None:
    """Solta a trava posta por trancar()."""
    if os.name == "nt":
        import msvcrt
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        fcntl.flock(f.fileno(), fcntl.LOCK_UN)


def abrir_pasta(caminho) -> bool:
    """Abre no gerenciador de arquivos do sistema (Explorador no Windows, xdg-open fora dele).
    False se não houver gerenciador: quem chama avisa o que aconteceu (nada calado de erro)."""
    if os.name == "nt":
        os.startfile(str(caminho))  # noqa: S606  só abre o Explorador
        return True
    return abrir_pasta_linux(caminho)


def fonte(nomes: list[str]) -> str:
    """Arquivo de fonte para desenhar texto (render e satelite): no Windows, a primeira da lista que existir na pasta
    das fontes do sistema; fora dele, o fontconfig acha uma família equivalente (fonte_linux)."""
    if os.name != "nt":
        return fonte_linux(nomes)
    pasta = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    for n in nomes:
        if (pasta / n).exists():
            return str(pasta / n)
    return str(pasta / "arial.ttf")


def python_do_venv(venv: Path) -> Path:
    """O Python de um ambiente (venv): Scripts/python.exe no Windows, bin/python fora dele (cada instalador cria o seu)."""
    return venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


# o instalador que a pessoa roda neste sistema e o que dele, se mudar numa atualização, pede para rodá-lo de novo
# (cada sistema só olha o seu: mudança no de Linux não manda quem está no Windows instalar de novo)
INSTALADOR = "INSTALAR_PANDORA.bat" if os.name == "nt" else "INSTALAR_PANDORA_LINUX.sh"
ARQUIVOS_DO_INSTALADOR = (INSTALADOR,) if os.name == "nt" else ("instalador_linux", INSTALADOR)


def mostrar_no_gerenciador(item) -> bool:
    """Mostra `item` (arquivo ou pasta) no gerenciador de arquivos: selecionado no Explorador (em dois argumentos: num
    só, caminho com espaço abre "Documentos"); fora do Windows, a pasta-mãe aberta (o xdg-open não seleciona).
    False sem gerenciador: quem chama avisa (nada calado de erro)."""
    if os.name == "nt":
        subprocess.Popen(["explorer", "/select,", str(item)])  # noqa: S603,S607  só abre o Explorador
        return True
    return abrir_pasta_linux(Path(item).parent)

