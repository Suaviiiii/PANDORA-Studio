#!/usr/bin/env bash
# Instalador da PANDORA para Linux (espelho do instalar.ps1 de Windows; comportamento de Windows intocado).
# Baixa tudo das fontes oficiais para dentro da pasta do PANDORA (só o atalho .desktop fica fora):
# Python 3.12, PyTorch da placa, Node, navegador sem janela e modelos. Pode rodar de novo: o que já
# está pronto é pulado e um download que caiu continua de onde parou. Nada pesado roda aqui.
# Regras: nunca root, nunca sudo (o que falta no sistema é listado com o comando sugerido). Python, Node e
# PyTorch são conferidos por SHA256; o resto vem do pip e do npm (versões fixas) e do navegador do Playwright.
# Uso: INSTALAR_PANDORA_LINUX.sh [--placa amd|nvidia] [--leve] [--so-conferir] [--sem-desktop] [--sim]
set -Eeuo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
RT="$RAIZ/runtime"
DOWN="$RT/_downloads"
LOG="$RT/instalar.log"
PLACA_FORCADA=""; LEVE_PEDIDA=""; SOCONFERIR=""; SEM_DESKTOP=""; SIM=""

while [ $# -gt 0 ]; do
    case "$1" in
        --placa) [ $# -ge 2 ] || { echo "--placa precisa de um valor (amd ou nvidia)"; exit 1; }; PLACA_FORCADA="$2"; shift 2 ;;
        --placa=*) PLACA_FORCADA="${1#--placa=}"; shift ;;
        --leve) LEVE_PEDIDA=1; shift ;;
        --so-conferir) SOCONFERIR=1; shift ;;
        --sem-desktop) SEM_DESKTOP=1; shift ;;
        --sim) SIM=1; shift ;;
        *) echo "Opção desconhecida: $1"; exit 1 ;;
    esac
done
[ -n "$SOCONFERIR" ] && SIM=1  # conferir de novo é só rodar de novo: o que está pronto é pulado, nada pergunta

PASSO_N=0; PASSO_TXT="(início)"
passo() { PASSO_N=$((PASSO_N+1)); PASSO_TXT="$1"; echo ""; echo "[$PASSO_N/9] $1"; }
parar() { echo ""; echo "✗ $1"; exit 1; }
aviso() { echo "  ⚠ $1"; }
ok() { echo "  ✓ $1"; }

# baixa com retomada (-C -) e resumo conferido ANTES de usar (o arquivo baixado tem que ser o original)
baixar() { # $1=url $2=nome $3=sha256
    local url="$1" nome="$2" esperado="$3"
    local arq="$DOWN/$nome"
    if [ -s "$arq" ]; then
        if echo "$(sha256sum "$arq" | awk '{print $1}')" | grep -q "^$esperado$"; then
            echo "  $nome já baixado: conferido e aproveitado" >&2
            echo "$arq"; return 0
        fi
        rm -f "$arq"
    fi
    echo "  baixando $nome…" >&2
    curl -L --proto '=https' --proto-redir '=https' --fail --retry 5 --retry-delay 5 -C - --progress-bar -o "$arq.parcial" "$url"
    local soma; soma=$(sha256sum "$arq.parcial" | awk '{print $1}')
    if [ "$soma" != "$esperado" ]; then
        rm -f "$arq.parcial"
        parar "o arquivo baixado não é o original ($nome, SHA256 diferente): apagado; rode o instalador de novo"
    fi
    mv "$arq.parcial" "$arq"
    echo "$arq"
}

fail_traps() {
    echo ""
    echo "✗ A instalação parou no passo [$PASSO_N/9] $PASSO_TXT:"
    echo "    $1 (linha $2)"
    echo "  Rode o instalador de novo (ele continua de onde parou). O log completo está em runtime/instalar.log: use-o ao pedir ajuda."
    exit 1
}
trap 'fail_traps "$BASH_COMMAND" "$LINENO"' ERR
exec > >(tee -a "$LOG") 2>&1

