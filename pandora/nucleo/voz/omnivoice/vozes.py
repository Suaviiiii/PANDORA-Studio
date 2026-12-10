# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Biblioteca de vozes do PANDORA (cópia da do VozLab, que não é tocada).

vozes/biblioteca.json + vozes/biblioteca/<id>/<arquivo>: as vozes com o áudio de referência e o texto falado nele.
vozes/catalogo/: catálogo do OmniVoice. vozes/config/: favoritas, apelidos e ajustes de texto longo.
Os ids são os mesmos do VozLab, então os projetos antigos continuam achando a voz escolhida.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import threading
from pathlib import Path

from ...config import cfg
from ...util import PROGRAMA, RAIZ, gravar_json, ler_json, log, trava_arquivo

VOZES_DIR = RAIZ / "vozes"
BIBLIOTECA = VOZES_DIR / "biblioteca.json"
AUDIO_DIR = VOZES_DIR / "biblioteca"
CATALOGO_DIR = VOZES_DIR / "catalogo"
CONFIG_DIR = VOZES_DIR / "config"
EXTENSOES = (".wav", ".mp3", ".flac", ".ogg", ".m4a")

# Só existe na versão gratuita (o montador gera): nome, idioma, gênero e grupo das vozes da Pro. Nunca áudio, id nem texto.
VITRINE = Path(__file__).with_name("vitrine_vozes.json")
_CHAVES_VITRINE = ("nome", "idioma", "genero", "grupo")

VOZLAB_DADOS = Path(os.environ.get("APPDATA", "")) / "sh.voicebox.app"
_trava = threading.Lock()


def _ler_vozlab(dados: Path) -> list[dict]:
    """As vozes do VozLab (só lê: banco aberto em modo somente leitura), com o áudio de referência de cada uma."""
    banco = dados / "voicebox.db"
    if not banco.exists():
        raise ValueError(f"Biblioteca do VozLab não encontrada em {dados}.")
    con = sqlite3.connect(f"file:{banco.as_posix()}?mode=ro", uri=True)
    try:
        colunas = {c[1] for c in con.execute("pragma table_info(profiles)")}
        genero = "p.personality" if "personality" in colunas else "null"  # o VozLab guarda FEMALE/MALE aqui
        linhas = con.execute(
            f"select p.id, p.name, p.language, p.voice_type, p.description, s.audio_path, s.reference_text, {genero} "
            "from profiles p left join profile_samples s on s.profile_id = p.id order by p.name").fetchall()
    finally:
        con.close()
    f = dados / "voice-aliases.json"
    apelidos = (json.loads(f.read_text(encoding="utf-8")) or {}).get("aliases", {}) if f.is_file() else {}
    out = []
    for vid, nome, idioma, tipo, desc, audio, ref_txt, pers in linhas:
        origem = (dados / audio.replace("\\", "/")).resolve() if audio else None
        out.append({"id": vid, "nome": nome, "alias": apelidos.get(vid), "idioma": idioma or "pt", "tipo": tipo or "cloned",
                    "descricao": desc, "origem": origem if origem and origem.is_file() else None, "texto": ref_txt,
                    "genero": {"FEMALE": "feminino", "MALE": "masculino"}.get(str(pers or "").upper())})
    return out


def previa_vozlab(dados: Path = VOZLAB_DADOS) -> dict:
    """B04 (Beta): o que a importação copiaria, para a tela pedir a autorização antes. Nada é copiado aqui."""
    if not (dados / "voicebox.db").exists():  # VozLab apagado: lista vazia, não erro 400
        return {"origem": str(dados), "novas": 0, "vozes": [], "mb": 0}
    ja = {v["id"] for v in (ler_json(BIBLIOTECA, []) or [])}
    vozes = sorted(_ler_vozlab(dados), key=lambda v: v["id"] in ja)  # as novas primeiro (17/11: 84 Premium no meio de 655)
    return {"origem": str(dados), "novas": sum(v["id"] not in ja for v in vozes),
            "vozes": [{"id": v["id"], "nome": v["alias"] or v["nome"], "tipo": v["tipo"], "idioma": v["idioma"], "nova": v["id"] not in ja,
                       "mb": round(v["origem"].stat().st_size / 1e6, 1) if v["origem"] else 0} for v in vozes],
            "mb": round(sum(v["origem"].stat().st_size for v in vozes if v["origem"]) / 1e6, 1)}


