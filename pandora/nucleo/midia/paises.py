# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""O país escrito na etiqueta de uma foto ou vídeo de banco (tabela usada pela conferência de lugar em geografia.py)."""
from __future__ import annotations

import re
import unicodedata

# o país escrito na fonte (inglês, espanhol, português e a forma de lá), pelo código que a Commons dá à coordenada.
# Fora ficam as palavras de duplo sentido: "india" (nome de lugar que a contém), "peru" e "cuba" (ave e tina em português),
# "china", "turkey", "georgia", "jersey", e os gentílicos ("Spanish colonial" é de uma cidade colonial)
PAISES_NA_FONTE = {
    "uy": ("uruguay", "uruguai"), "ar": ("argentina",), "br": ("brazil", "brasil"), "cl": ("chile",), "py": ("paraguay", "paraguai"),
    "bo": ("bolivia",), "co": ("colombia",), "ve": ("venezuela",), "ec": ("ecuador", "equador"), "mx": ("mexico", "monterrey"),
    # o estado americano sem o país no rótulo do banco também conta
    "us": ("usa", "united states", "estados unidos", "eeuu", "hawaii", "california", "alaska", "texas", "utah", "arizona"),
    "ca": ("canada",), "es": ("spain", "espana", "espanha"),
    "pt": ("portugal",), "fr": ("france", "francia", "franca"), "it": ("italy", "italia"), "de": ("germany", "alemania", "alemanha", "deutschland"),
    "gb": ("united kingdom", "england", "scotland", "wales", "inglaterra", "escocia", "reino unido"), "ie": ("ireland", "irlanda"),
    "nl": ("netherlands", "holanda", "holland"), "ch": ("switzerland", "suiza"),  # sem "suica": "Suíça brasileira" é apelido de cidade daqui
 "at": ("austria",), "pl": ("poland", "polska", "polonia", "polsce"),
    "cz": ("czech republic", "czechia"), "sk": ("slovakia", "eslovaquia"), "ru": ("russia", "rusia"), "ua": ("ukraine", "ucrania"),  # sem o gentílico: "Ukrainian church" é de uma cidade brasileira
    "jp": ("japan", "japon", "japao"), "au": ("australia",), "nz": ("new zealand",), "za": ("south africa", "sudafrica"),
    # 03/12: os destinos mais comuns de drone e praia nos bancos, que passavam por não estarem na lista
    "th": ("thailand", "tailandia"), "gr": ("greece", "grecia"), "id": ("indonesia",), "hr": ("croatia", "croacia"),
    "no": ("norway", "noruega"), "is": ("iceland", "islandia"), "mv": ("maldives", "maldivas"), "vn": ("vietnam",),
    "ph": ("philippines", "filipinas"), "se": ("sweden", "suecia"), "dk": ("denmark", "dinamarca"), "fi": ("finland", "finlandia"),
    "be": ("belgium", "belgica"), "hu": ("hungary", "hungria"), "ro": ("romania",), "bg": ("bulgaria",), "eg": ("egypt", "egito", "egipto"),
    "ma": ("morocco", "marrocos", "marruecos"), "ke": ("kenya",), "tz": ("tanzania",), "np": ("nepal",), "lk": ("sri lanka",),
    "my": ("malaysia", "malasia"), "sg": ("singapore", "singapura"), "kr": ("south korea", "korea", "coreia"),
    # 04/12 (vídeo brasileiro com arrozal e pasto de outros países): mais destinos de drone dos bancos
    "bd": ("bangladesh",), "mn": ("mongolia",), "pk": ("pakistan", "paquistao"), "kh": ("cambodia", "camboja"), "mm": ("myanmar",),
    "uz": ("uzbekistan",), "kz": ("kazakhstan", "cazaquistao"), "gh": ("ghana",), "ng": ("nigeria",), "et": ("ethiopia", "etiopia"),
    "ug": ("uganda",), "gt": ("guatemala",),  # a Costa Rica fica de fora: é também uma cidade brasileira
}