mkdir -p "$RT" "$DOWN"
# uma instalação por vez nesta pasta: duas juntas baixam o mesmo modelo e uma tira o .parcial da outra (o
# FileNotFoundError "intermitente" do baixar_modelos.py). A trava some sozinha quando este instalador termina.
if command -v flock >/dev/null; then
    exec 9>"$RT/instalar.trava"
    flock -n 9 || parar "Já tem um instalador do PANDORA rodando nesta pasta. Espere ele terminar (ou feche o outro terminal) e rode de novo."
fi
echo "== PANDORA — instalação Linux, $(date '+%F %H:%M') — $RAIZ"
SO_NOME=$( (. /etc/os-release && echo "${PRETTY_NAME:-?}") 2>/dev/null || echo "?")  # num subshell: o os-release não mexe nas variáveis daqui
echo "== SO: $(uname -sr); $SO_NOME"

# ---------------------------------------------------------------- 1. ambiente e placa de vídeo
passo "O PC e a placa de vídeo"
[ "$(id -u)" -eq 0 ] && parar "Não rode como root (sudo): a PANDORA instala tudo dentro da pasta dela, sem precisar de administrador. Rode como seu usuário."
[ "$(id -g)" -eq 0 ] && parar "Não rode com o grupo root."
[ "${BASH_VERSINFO[0]}" -lt 4 ] && parar "Precisa de Bash 4 ou mais novo."  # o --version sai traduzido ("versão") e o sed não achava

for ferr in curl tar xz; do command -v "$ferr" >/dev/null || FALTANDO="${FALTANDO:-}$ferr "; done
if [ -n "${FALTANDO:-}" ]; then
    ID=""; [ -r /etc/os-release ] && . /etc/os-release
    case "${ID:-}" in
        fedora|rhel|centos|rocky|alma) CMD="sudo dnf install -y $FALTANDO" ;;
        debian|ubuntu|mint|pop) CMD="sudo apt install -y $FALTANDO" ;;
        arch|manjaro|endeavouros) CMD="sudo pacman -S --needed $FALTANDO" ;;
        opensuse*) CMD="sudo zypper install $FALTANDO" ;;
        *) CMD="(instale com o gerenciador da sua distribuição) $FALTANDO" ;;
    esac
    parar "Faltam ferramentas do sistema: $FALTANDO
    Instale-as (uma vez só, com administrador) e rode este instalador de novo:
      $CMD
    O instalador não roda sudo por você."
fi

# pasta sincronizada (OneDrive/Dropbox/...): o runtime troca arquivo demais e enche a sincronização
case "$RAIZ" in *OneDrive*|*Dropbox*|*"Google Drive"*|*"GoogleDrive"*)
    aviso "A pasta do PANDORA parece estar em uma pasta sincronizada ($RAIZ). O runtime (~20 GB de troca de arquivos) vai para a sincronização."
    if [ -z "$SIM" ] && [ -t 0 ]; then
        read -r -p "  Continuar mesmo assim? (s/N) " RESP; [ "$RESP" = "s" ] || [ "$RESP" = "S" ] || parar "Escolha uma pasta fora da sincronização e rode o instalador de lá."
    fi ;;
esac

RAM_GB=$(awk '/MemTotal/ {printf "%.1f", $2/1048576}' /proc/meminfo)
RAM_CURTA=$(awk -v r="$RAM_GB" 'BEGIN{print (r < 13) ? 1 : 0}')
DISCO_GB=$(df -BG --output=avail "$RAIZ" | tail -1 | tr -dc '0-9')
DISCO_GB=${DISCO_GB:-0}
PRECISO=25; [ -n "$LEVE_PEDIDA" ] && PRECISO=10
[ "$DISCO_GB" -lt "$PRECISO" ] && parar "Só ${DISCO_GB} GB livres no disco da instalação. A instalação completa precisa de uns ${PRECISO} GB (mais o espaço dos vídeos)."
[ -n "$LEVE_PEDIDA" ] && aviso "--leve pedida: PyTorch do processador, sem voz local (o que só existe na placa falha na hora)."
[ "$RAM_CURTA" = 1 ] && aviso "Este PC tem ${RAM_GB} GB de memória RAM. O recomendado é 16 GB ou mais (a partir de 13 GB grava sem aperto). A instalação segue."