def importar_do_vozlab(dados: Path = VOZLAB_DADOS, autorizo: bool = False) -> dict:
    """Copia (só lê a origem) as vozes, o catálogo e os ajustes. Rodar de novo traz vozes novas sem duplicar.
    B04 (Beta): nunca sozinho; só quando o usuário vê a lista (previa_vozlab) e confirma que tem autorização."""
    if autorizo is not True:
        raise ValueError("Confirme que você tem autorização de cada pessoa para usar essas vozes.")
    with _trava:
        vozes, copiados = [], 0
        ja = {v["id"]: v for v in (ler_json(BIBLIOTECA, []) or [])}
        for v in _ler_vozlab(dados):
            arq = None
            if v["origem"]:
                destino = AUDIO_DIR / v["id"] / v["origem"].name
                if not (destino.exists() and destino.stat().st_size == v["origem"].stat().st_size):
                    destino.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(v["origem"], destino)
                    copiados += 1
                arq = f"{v['id']}/{v['origem'].name}"
            # campos próprios do PANDORA (ajustes, sem_exclamacao) sobrevivem a uma nova importação
            vozes.append({**ja.get(v["id"], {}), "id": v["id"], "name": v["alias"] or v["nome"], "original_name": v["nome"], "alias": v["alias"],
                          "language": v["idioma"], "voice_type": v["tipo"], "description": v["descricao"],
                          "audio": arq, "reference_text": v["texto"], **({"genero": v["genero"]} if v["genero"] else {})})
        ids = {v["id"] for v in vozes}
        antes = [v for v in (ler_json(BIBLIOTECA, []) or []) if v["id"] not in ids]
        gravar_json(BIBLIOTECA, antes + vozes)  # as que já estavam (as próprias, as da Beta) sobrevivem à importação
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        fav = set(ler_json(CONFIG_DIR / "favoritos.json", {}).get("ids", []) if (CONFIG_DIR / "favoritos.json").exists() else [])
        fav |= set((ler_json(dados / "config" / "favoritos.json", {}) or {}).get("ids", []))
        gravar_json(CONFIG_DIR / "favoritos.json", {"versao": 1, "ids": sorted(fav)})
        if not (CONFIG_DIR / "texto_longo.json").exists() and (dados / "config" / "texto_longo.json").exists():
            shutil.copy2(dados / "config" / "texto_longo.json", CONFIG_DIR / "texto_longo.json")
    log(f"  vozes importadas do VozLab: {len(vozes)} na biblioteca ({copiados} áudio(s) novo(s))")
    return {"vozes": len(vozes), "audios_novos": copiados}


def remover(vid: str) -> dict:
    """B04 (Beta): tira a voz da biblioteca do PANDORA; o áudio dela vai para a Lixeira do Windows (dá para recuperar).
    O VozLab não é tocado."""
    from ...servidor.rotas_pastas import lixeira
    with _trava:
        todas = ler_json(BIBLIOTECA, []) or []
        if not any(v["id"] == vid for v in todas):
            raise ValueError("Voz não encontrada na biblioteca.")
        pasta = (AUDIO_DIR / vid).resolve()
        if pasta.parent != AUDIO_DIR.resolve():  # id vindo da tela: nunca sai da pasta das vozes
            raise ValueError("Voz inválida.")
        if pasta.is_dir():
            lixeira(pasta)
        gravar_json(BIBLIOTECA, [v for v in todas if v["id"] != vid])
        fav = CONFIG_DIR / "favoritos.json"
        if fav.exists():
            d = ler_json(fav, {}) or {}
            gravar_json(fav, {**d, "ids": [i for i in d.get("ids", []) if i != vid]})
    return {"removida": vid}