# Os de duplo sentido que ficam de fora lá em cima, mas no texto DO VÍDEO ("época e lugar") só podem ser o país. Nunca valem
# para a etiqueta de uma foto. A Geórgia e Jersey seguem de fora: são também estados americanos.
SO_NO_TEXTO = {"in": ("india",), "pe": ("peru",), "cu": ("cuba",), "cn": ("china",), "tr": ("turkey", "turquia")}
NO_TEXTO = {**PAISES_NA_FONTE, **SO_NO_TEXTO}
# os nomes da tabela que são um pedaço do país: provam de que país a foto é, mas não valem pelo país inteiro
PARTES = frozenset("hawaii california alaska texas utah arizona monterrey england scotland wales inglaterra escocia".split())
PARTES_EM_INGLES = {"inglaterra": "England", "escocia": "Scotland", "pais de gales": "Wales", "gales": "Wales"}
# o lugar que leva o nome de outro país: "New England" fica nos EUA e "New South Wales", na Austrália
HOMONIMOS = ((re.compile(r"\b(?:new[ -]+(?:england|mexico)|nova inglaterra|novo mexico|nuevo mexico|little italy)\b"), "united states"),
             (re.compile(r"\bnew[ -]+south[ -]+wales\b"), "australia"))


def sem_homonimos(texto: str) -> str:
    """O texto (sem acento e em minúsculas) com o país certo no lugar do nome que engana."""
    for padrao, pais in HOMONIMOS:
        texto = padrao.sub(pais, texto)
    return texto


def nomes(codigo: str) -> tuple[str, ...]:
    """Os nomes do país deste código (o inglês primeiro); () se ele não está na tabela."""
    return NO_TEXTO.get(codigo, ())


def ingles(codigo: str) -> str:
    """O nome do país em inglês, que é como os bancos o escrevem (por extenso: "united states", não "usa")."""
    return next((n for n in nomes(codigo) if len(n) > 3), "")


def codigos(texto: str) -> list[str]:
    """Os países citados num texto já sem acento e em minúsculas, na ordem em que aparecem nele."""
    texto = sem_homonimos(texto)
    onde = {k: m.start() for k, ns in NO_TEXTO.items() if (m := re.search(rf"\b({'|'.join(ns)})\b", texto))}
    return sorted(onde, key=onde.get)


# como a fala diz o país que a etiqueta do banco escreve de outro jeito (notícia entre países, 18/12)
NA_FALA = {"us": ("eua", "norte americano", "norte americana", "norte americanos", "americano", "americana", "americanos",
                  "americanas", "washington", "casa branca", "white house")}
# shortcut: "franca" (França) também é a "zona franca"; o mínimo de 3 planos e 15% segura a citação de passagem
FALA_MIN, FALA_FRACAO = 3, 0.15  # planos de outro país para o vídeo ser de vários países


def citados(texto: str) -> set[str]:
    """Os países (código da tabela) que um texto cita, pelo nome do banco ou como a fala diz."""
    t = re.sub(r"\b[Uu]sa\b", " ", str(texto or ""))  # o verbo ("quem usa o ônibus"); o país vem em maiúsculas, USA
    t = unicodedata.normalize("NFKD", t.lower()).encode("ascii", "ignore").decode()
    t = " " + re.sub(r"\b(sul|latino|centro|ibero|afro) american[oa]s?\b", " ", " ".join(re.findall(r"[a-z]+", t))) + " "
    return {k for k, ns in PAISES_NA_FONTE.items() for n in (*ns, *NA_FALA.get(k, ())) if f" {n} " in t}


def varios_paises(cenas: list[dict]) -> list[dict]:
    """Notícia entre países: os planos de mídia que são de um país que não é o do vídeo ("época e lugar"), quando eles são
    3 ou mais e 15% do total; senão, lista vazia. O plano é de outro país quando o lugar ou a busca dele o cita, ou quando
    só a fala cita e ele não tem lugar próprio: a cidade daqui comparada com outro país continua daqui. Sem isso, num vídeo
    de usuário (16/12) a fala da ordem assinada nos EUA herdou o país do vídeo, a foto de lá foi barrada e saiu uma igreja
    da capital daqui."""
    midia = [c for c in cenas if c.get("tipo") in ("estoque", "ia")]
    trechos = str(midia[0].get("epoca") or "").split(",") if midia else []
    proprio = next((c for t in reversed(trechos) if (c := citados(t))), set())  # "País, 2025" ou "Cidade, Estado, País, 2025"
    if not proprio:
        return []

    def de_fora(c):
        onde = c.get("lugar") or c.get("lugar_da_fala") or ""
        return citados(f"{onde} | {' | '.join(map(str, c.get('busca') or []))}") - proprio or (not c.get("lugar") and citados(c.get("fala")) - proprio)
    fora = [c for c in midia if de_fora(c)]
    return fora if len(fora) >= max(FALA_MIN, FALA_FRACAO * len(midia)) else []