# placa: o mesmo critério do util.placa — lspci (ou o driver em /sys, pelo módulo sistema.py do PANDORA)
export PYTHONPATH="$RAIZ${PYTHONPATH:+:$PYTHONPATH}"
NOMES_PLACAS=$(python3 -c "from pandora.nucleo.sistema import placas_linux; print(' · '.join(placas_linux()))" 2>/dev/null || true)
echo "  o sistema vê: ${NOMES_PLACAS:-(nenhuma placa de vídeo listável)}"
BAIXO=$(echo "$NOMES_PLACAS" | tr '[:upper:]' '[:lower:]')
PLACA=""
if [ -n "$PLACA_FORCADA" ]; then
    case "$PLACA_FORCADA" in nvidia|amd) PLACA="$PLACA_FORCADA" ;; *) parar "--placa só aceita nvidia ou amd." ;; esac
elif echo "$BAIXO" | grep -q nvidia; then PLACA=nvidia
elif echo "$BAIXO" | grep -qE "amd|radeon"; then PLACA=amd; fi

COMPATIVEL=1; MOTIVO=""; VRAM_MB=0
if [ -z "$PLACA" ]; then
    COMPATIVEL=0; MOTIVO="o sistema não mostra nenhuma placa NVIDIA nem AMD Radeon neste PC."; PLACA=nenhuma
elif [ "$PLACA" = nvidia ]; then
    if command -v nvidia-smi >/dev/null; then
        # o nvidia-smi falha com o módulo fora do kernel (kernel novo, Secure Boot) e o driver antigo não conhece o compute_cap:
        # vazio cai no "driver antigo ou não achado" logo abaixo (modo PC fraco), em vez de parar a instalação
        DRIVER=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader 2>/dev/null | head -1 | tr -d '[:space:]' || true)
        CC=$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader 2>/dev/null | head -1 | tr -d '[:space:]' || true)
        VRAM_MB=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits 2>/dev/null | head -1 | tr -d '[:space:]' || true)
        # driver com dois ou três números (595.112.07): compara o 1º e o 2º como números, não o texto inteiro
        if [[ "$DRIVER" =~ ^[0-9]+(\.[0-9]+)+$ ]] && awk -v d="$DRIVER" 'BEGIN{split(d, v, "."); exit !(v[1] > 551 || (v[1] == 551 && v[2] >= 76))}'; then
            ok "NVIDIA, driver $DRIVER"
        else
            COMPATIVEL=0; MOTIVO="o driver da NVIDIA (${DRIVER:-não achado}) é antigo ou não foi achado: o PANDORA precisa do 551.76 ou mais novo."
        fi
        if [ -n "$CC" ]; then
            ANTIGA=$(awk -v c="$CC" 'BEGIN{print (c+0<7.5)?"1":""}')
            [ -n "$ANTIGA" ] && aviso "placa antiga (compute $CC, ${VRAM_MB} MB): PyTorch CUDA 12.6"
        fi
    else
        COMPATIVEL=0; MOTIVO="sem nvidia-smi: o driver proprietário da NVIDIA não está instalado (o PANDORA precisa dele e do NVENC)."
    fi
    [ "$COMPATIVEL" = 1 ] && [ "${VRAM_MB:-0}" -gt 0 ] && awk -v v="$VRAM_MB" 'BEGIN{exit !(v/1024<4)}' && {
        COMPATIVEL=0; MOTIVO="a placa NVIDIA tem $((VRAM_MB / 1024)) GB de memória; o PANDORA pede 4 GB ou mais."
    }
else
    # a Beta foi testada nas RX 7000/9000 (a mesma família do ROCm do Windows); fora dela, a sonda decide no passo 8
    if ! echo "$NOMES_PLACAS" | grep -qE "RX\s*[79][0-9]{3}"; then
        COMPATIVEL=0; MOTIVO="a placa AMD ($(echo "$NOMES_PLACAS" | head -1)) não é uma Radeon RX 7000 nem RX 9000, a família que o ROCm desta versão atende."
    fi
    VRAM_BYTES=$(rocm-smi --showmeminfo vram --csv 2>/dev/null | grep -oE "^card[0-9]+,[0-9]+" | head -1 | grep -oE "[0-9]+$" || echo 0)
    VRAM_MB=$((VRAM_BYTES / 1048576))
    ok "AMD (ROCm + VAAPI), ${VRAM_MB:-?} MB de memória na placa"