def registrar_propria(vid: str, nome: str, audio: Path, texto: str, idioma: str = "pt", ajustes: dict | None = None,
                      descricao: str = "") -> dict:
    """Voz do próprio PANDORA (não vem do VozLab): fica no topo da lista e não some ao reimportar."""
    with _trava:
        destino = AUDIO_DIR / vid / f"referencia{audio.suffix.lower()}"
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(audio, destino)
        nova = {"id": vid, "name": nome, "original_name": nome, "alias": None, "language": idioma, "voice_type": "cloned",
                "description": descricao, "audio": f"{vid}/{destino.name}", "reference_text": texto, "propria": True,
                "ajustes": ajustes or {}}
        gravar_json(BIBLIOTECA, [nova] + [v for v in _todas() if v["id"] != vid])
    return nova


def _todas() -> list[dict]:
    return ler_json(BIBLIOTECA, []) or []


def vitrine_vozes() -> dict:
    """As vozes que só vêm na versão Pro, só para mostrar (nome e idioma). Arquivo ausente ou quebrado = nada."""
    try:
        itens = json.loads(VITRINE.read_text(encoding="utf-8"))["vozes"]
        vozes = [{k: i.get(k) for k in _CHAVES_VITRINE} for i in itens if isinstance(i, dict)]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {"total": 0, "vozes": []}
    return {"total": len(vozes), "vozes": vozes}


def lista() -> dict:
    """Mesmo formato do /omnivoice/voices do VozLab (a tela já entende)."""
    vozes = [{"id": "ov_design", "name": "✨ Novo Design de Voz (Por Descrição)", "alias": "[Design] Criação por Atributos",
              "language": "pt", "voice_type": "designed", "has_reference_audio": False, "sample_audio_path": None,
              "reference_text": None, "description": "Gere uma voz única descrevendo idade, tom, sotaque e velocidade."}]
    for v in _todas():
        caminho = amostra(v["id"])
        vozes.append({**{k: v.get(k) for k in ("id", "name", "original_name", "alias", "language", "voice_type",
                                                "description", "reference_text")}, "genero": genero(v), "grupo": grupo(v),
                      "has_reference_audio": caminho is not None, "sample_audio_path": str(caminho) if caminho else None})
    return {"count": len(vozes), "voices": vozes, "vitrine": vitrine_vozes()}


_FEM = re.compile(r"feminin|female|femenin|femminil|weiblich|frauen|mulher|voix f[ée]minine", re.I)
_MASC = re.compile(r"masculin|\bmale\b|maschil|m[äa]nnlich|m[äa]nner|homem|locutor|voix masculine", re.I)


def genero(v: dict) -> str | None:
    """Feminino/masculino: o que veio do VozLab; sem isso, deduzido do nome e da descrição (None = não informado)."""
    if v.get("genero"):
        return v["genero"]
    texto = f"{v.get('name') or ''} {v.get('alias') or ''} {v.get('description') or ''}"
    return "feminino" if _FEM.search(texto) else "masculino" if _MASC.search(texto) else None


def grupo(v: dict) -> str:
    """De onde a voz veio (docs/ORIGEM-VOZES.md): minha, pacote, fleurs, premium ou estudio."""
    if str(v.get("id") or "").startswith("pacote-"):
        return "pacote"
    if v.get("propria"):
        return "minha"
    desc = f"{v.get('description') or ''} {v.get('name') or ''}"
    return "fleurs" if "FLEURS" in desc else "premium" if "Premium" in desc else "estudio"


def perfis() -> list[dict]:
    """Lista curta (id, nome, idioma) no formato do /profiles do VozLab."""
    return [{"id": v["id"], "name": v["name"], "language": v.get("language")} for v in _todas()]


def voz(vid: str) -> dict | None:
    return next((v for v in _todas() if v["id"] == vid), None)


