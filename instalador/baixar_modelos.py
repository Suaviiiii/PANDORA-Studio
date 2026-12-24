# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Baixa os pesos dos modelos das fontes oficiais para runtime/modelos (roda no Python da placa, sem usar a placa).
Já baixado = pula (pode rodar de novo para continuar um download que caiu). Com --leve (modo PC fraco): só os detectores
de cabeça (4 MB), que rodam no DirectML do chip de vídeo do PC, e o Whisper pequeno (a legenda sem chave); o resto é da placa.
B20 (Beta): cada modelo do Hugging Face vem numa revisão fixa (a que roda no PANDORA de referência) e cada arquivo
avulso confere o SHA256 (EasyOCR: o MD5 que o próprio pacote traz). Arquivo diferente é apagado e o download para.
23/12: a biblioteca do Hugging Face desistia na primeira falha de rede e, com a pasta pela metade, dizia que estava pronta.
Agora modelos.json traz o nome, o tamanho e o resumo de cada arquivo (ferramentas/listar_modelos.py): só falta o que falta de
verdade, e o que a biblioteca não trouxer vem arquivo por arquivo, primeiro pelo Python e depois pelo curl do Windows.

Uso: runtime\\venv_gpu\\Scripts\\python.exe instalador\\baixar_modelos.py
"""
from __future__ import annotations

import contextlib
import errno
import hashlib
import http.client
import json
import shutil
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
MODELOS = RAIZ / "runtime" / "modelos"
os.environ["HF_HUB_CACHE"] = str(MODELOS / "hub")
os.environ["HF_HOME"] = str(MODELOS)  # o cache de download (xet) cai aqui, não no perfil do Windows; o instalador apaga no fim
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
for _sobra in ("HF_HUB_OFFLINE", "HF_ENDPOINT", "HF_TOKEN", "HUGGING_FACE_HUB_TOKEN"):  # ajustes de outro programa deste PC
    os.environ.pop(_sobra, None)  # uma chave vencida dava "não autorizado" até nos modelos públicos

PESOS = ["*.json", "*.safetensors", "*.txt", "*.model", "*.jinja", "*.tiktoken"]  # sem cópias .bin/.msgpack/.h5 repetidas
WHISPER_PEQUENO = "openai/whisper-small"  # o mesmo de pandora/nucleo/pc_fraco.py (o teste confere)
HF = [("openai/whisper-large-v3-turbo", "41f01f3fe87f28c78e2fbf8b568835947dd65ed9", PESOS),    # tempos das palavras
      (WHISPER_PEQUENO, "973afd24965f72e36ca33b3055d56a652f456b4d", PESOS),                    # revisão da narração; no modo leve, a legenda
      ("k2-fsa/OmniVoice", "c5fdb5ccb189668d56333f77ba2629f4cd7535f4", PESOS),                 # voz
      ("google/siglip2-base-patch16-224", "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2", PESOS)]  # juiz visual e estilos
ARQUIVOS = [
    ("rvm/rvm_mobilenetv3_fp32.torchscript",  # GPL-3.0: arquitetura e pesos vêm juntos neste arquivo oficial
     "https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.torchscript",
     "f01e0c9338b9a6a31b881ea6d4360d70c1e549701b3792e14c9ed88d6196c5a1"),
    ("opencv_zoo/face_detection_yunet_2023mar.onnx",
     "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
     "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"),
    ("opencv_zoo/object_detection_nanodet_2022nov.onnx",
     "https://github.com/opencv/opencv_zoo/raw/main/models/object_detection_nanodet/object_detection_nanodet_2022nov.onnx",
     "4b82da9944b88577175ee23a459dce2e26e6e4be573def65b1055dc2d9720186"),
]
SITE = "https://huggingface.co"
LISTA = Path(__file__).with_name("modelos.json")  # {modelo: {revisao, arquivos: [[nome, tamanho, resumo]]}}
ESPERAS = (5, 15, 30, 60)  # segundos entre uma tentativa e a outra: a queda curta passa sozinha
PARADO_S = 60  # download pelo Windows sem andar por este tempo conta como queda
PASSAGEIROS = (408, 425, 429, 500, 502, 503, 504)  # respostas de site ocupado: vale tentar de novo
# o RVM recorta a pessoa do vídeo, função que nem toda versão traz: sem o arquivo dela, o modelo não é baixado
if not (RAIZ / "pandora" / "nucleo" / "shorts" / "shorts_recorte.py").is_file():
    ARQUIVOS = [a for a in ARQUIVOS if not a[0].startswith("rvm/")]


def resumo(arq: Path, algoritmo: str = "sha256") -> str:
    """`git` é o resumo que o Hugging Face publica dos arquivos pequenos: SHA1 com o tamanho na frente."""
    h = hashlib.new("sha1" if algoritmo == "git" else algoritmo)
    if algoritmo == "git":
        h.update(f"blob {arq.stat().st_size}\0".encode("ascii"))
    with open(arq, "rb") as f:
        while bloco := f.read(1 << 20):
            h.update(bloco)
    return h.hexdigest()


def conferir(arq: Path, esperado: str, algoritmo: str = "sha256") -> None:
    if resumo(arq, algoritmo) != esperado:
        verdadeiro = arq.resolve()  # na pasta do Hugging Face o nome pode ser só um atalho para o arquivo de verdade
        arq.unlink()
        verdadeiro.unlink(missing_ok=True)
        raise SystemExit(f"{arq.name}: o arquivo baixado não é o original (resumo {algoritmo} diferente); apagado")


def ja_tem(arq: Path, esperado: str | None, algoritmo: str = "sha256") -> bool:
    """Arquivo já baixado só vale se o resumo bate (auditoria 14/11): o que veio corrompido ou trocado é baixado de novo."""
    if not arq.exists() or arq.stat().st_size == 0:
        return False
    if esperado and resumo(arq, algoritmo) != esperado:
        print(f"  {arq.name}: resumo diferente do original; baixando de novo", flush=True)
        arq.unlink()
        return False
    return True


def motivo_da_rede(e: BaseException) -> str:
    """O erro da internet em palavras: o que a pessoa lê e o suporte usa. Olha também a causa guardada dentro do erro."""
    junto, visto = "", e
    while visto is not None and len(junto) < 4000:
        junto, visto = f"{junto} {type(visto).__name__} {visto}".lower(), visto.__cause__ or visto.__context__
    casos = ((("no space left", "winerror 112", "winerror 39"), "o disco encheu"),
             (("getaddrinfo", "name resolution", "nameresolution", "11001", "11002", "11004"),
              "o PC não achou o endereço do site: internet fora, VPN ou bloqueio na rede"),
             (("certificate",), "o antivírus ou a rede troca o certificado do site, e a conexão segura não fecha"),
             (("proxy",), "o proxy configurado no Windows não respondeu"),
             ((" 429", "too many requests"), "o site está limitando os pedidos deste endereço agora"),
             ((" 403", "forbidden"), "a rede ou o site recusou o pedido (403)"),
             (("refused", "10061", "10013"), "a conexão foi recusada: antivírus, firewall ou rede"),
             (("timed out", "timeout", "10060"), "o site não respondeu a tempo"),
             (("reset", "aborted", "10053", "10054", "incompleteread", "remotedisconnected", "eof occurred"), "a conexão caiu no meio"),
             (("ssl",), "a conexão segura com o site não fechou: antivírus, VPN ou rede"),  # depois do prazo e da queda, que trazem "_ssl.c"
             ((" 500", " 502", " 503", " 504"), "o site está fora do ar agora"))
    return next((frase for marcas, frase in casos if any(m in junto for m in marcas)), f"a internet falhou ({type(e).__name__})")


def _pelo_python(url: str, tmp: Path, nome: str) -> None:
    """Uma tentativa: continua do que já veio. O erro de rede sobe para quem chamou."""
    ja = tmp.stat().st_size if tmp.exists() else 0
    print(f"  baixando {nome}…" + (f" (retomando de {ja >> 20} MB)" if ja else ""), flush=True)
    pedido = urllib.request.Request(url, headers={"User-Agent": "pandora-instalador", **({"Range": f"bytes={ja}-"} if ja else {})})
    with urllib.request.urlopen(pedido, timeout=60) as r:
        retomou = ja and r.status == 206  # o servidor que ignora o Range manda tudo de novo (200): recomeça
        recebido = 0
        with open(tmp, "ab" if retomou else "wb") as f:
            while bloco := r.read(1 << 20):
                f.write(bloco)
                recebido += len(bloco)
        if recebido != int(r.headers.get("Content-Length", recebido)):  # o read() não avisa quando a conexão cai no meio
            raise http.client.IncompleteRead(b"")


def _pelo_windows(url: str, tmp: Path) -> int:
    """O curl do Windows usa os certificados do próprio Windows: passa onde o antivírus troca o certificado do site e o Python
    recusa. O que ele traz passa pela mesma conferência do resumo. Devolve o código dele: 0 = veio inteiro, 23 = não gravou."""
    curl = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "curl.exe"
    if not curl.is_file():
        return -1
    print("  tentando pelo Windows…", flush=True)
    # sem o --retry dele, que pode jogar fora o que já veio: quem repete é este laço, e o -C - continua de onde parou
    cmd = [str(curl), "-L", "--fail", "--progress-bar", "--connect-timeout", "30", "--speed-limit", "1000", "--speed-time", str(PARADO_S),
           "-C", "-", "-o", str(tmp), url]
    for espera in (*ESPERAS, None):
        codigo = subprocess.run(cmd, stdin=subprocess.DEVNULL).returncode  # na janela do instalador: a pessoa vê o download andar
        if codigo in (0, 23) or espera is None:
            break
        if codigo == 33:  # este site não continua um download do meio: recomeça
            tmp.unlink(missing_ok=True)
        time.sleep(espera)
    return codigo


def baixar(url: str, destino: Path, sha256: str | None = None, algoritmo: str = "sha256") -> None:
    if ja_tem(destino, sha256, algoritmo):
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(destino.suffix + ".parcial")
    for espera in (*ESPERAS, None):
        try:
            _pelo_python(url, tmp, destino.name)
            break
        except urllib.error.HTTPError as e:
            if e.code == 416:  # o .parcial já era o arquivo inteiro
                break
            erro: BaseException = e
            if e.code not in PASSAGEIROS:
                raise SystemExit(f"{destino.name}: o servidor respondeu {e.code} ({motivo_da_rede(e)}).") from None
        except (OSError, http.client.HTTPException) as e:  # rede caiu no meio (URLError e timeout são OSError)
            if getattr(e, "errno", None) == errno.ENOSPC:  # tentar de novo não cria espaço, e a culpa não é da internet
                raise SystemExit(f"{destino.name}: o disco encheu. Libere espaço e rode o instalador de novo: continua de onde parou.") from None
            erro = e
        if espera is None:
            codigo = _pelo_windows(url, tmp)
            if codigo == 0:
                break
            if codigo == 23 or isinstance(erro, PermissionError):  # o PermissionError da rede vem dentro de um URLError
                raise SystemExit(f"{destino.name}: o Windows não deixou gravar o arquivo (disco cheio, ou o antivírus segurou). Libere "
                                 "espaço, veja se o antivírus barrou a pasta do PANDORA e rode o instalador de novo.") from None
            raise SemInternet(f"{destino.name}: {motivo_da_rede(erro)}.", urllib.parse.urlsplit(url).netloc)
        time.sleep(espera)
    if sha256:
        conferir(tmp, sha256, algoritmo)
    os.replace(tmp, destino)


class SemInternet(Exception):
    """Nenhum dos jeitos de baixar conseguiu falar com o site: (o motivo, o endereço do site)."""


def easyocr_pesos() -> None:
    """Os endereços e o MD5 vêm do próprio pacote easyocr instalado (sem copiar URL à mão)."""
    from easyocr.config import detection_models, recognition_models
    pasta = MODELOS / "easyocr"
    for m in (detection_models["craft"], recognition_models["gen2"]["latin_g2"]):
        alvo = pasta / m["filename"]
        if ja_tem(alvo, m["md5sum"], "md5"):
            continue
        z = pasta / (m["filename"] + ".zip")
        baixar(m["url"], z)
        with zipfile.ZipFile(z) as arq:  # só o peso esperado, com teto: nada de caminho ou arquivo a mais vindo do zip
            info = next((i for i in arq.infolist() if i.filename.rsplit("/", 1)[-1] == m["filename"]), None)
            if not info or info.file_size > 500 << 20:
                z.unlink()
                raise SystemExit(f"{m['filename']}: o zip baixado não tem o peso esperado; apagado")
            with arq.open(info) as orig, open(alvo, "wb") as dest:
                shutil.copyfileobj(orig, dest)
        z.unlink()
        conferir(alvo, m["md5sum"], "md5")


def lista() -> dict:
    return json.loads(LISTA.read_text(encoding="utf-8"))


def pasta_do_modelo(repo: str) -> Path:
    return MODELOS / "hub" / ("models--" + repo.replace("/", "--"))


def falta_do(repo: str, revisao: str) -> list[list]:
    """Os arquivos do modelo que não estão aqui inteiros. O tamanho basta para ver o download que parou no meio; o resumo é
    conferido na hora em que o arquivo chega."""
    pasta = pasta_do_modelo(repo) / "snapshots" / revisao
    return [a for a in lista()[repo]["arquivos"] if not (pasta / a[0]).is_file() or (pasta / a[0]).stat().st_size != a[1]]


def _pela_biblioteca(repo: str, revisao: str, nomes: list[str]) -> None:
    from huggingface_hub import snapshot_download
    from huggingface_hub.file_download import are_symlinks_supported
    # Windows sem permissão de symlink: o teste da biblioteca corre junto com os downloads em paralelo e um deles
    # tenta o symlink antes do teste acabar (WinError 1314). Testar antes, numa thread só, evita a corrida.
    are_symlinks_supported(pasta_do_modelo(repo))
    snapshot_download(repo, revision=revisao, allow_patterns=nomes)


def hf(repo: str, revisao: str, padroes: list[str]) -> None:
    pasta = pasta_do_modelo(repo)
    falta = falta_do(repo, revisao)
    if falta:
        print(f"  modelo {repo} ({sum(a[1] for a in falta) / 2**30:.1f} GB)…".replace(".", ",", 1) if sum(a[1] for a in falta) > 50 << 20
              else f"  modelo {repo}…", flush=True)
        try:  # o caminho rápido: vários pedaços ao mesmo tempo
            _pela_biblioteca(repo, revisao, [a[0] for a in falta])
        except Exception as e:  # noqa: BLE001  qualquer falha dela tem o caminho de baixo
            print(f"  o caminho rápido não deu ({motivo_da_rede(e)}); baixando um arquivo por vez", flush=True)
        for nome, tamanho, marca in falta:
            algoritmo, esperado = marca.split(":")
            arq = pasta / "snapshots" / revisao / nome
            if arq.is_file() and arq.stat().st_size == tamanho:
                conferir(arq, esperado, algoritmo)
            else:
                baixar(f"{SITE}/{repo}/resolve/{revisao}/{nome}", arq, esperado, algoritmo)
        # pedaço que um dos dois caminhos largou e o outro não usou: até 2,4 GB à toa no disco
        for sobra in (*(pasta / "blobs").glob("*.incomplete"), *(pasta / "snapshots" / revisao).rglob("*.parcial")):
            with contextlib.suppress(OSError):
                sobra.unlink()
    # quem carrega pede "main" (sem internet, HF_HUB_OFFLINE): aponta o main para a revisão fixa
    (pasta / "refs").mkdir(parents=True, exist_ok=True)
    (pasta / "refs" / "main").write_text(revisao, encoding="ascii")


def main() -> int:
    leve = "--leve" in sys.argv
    for repo, revisao, padroes in (h for h in HF if not leve or h[0] == WHISPER_PEQUENO):
        hf(repo, revisao, padroes)
    arquivos = [a for a in ARQUIVOS if not leve or a[0].startswith("opencv_zoo/")]
    for nome, url, sha in arquivos:
        baixar(url, MODELOS / nome, sha)
    if not leve:
        easyocr_pesos()
    falta = [n for n, _, _ in arquivos if not (MODELOS / n).exists()]
    print("modelos prontos" if not falta else f"FALTOU: {falta}", flush=True)
    return 1 if falta else 0


def com_motivo() -> int:
    """main() com a saída que a pessoa entende: o que houve, que nada se perdeu e o que fazer agora."""
    try:
        return main()
    except SemInternet as e:
        motivo, site = e.args
        print(f"✗ Os modelos de IA não baixaram. {motivo}\n"
              "  Nada do que já veio se perde: a instalação continua daqui.\n"
              "  1. Espere uns minutos e tente de novo.\n"
              f"  2. Se repetir, abra https://{site} no navegador deste PC. Não abriu? Desligue a VPN, ou use a internet do\n"
              "     celular só para esta parte: é a rede ou o antivírus que está barrando esse site.", flush=True)
        return 7  # o instalador reconhece: internet, não defeito do pacote


if __name__ == "__main__":
    sys.exit(com_motivo())