fi

LEVE=""
if [ -n "$LEVE_PEDIDA" ] || { [ "$COMPATIVEL" = 0 ] && [ -z "$PLACA_FORCADA" ]; }; then LEVE=1; fi
if [ "$COMPATIVEL" = 0 ]; then
    echo ""
    echo "  ⚠ ESTA PLACA DE VÍDEO NÃO ESTÁ NOS REQUISITOS MÍNIMOS DO PANDORA"
    echo "    Motivo: $MOTIVO"
    echo "    O que o PANDORA pede: Linux x86_64; placa AMD Radeon RX 7000/9000 ou NVIDIA GeForce GTX 1050 Ti com 4 GB ou melhor"
    echo "    (na NVIDIA, driver 551.76 ou mais novo); 16 GB de memória RAM (com menos de 13 GB grava devagar); 25 GB livres no disco."
    if [ -n "$LEVE" ]; then
        echo "    O que acontece agora: a instalação segue no MODO PC FRACO (grava no processador, bem mais devagar)."
        echo "    A voz local não roda aqui: narre com a voz grátis do Google (Gemini), outra voz por chave ou um áudio seu."
    else
        echo "    Instalação completa pedida com --placa: ela pode não gravar vídeo nesta placa."
    fi
fi

# ---------------------------------------------------------------- 2. Python 3.12
passo "Python 3.12"
python312_ok() { "$1" -c "import sys; sys.exit(0 if sys.version_info[:2] == (3, 12) else 1)" 2>/dev/null; }
PYBASE=""
if [ -x "$RT/python312/bin/python3" ] && python312_ok "$RT/python312/bin/python3"; then
    PYBASE="$RT/python312/bin/python3"; ok "Python do instalador anterior: $PYBASE"
else
    for cand in python3.12 python3; do
        if command -v "$cand" >/dev/null && python312_ok "$(command -v "$cand")"; then PYBASE="$(command -v "$cand")"; break; fi
    done
    [ -n "$PYBASE" ] && ok "Python 3.12 do sistema: $PYBASE (a versão do sistema pode sumir numa atualização; o preferido é o de dentro da pasta)"
fi
if [ -z "$PYBASE" ]; then
    # python-build-standalone, projeto oficial mantido pela Astral: mesmo binário do python.org, sem privilégio
    PBP_URL="https://github.com/astral-sh/python-build-standalone/releases/download/20261211/cpython-3.12.16+20261211-x86_64-unknown-linux-gnu-install_only.tar.gz"
    PBP_SHA="cd959f38722c05b785b263c2514ef9fae32ee0f216de415986e673d6af73dda7"
    echo "  baixando o Python 3.12.16 oficial (57 MB, python-build-standalone/Astral, licença PSF)…"
    PBP=$(baixar "$PBP_URL" "cpython-3.12.16.tar.gz" "$PBP_SHA")
    mkdir -p "$DOWN/py312_tmp" && tar -xzf "$PBP" -C "$DOWN/py312_tmp"
    rm -rf "$RT/python312"; mv "$DOWN/py312_tmp/python" "$RT/python312"
    rm -rf "$DOWN/py312_tmp"
    PYBASE="$RT/python312/bin/python3"
    python312_ok "$PYBASE" || parar "O Python baixado não abriu (arquivo estragado?); rode o instalador de novo."
    ok "Python 3.12.16 instalado em runtime/python312"
fi
pip_instalar() {  # $1 = o Python; o resto vai para o pip, sempre com as mesmas opções
    "$1" -m pip install --quiet --no-cache-dir --no-warn-script-location --disable-pip-version-check "${@:2}"
}
"$PYBASE" -m ensurepip --upgrade >/dev/null 2>&1 || true
pip_instalar "$PYBASE" --upgrade pip