def amostra(vid: str) -> Path | None:
    v = voz(vid)
    if not v or not v.get("audio"):
        return None
    p = (AUDIO_DIR / v["audio"]).resolve()
    return p if AUDIO_DIR.resolve() in p.parents and p.is_file() else None


def favoritos() -> dict:
    return ler_json(CONFIG_DIR / "favoritos.json", {"versao": 1, "ids": []}) or {"versao": 1, "ids": []}


def marcar_favorito(vid: str, ligar: bool) -> dict:
    if not voz(vid):
        raise ValueError("Voz não encontrada na biblioteca.")
    with _trava:
        ids = set(favoritos().get("ids", []))
        ids.add(vid) if ligar else ids.discard(vid)
        dados = {"versao": 1, "ids": sorted(ids)}
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        gravar_json(CONFIG_DIR / "favoritos.json", dados)
    return dados


def catalogo() -> list[dict]:
    if not CATALOGO_DIR.is_dir():
        return []
    vozes = []
    for f in sorted(CATALOGO_DIR.iterdir()):
        if f.suffix.lower() in EXTENSOES:
            txt = f.with_suffix(".txt")
            vozes.append({"nome": f.stem, "arquivo": f.name,
                          "texto_referencia": txt.read_text(encoding="utf-8").strip() if txt.exists() else ""})
    return vozes


def caminho_catalogo(nome: str) -> Path | None:
    for f in CATALOGO_DIR.iterdir() if CATALOGO_DIR.is_dir() else []:
        if f.stem == nome and f.suffix.lower() in EXTENSOES:
            return f
    return None


# Pacote de vozes (.zip): áudios (wav, mp3, flac, ogg, m4a) e, ao lado de cada um, um .txt com o que é falado nele.
# Mesmo áudio = mesma voz (id pela impressão do áudio): importar de novo nunca duplica nem altera uma voz que já existe.
PACOTE_MAX = 300 * 1024 * 1024
AUDIO_MAX = 50 * 1024 * 1024
PACOTES_DIR = RAIZ / "cache" / "omnivoice_pacotes"


def _itens_pacote(arq: Path) -> list[dict]:
    import hashlib
    import zipfile
    from pathlib import PurePosixPath

    ja = {v["id"] for v in _todas()}
    try:
        z = zipfile.ZipFile(arq)
    except zipfile.BadZipFile as e:
        raise ValueError("Esse arquivo não é um .zip válido.") from e
    with z:
        nomes = set(z.namelist())
        if sum(i.file_size for i in z.infolist()) > 4 * PACOTE_MAX:  # zip que cresce demais ao abrir
            raise ValueError("O pacote fica grande demais depois de aberto.")
        out = []
        for n in sorted(nomes):
            p = PurePosixPath(n)
            if n.endswith("/") or p.suffix.lower() not in EXTENSOES or p.name.startswith(".") or "__MACOSX" in p.parts:
                continue
            if z.getinfo(n).file_size > AUDIO_MAX:
                out.append({"arquivo": n, "nome": p.stem, "estado": "invalida", "motivo": "áudio maior que 50 MB"})
                continue
            dados = z.read(n)
            vid = "pacote-" + hashlib.sha256(dados).hexdigest()[:16]
            txt = str(p.with_suffix(".txt"))
            out.append({"arquivo": n, "id": vid, "nome": p.stem, "mb": round(len(dados) / 1e6, 1),
                        "texto": z.read(txt).decode("utf-8", "replace").strip() if txt in nomes else "",
                        "estado": "ja_existe" if vid in ja else "nova"})
    return out


def previa_pacote(conteudo: bytes, nome: str) -> dict:
    """Guarda o .zip no cache e mostra o que entraria. Nada vai para a biblioteca aqui."""
    import hashlib

    if len(conteudo) > PACOTE_MAX:
        raise ValueError("Pacote grande demais (máximo 300 MB).")
    token = hashlib.sha256(conteudo).hexdigest()[:20]
    PACOTES_DIR.mkdir(parents=True, exist_ok=True)
    arq = PACOTES_DIR / f"{token}.zip"
    arq.write_bytes(conteudo)
    try:
        itens = _itens_pacote(arq)
    except ValueError:
        arq.unlink(missing_ok=True)  # pacote recusado não fica ocupando o cache
        raise
    return {"token": token, "nome": Path(nome).stem[:80], "vozes": itens, "novas": sum(i["estado"] == "nova" for i in itens)}