# ---------------------------------------------------------------- 3. PyTorch da placa
passo "PyTorch para ${PLACA} (o maior download: ~2,7 GB na NVIDIA, ~2,5 GB na AMD, ~0,2 GB no processador)"
# a versão testada no Linux (Fedora 45 com RX 7600 XT; Ubuntu 26.04 com RTX 3060), do índice oficial do PyTorch.
# O Windows segue a 2.9.1 (com o ROCm 7.2.1 da AMD); DEPENDENCIAS.md diz as duas (testes/test_sistema_linux.py confere).
TORCH_V="2.10.0"
VISION_V="0.25.0"
INDICE="cpu"; SUFIXO="cpu"
if [ -z "$LEVE" ]; then
    if [ "$PLACA" = nvidia ]; then INDICE="cu128"; SUFIXO="cu128"; [ -n "${ANTIGA:-}" ] && { INDICE="cu126"; SUFIXO="cu126"; }
    elif [ "$PLACA" = amd ]; then INDICE="rocm7.0"; SUFIXO="rocm7.0"; fi
fi
TEM=$("$PYBASE" -c "import importlib.metadata as m; print(m.version('torch'))" 2>/dev/null || echo "-")
TEM=${TEM:--}
if [ "$TEM" = "$TORCH_V+$SUFIXO" ]; then
    ok "o PyTorch desta placa já está instalado nesta pasta: nada a baixar"