def importar_pacote(token: str, nome: str = "", idioma: str = "pt", autorizo: bool = False) -> dict:
    """Importa só as vozes novas do pacote da prévia. B04: só com a autorização marcada pelo usuário."""
    import tempfile
    import zipfile

    if autorizo is not True:
        raise ValueError("Confirme que você tem autorização de cada pessoa para usar essas vozes.")
    if not token.isalnum():
        raise ValueError("Pacote inválido.")
    arq = PACOTES_DIR / f"{token}.zip"
    if not arq.is_file():
        raise ValueError("O pacote não está mais no cache; escolha o arquivo de novo.")
    novas = [i for i in _itens_pacote(arq) if i["estado"] == "nova"]
    with zipfile.ZipFile(arq) as z, tempfile.TemporaryDirectory() as tmp:
        for i in novas:
            audio = Path(tmp) / f"a{Path(i['arquivo']).suffix.lower()}"
            audio.write_bytes(z.read(i["arquivo"]))
            registrar_propria(i["id"], i["nome"], audio, i["texto"], idioma or "pt",
                              descricao=f"Importada do pacote {nome or token}.")
    arq.unlink(missing_ok=True)
    log(f"  pacote de vozes: {len(novas)} voz(es) nova(s) na biblioteca")
    return {"importadas": len(novas)}


# vem com o programa (PROGRAMA): com a pasta de dados separada, RAIZ não tem o pacote e a importação dava 0 em silêncio
PRONTAS = PROGRAMA / "pacotes" / "vozes-prontas.zip"  # só na versão grátis (o montador põe): as 10 vozes, do conjunto FLEURS


def importar_prontas() -> int:
    """As vozes que vêm com a versão grátis entram na biblioteca (o instalador chama). Rodar de novo não duplica."""
    import zipfile

    if not PRONTAS.is_file():
        return 0
    p = previa_pacote(PRONTAS.read_bytes(), "Vozes prontas do PANDORA")
    n = importar_pacote(p["token"], p["nome"], "pt", autorizo=True)["importadas"]
    with zipfile.ZipFile(PRONTAS) as z:  # o gênero de cada voz (o .wav e o .txt não dizem): etiqueta e filtro da tela Voz
        generos = json.loads(z.read("generos.json")) if "generos.json" in z.namelist() else {}
    ids = {i["id"] for i in p["vozes"] if i.get("id")}
    with _trava:
        todas = _todas()
        for v in todas:
            if v["id"] in ids and not v.get("genero") and generos.get(v.get("name")):
                v["genero"] = generos[v["name"]]
        gravar_json(BIBLIOTECA, todas)
    garantir_padrao()
    return n


CONFIG = RAIZ / "config.json"


def garantir_padrao() -> str | None:
    """Sem nenhuma voz escolhida, a primeira da biblioteca (a que a tela Vozes lista primeiro) vira a padrão.
    Quem já tem voz escolhida não muda. Devolve o id da voz padrão, ou None se não há voz nenhuma."""
    if cfg().get("vozlab_perfil"):
        return cfg()["vozlab_perfil"]
    todas = _todas()
    if not todas:
        return None
    with trava_arquivo(CONFIG):  # ler-alterar-gravar sob trava, como o resto do projeto grava o config.json
        atual = ler_json(CONFIG, {}) or {}
        if not atual.get("vozlab_perfil"):
            atual["vozlab_perfil"] = todas[0]["id"]
            gravar_json(CONFIG, atual)
            log(f"  voz padrão definida (nenhuma estava escolhida): {todas[0].get('name')}")
    cfg.cache_clear()
    return atual["vozlab_perfil"]