else
    # pega do índice oficial do PyTorch o endereço e o SHA256 do wheel exato (o índice publica os dois),
    # baixa com retomada e só então instala o arquivo (as dependências vêm do PyPI)
    wheel_do_indice() { # $1=pacote $2=nome do arquivo (com +); devolve "caminho_baixado"
        local pacote="$1" nome="$2" linha url sha
        linha=$(curl -sf --retry 3 "https://download.pytorch.org/whl/$INDICE/$pacote/" | grep -F "$nome</a>" | head -1) || linha=""
        [ -z "$linha" ] && parar "o wheel $nome não está no índice oficial https://download.pytorch.org/whl/$INDICE/$pacote/ (a versão do PyTorch ou do ROCm mudou? atualize o instalador)."
        url=$(echo "$linha" | sed -E 's/.*href="([^"]*)".*/\1/')
        sha=$(echo "$url" | grep -oE 'sha256=[0-9a-f]{64}' | cut -d= -f2)
        url=${url%%#sha256=*}
        baixar "$url" "$nome" "$sha"
    }
    RODA_TORCH=$(wheel_do_indice torch "torch-$TORCH_V+$SUFIXO-cp312-cp312-manylinux_2_28_x86_64.whl")
    RODA_TV=$(wheel_do_indice torchvision "torchvision-$VISION_V+$SUFIXO-cp312-cp312-manylinux_2_28_x86_64.whl")
    RODA_TA=$(wheel_do_indice torchaudio "torchaudio-$TORCH_V+$SUFIXO-cp312-cp312-manylinux_2_28_x86_64.whl")
    echo "  instalando os três (torch $SUFIXO; as dependências vêm do PyPI e do índice do PyTorch, ex.: triton-rocm)…"
    # as dependências do torch ROCm (triton-rocm==3.6.0) NÃO estão no PyPI: vale o índice oficial do PyTorch (a
    # mesma fonte dos wheels); sem o --extra-index-url o pip acha os wheels e para nas dependências (medido 16/12)
    pip_instalar "$PYBASE" --extra-index-url "https://download.pytorch.org/whl/$INDICE" "$RODA_TORCH" "$RODA_TV" "$RODA_TA"
fi

# ---------------------------------------------------------------- 4. ambientes do PANDORA
passo "Ambientes do PANDORA (interface, placa e voz)"
PYMAIN="$RAIZ/.venv/bin/python"
PYGPU="$RT/venv_gpu/bin/python"
PYVOZ="$RT/venv_omnivoice/bin/python"
venv_ok() { "$1" -c "import sys" >/dev/null 2>&1 && "$1" -m pip --version >/dev/null 2>&1; }
if ! venv_ok "$PYMAIN"; then rm -rf "$RAIZ/.venv"; "$PYBASE" -m venv "$RAIZ/.venv"; fi
ok "ambiente principal pronto"
echo "  instalando o ambiente principal (interface e ferramentas)…"
pip_instalar "$PYMAIN" -r "$RAIZ/requirements.txt"
echo "  instalando o ambiente da placa de vídeo (legenda, rostos e texto nas imagens)…"
if ! venv_ok "$PYGPU"; then rm -rf "$RT/venv_gpu"; "$PYBASE" -m venv --system-site-packages "$RT/venv_gpu"; fi
pip_instalar "$PYGPU" -r "$RAIZ/instalador/requisitos_gpu.txt"
echo "  instalando o detector de rostos…"
pip_instalar "$PYGPU" --no-deps "facenet-pytorch==2.6.0"
if [ -n "$LEVE" ]; then
    aviso "modo PC fraco: o ambiente da voz local é pulado; ela só roda na placa"
else
    echo "  instalando o ambiente da voz (é o mais demorado: pode levar vários minutos)…"
    if ! venv_ok "$PYVOZ"; then rm -rf "$RT/venv_omnivoice"; "$PYBASE" -m venv --system-site-packages "$RT/venv_omnivoice"; fi
    pip_instalar "$PYVOZ" -r "$RAIZ/instalador/requisitos_omnivoice.txt"
fi
# Linux: sem DirectML (é do Windows); a detecção de cabeças fica sem caminho na placa por enquanto (aviso no passo 8)

# ---------------------------------------------------------------- 5. Node, motor HTML e navegador sem janela
passo "Node, motor HTML e navegador sem janela"
NODE_BIN=""
if command -v node >/dev/null; then
    VN=$(node -v | tr -d 'v')
    if [[ "$VN" == 22.* ]]; then NODE_BIN=$(command -v node); ok "Node do sistema $VN"
    else aviso "o Node do sistema é $VN; o testado é 22.x: usando o de dentro da pasta"; fi
fi
if [ -z "$NODE_BIN" ]; then
    if [ -x "$RT/node/bin/node" ]; then NODE_BIN="$RT/node/bin/node"; ok "Node da instalação anterior"
    else
        NODE_URL="https://nodejs.org/dist/v22.23.4/node-v22.23.4-linux-x64.tar.xz"
        NODE_SHA="1805bcd35e6815559bd2eb97db438d3fdb0eb3a5e6a977b7c1badca76337e9ce"
        echo "  baixando o Node 22.23.4 oficial (26 MB, nodejs.org, licença MIT)…"
        NZ=$(baixar "$NODE_URL" "node-linux.tar.xz" "$NODE_SHA")
        rm -rf "$RT/node"; mkdir -p "$RT"; tar -xJf "$NZ" -C "$RT"; mv "$RT/node-v22.23.4-linux-x64" "$RT/node"
        NODE_BIN="$RT/node/bin/node"; ok "Node 22.23.4 instalado em runtime/node"
    fi
fi
NODEP="$(dirname "$NODE_BIN")"
export PATH="$NODEP:$PATH"
export PLAYWRIGHT_BROWSERS_PATH="$RT/ms-playwright"
export npm_config_cache="$DOWN/npm_cache" npm_config_update_notifier=false
if (
    cd "$RAIZ/motor_html"
    "$NODEP/npm" ci --no-audit --no-fund
    node node_modules/playwright-core/cli.js install chromium-headless-shell
); then ok "motor HTML e navegador sem janela prontos"; else parar "o npm ci ou o navegador sem janela falhou (log acima; rode de novo)"; fi
VENDOR="$RAIZ/motion_pacotes/_vendor"
if [ ! -f "$VENDOR/gsap.min.js" ] || [ ! -f "$VENDOR/DrawSVGPlugin.min.js" ] || [ ! -f "$VENDOR/MotionPathPlugin.min.js" ] || [ ! -f "$VENDOR/SplitText.min.js" ]; then
    echo "  baixando o GSAP 3.14.2 (biblioteca de animação dos estilos, licença própria em licencas/GSAP.md)…"
    if (
        cd "$DOWN" && "$NODEP/npm" pack gsap@3.14.2 --silent --no-audit --no-fund >/dev/null
        mkdir -p "$DOWN/gsap" "$VENDOR" && tar -xzf "$DOWN/gsap-3.14.2.tgz" -C "$DOWN/gsap"
        for a in gsap.min.js DrawSVGPlugin.min.js MotionPathPlugin.min.js SplitText.min.js; do cp "$DOWN/gsap/package/dist/$a" "$VENDOR/$a"; done
    ); then ok "GSAP dos estilos"; else parar "o download do GSAP falhou; rode o instalador de novo"; fi
fi

# ---------------------------------------------------------------- 6. modelos
passo "Modelos de IA (voz, legenda, juiz visual, rostos e texto nas imagens) — ~7 GB"
export PYTHONIOENCODING=utf-8
if [ -n "$LEVE" ]; then
    aviso "modo PC fraco: só os detectores de cabeça (4 MB); a voz local e o juiz de imagens são da placa"
    "$PYGPU" "$RAIZ/instalador/baixar_modelos.py" --leve
else
    "$PYGPU" "$RAIZ/instalador/baixar_modelos.py"
fi

# ---------------------------------------------------------------- 7. configuração (sem chaves: cada pessoa usa o login da própria IA)
passo "Configuração"
gravar_placa() {  # $1: 1 = compatível, 0 = não; o config.json tem um gravador só (linux_ajustar.py configurar)
    COMPAT_JSON="$1" AVISO_JSON="$MOTIVO" PLACA_JSON="$PLACA" "$PYMAIN" "$RAIZ/instalador_linux/linux_ajustar.py" configurar
}
gravar_placa "$COMPATIVEL"
ok "config.json com a placa ($PLACA, compatível=$COMPATIVEL)"
if [ -f "$RAIZ/pacotes/vozes-prontas.zip" ]; then  # versão grátis: as vozes vêm no repositório (não é download)
    if "$PYMAIN" -c "from pandora.nucleo.voz.omnivoice import vozes; print('  vozes prontas novas na biblioteca:', vozes.importar_prontas())" 2>&1; then
        ok "vozes prontas importadas"
    else
        aviso "as vozes prontas não entraram; depois, na tela Voz: Importar pacote .zip com pacotes/vozes-prontas.zip"
    fi
fi

# ---------------------------------------------------------------- 8. conferência e codificador de vídeo
passo "Conferindo os ambientes e ajustando para a sua placa"
pip_conferido() {
    local saida ruins
    saida=$("$1" -m pip check 2>&1 || true)
    ruins=$(echo "$saida" | grep -v "^facenet-pytorch" | grep -v "No broken requirements" || true)
    if [ -n "$ruins" ]; then
        parar "conflito de versão em $1:
$ruins"
    fi
}
pip_conferido "$PYGPU"
[ -z "$LEVE" ] && pip_conferido "$PYVOZ"
"$PYGPU" -c "import transformers, easyocr, facenet_pytorch, cv2; torch_ones = __import__('torch').ones(8).sum()"
[ -z "$LEVE" ] && "$PYVOZ" -c "import omnivoice, fastapi, uvicorn, transformers" && ok "ambientes abrem sem conflito"
if [ -n "$LEVE" ]; then
    (cd "$RAIZ" && "$PYMAIN" -c "from pandora.nucleo.pc_fraco import gravador; print('  ✓ modo PC fraco: o vídeo grava no', gravador()['nome'])")
else
    SEM_PLACA=""
    for py in "$PYGPU" "$PYVOZ"; do
        SAIDA=$("$py" "$RAIZ/instalador/sonda_placa.py" 2>&1) && COD=0 || COD=$?
        echo "$SAIDA" | tail -1
        if [ "$COD" != 0 ]; then SEM_PLACA=1; fi
    done
    if [ -n "$SEM_PLACA" ]; then
        MOTIVO="${MOTIVO} O PyTorch instalado não conseguiu rodar nesta placa."
        COMPATIVEL=0
        gravar_placa 0
        aviso "o PyTorch não roda nesta placa: o PANDORA liga o modo PC fraco (grava sem a placa, bem mais devagar)"
    else
        echo "  ✓ o PyTorch roda na placa (kernel de teste ok)"
    fi
fi
if [ "$PLACA" != nenhuma ]; then
    "$PYMAIN" "$RAIZ/instalador_linux/linux_ajustar.py" || true  # código 3 = sem codificador de hardware: o aviso já saiu
fi

# ---------------------------------------------------------------- 9. atalho, limpeza e relatório
passo "Atalho no menu de aplicações e limpeza"
if [ -z "$SEM_DESKTOP" ]; then
    APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"; mkdir -p "$APPS"
    ICON=""
    ICONS="${XDG_DATA_HOME:-$HOME/.local/share}/icons"; mkdir -p "$ICONS"
    if "$PYMAIN" -c "
from PIL import Image
import pathlib
ico = pathlib.Path('$RAIZ/pandora.ico')
Image.open(ico).convert('RGBA').save(pathlib.Path('$ICONS') / 'pandora-estudio.png')
" 2>/dev/null; then
        ICON="$ICONS/pandora-estudio.png"; ok "ícone instalado (pandora.ico do projeto, convertida para PNG)"
    else
        aviso "o ícone não saiu (sem PIL ou arquivo faltando): o atalho fica sem ícone"
    fi
    cat > "$APPS/pandora-estudio.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=PANDORA
GenericName=Estúdio de vídeo
Comment=Editor automático para canal faceless (roda em localhost:4330)
Exec="${RAIZ}/ABRIR_ESTUDIO_LINUX.sh"
Icon=${ICON}
Terminal=false
Categories=AudioVideo;Video;
StartupWMClass=PANDORA
EOF
    command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" || true
    ok "atalho criado em $APPS/pandora-estudio.desktop (aparece no menu de aplicações; fixe-o no painel pelo menu)"
fi
rm -rf "$DOWN"
GB=$(du -sBG "$RAIZ" 2>/dev/null | tail -1 | tr -dc '0-9')
echo ""
if [ -n "$LEVE" ]; then
    echo "✓ PANDORA instalada no modo PC fraco (${GB} GB): grava vídeo sem a placa, bem mais devagar."
elif [ "${COMPATIVEL:-0}" != 1 ]; then
    echo "✓ PANDORA instalada (${GB} GB), mas fora do mínimo: ${MOTIVO}"
else
    echo "✓ PANDORA instalada (${GB} GB)."
fi
echo "  Para abrir: ./ABRIR_ESTUDIO_LINUX.sh nesta pasta, o atalho 'PANDORA' no menu de aplicações, ou python -m pandora web."
echo "  Para parar um servidor em segundo plano: ./ABRIR_ESTUDIO_LINUX.sh stop. Para conferir: INSTALAR_PANDORA_LINUX.sh --so-conferir."
TEM_IA="claude codex opencode agy"  # as que faltam: basta achar uma para a lista esvaziar
for ia in $TEM_IA; do
    if command -v "$ia" >/dev/null || [ -x "$HOME/.local/bin/$ia" ]; then TEM_IA=""; fi
done
if [ -n "$TEM_IA" ]; then
    echo ""
    echo "PRONTO, FALTA 1 COISA: nenhuma IA de texto achada no PATH (${TEM_IA}). Sem ela o PANDORA abre, mas não escreve roteiro."
    echo "  Instale uma (Claude Code, Codex, OpenCode...) e faça o login; depois: Testar minhas IAs na tela do estúdio."
fi
{
echo "== RELATÓRIO DA INSTALAÇÃO — $(date '+%F %H:%M')"
echo "SO: $(uname -sr) — $SO_NOME; Python: $("$PYMAIN" -V 2>&1 | head -1) em $RAIZ/.venv"
echo "Placa: $PLACA (compatível=$COMPATIVEL; ${VRAM_MB:-?} MB) — codificador: $(grep -o '"codificador_linux": "[a-z]*"' "$RAIZ/config.json" 2>/dev/null | head -1 || echo 'hardware (padrão do sistema)')"
echo "Backend do PyTorch: ${SUFIXO:-?} — torch $TEM"
echo "Pendências: $( [ -n "$LEVE" ] && echo 'modo PC fraco; ' )$( [ -n "${SEM_PLACA:-}" ] && echo 'sonda da placa falhou; ' )$( [ -n "${TEM_IA:-}" ] && echo "IA de texto ausente ($TEM_IA); " )DirectML (cabeças) é do Windows — sem caminho na placa no Linux"
echo "Abrir: $RAIZ/ABRIR_ESTUDIO_LINUX.sh  (localhost:4330) — Parar: $RAIZ/ABRIR_ESTUDIO_LINUX.sh stop"
} > "$RT/relatorio_instalacao.txt"
echo "  (relatório salvo em runtime/relatorio_instalacao.txt)"
exit 0
