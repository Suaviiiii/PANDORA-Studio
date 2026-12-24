# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""De que país são os lugares do vídeo. "Época e lugar" é texto livre da IA ("Índia, atualidade", "Índia contemporânea", "Mumbai
nos dias de hoje"), e a cena de lugar só aceita a foto cuja fonte cita o lugar E o país. Sem o país reconhecido nenhuma foto
servia: o documentário saía só com animação e mapa, e o aviso dizia apenas "nenhum candidato aprovado" (relato de 22/12).
Quando o texto diz o país, ele vale para o vídeo inteiro; quando diz só a cidade ("Porto Alegre, 1941"), vale a cidade; quando
não diz nenhum dos dois ("Mundo, atualidade"), ou diz dois países, cada lugar vale com o país dele."""
from __future__ import annotations

import re
from collections import Counter

from ..util import log
from .paises import PARTES, PARTES_EM_INGLES, codigos, ingles, nomes, sem_homonimos

# o começo de "época e lugar" que não ajuda a achar um lugar: "Paris, Mundo" não é um endereço
NAO_E_LUGAR = re.compile(r"\b(mundo|mundial|global|planeta|varios|diversos|internacional|world|worldwide|europa|europe|asia|oceania|"
                         r"america latina|latin america|oriente medio|middle east)\b")
DO_LUGAR: dict[str, list[str]] = {}  # lugar -> nomes do país dele, no vídeo cujo texto não diz o país; refeito a cada mídia
CONHECIDO = 0.6  # do geocodificador, medido em 23/12: Luxor 0,60, Cartago 0,66, Roma 0,86; a Pompeia paulista 0,52, a Troia italiana 0,50
QUASE_TODOS = 0.75  # fração dos planos com lugar que põe o vídeo inteiro num país só, quando o texto não o diz


def _como_escrito(epoca: str, nome: str) -> str:
    """O nome do país como o vídeo o escreveu ("brasil" da tabela → "Brasil" do texto): é ele que vai na tela."""
    from .julgamento import _plano
    plano = _plano(epoca)
    m = re.search(rf"\b{re.escape(_plano(nome))}\b", plano) if len(plano) == len(epoca) else None
    return epoca[m.start():m.end()] if m else nome.title()


def _do_texto(epoca: str) -> list[str]:
    """O país escrito em "época e lugar", pela tabela: não depende da internet."""
    from .julgamento import _plano
    achou = codigos(_plano(epoca))
    if len(achou) != 1:
        return []
    escrito = next((n for n in nomes(achou[0]) if re.search(rf"\b{n}\b", _plano(epoca))), "")
    if not escrito:  # "Novo México": o texto não escreve os EUA; cada lugar vale com o país dele
        return []
    return [ingles(achou[0]).title(), _como_escrito(epoca, escrito)]


def _com_a_tabela(achados: list[str]) -> list[str]:
    """Os outros nomes do mesmo país entram no meio ("Scotland" num vídeo do Reino Unido): o 1.º continua o inglês (vai na
    busca) e o último, o que o vídeo escreveu (vai na tela). A sigla fica de fora: "usa" está dentro de "thousand".
    O vídeo de um pedaço do país ("Escócia, 1900") busca por ele ("Scotland"), e os outros pedaços (a Inglaterra) não servem."""
    from .julgamento import _plano
    if parte := _plano(achados[-1]) in PARTES or _plano(achados[-1]) in PARTES_EM_INGLES:
        achados = [em_ingles(achados[-1]), *achados]
    ja = {_plano(n) for n in achados}
    outros = [n for k in codigos(" | ".join(ja)) for n in nomes(k) if n not in ja and len(n) > 3 and n not in (PARTES if parte else ("monterrey",))]
    return [*dict.fromkeys([achados[0], *achados[1:-1], *outros]), achados[-1]] if len(achados) > 1 or outros else achados


def _da_cidade(epoca: str) -> list[str]:
    """[a cidade em inglês, como o vídeo escreveu] quando o texto começa por uma cidade, um estado ou um bairro. É ela que
    desempata: só com o país, o "Mercado Público" de um vídeo de Porto Alegre aceitava a foto do de Florianópolis."""
    from . import satelite
    from .julgamento import _plano
    t = "".join(do_comeco(epoca))
    achada = satelite.cidade(t) if t and not codigos(_plano(t)) else ""
    return list(dict.fromkeys([achada, t])) if achada else []


def reconhecer(epoca: str) -> list[str]:
    """Os nomes do país que "época e lugar" diz (o inglês primeiro, o da tela por último): o trecho que o geocodificador
    reconhece ou, sem ele, o país escrito no texto. Sem país, os da cidade ("Londres, 1888"). [] se não diz nenhum dos dois ou
    diz mais de um país. Só do texto: o bloco 2 não herda o palpite do bloco 1."""
    from . import satelite
    citados: list = []
    try:
        citados = satelite.paises_citados(epoca)
        achados = citados[0] if len(citados) == 1 else [] if citados else _do_texto(epoca) or _da_cidade(epoca)
    except Exception as e:  # noqa: BLE001  geocodificador fora do ar: a tabela não usa a internet
        log(f"  país de '{epoca[:60]}' não conferido no geocodificador ({type(e).__name__}: {str(e)[:80]})")
        achados = _do_texto(epoca)
    if not achados:
        log(f"  '{epoca[:60]}' {'cita mais de um país' if citados else 'não diz um país'}: cada lugar vale com o país dele")
    return _com_a_tabela(achados) if achados else []


def _onde_fica(lugar: str, cenas: list[dict]) -> list[str]:
    """[o país do lugar em inglês] (com o próprio lugar junto, quando ele é um país) ou []. Primeiro o país que o lugar e as
    buscas dele em inglês citam ("Pompeii ruins Italy"), se o mapa confirma que o lugar existe lá; depois, o mapa sozinho, só
    para lugar bem conhecido: a "Pompeia" que ele devolve sem ajuda é a de São Paulo."""
    from . import satelite
    from .julgamento import _plano
    buscas = {str(b) for c in cenas if str(c.get("lugar") or "").strip() == lugar for b in c.get("busca") or []}
    citam = Counter(k for t in [lugar, *buscas] for k in codigos(_plano(t)))
    for k, _ in citam.most_common(3):
        if (achado := satelite.onde_fica(lugar, ingles(k).title())) and k in codigos(_plano(achado[0])):
            return [achado[0]]
    achado = satelite.onde_fica(lugar)
    if not achado or (achado[2] < CONHECIDO and not set(codigos(_plano(achado[0]))) & set(citam)):
        return []
    return list(dict.fromkeys([achado[0], *([lugar] if achado[1] == "country" else [])]))


def cada_lugar(cenas: list[dict]) -> None:
    """Texto que não diz o país: o país de cada lugar das cenas. Antes a foto de Paris caía por citar a França, que não é "Mundo".
    Refeito a cada mídia: a Córdoba da Argentina de um bloco não vale para a da Espanha do outro (o disco guarda as consultas)."""
    from . import geografia, satelite
    DO_LUGAR.clear()
    for c in cenas:
        lugar, epoca = str(c.get("lugar") or "").strip(), str(c.get("epoca") or "")
        if not lugar or not epoca or lugar in DO_LUGAR or geografia._PAISES.get(epoca):
            continue
        try:
            achados = _onde_fica(lugar, cenas)
        except Exception as e:  # noqa: BLE001  sem resposta: o lugar segue com a regra antiga, e o próximo bloco pergunta de novo
            if not satelite.geo_fora():
                log(f"  país de '{lugar}' não conferido ({type(e).__name__}: {str(e)[:80]})")
            continue
        DO_LUGAR[lugar] = _com_a_tabela(achados) if achados else []


def do_comeco(epoca: str) -> list[str]:
    """[o começo de "época e lugar", sem a época] quando ele pode ser um lugar ("Paris, 1920", "Mumbai nos dias de hoje").
    "Atualidade" e "Mundo" não são: a foto teria de citar essas palavras, e nenhuma cita."""
    from . import satelite
    from .julgamento import _plano
    trechos = (satelite.EPOCA_COLADA.sub("", x.strip()) for x in epoca.split(","))
    t = next((x for x in trechos if x and not any(ch.isdigit() for ch in x)), "")
    return [t] if t and not satelite.so_epoca(t) and not NAO_E_LUGAR.search(_plano(t)) else []


def _dos_lugares(cenas: list[dict]) -> Counter | None:
    """Quantos planos com lugar há em cada país, no vídeo cujo texto não diz o país. None: o texto diz (ou, com os lugares
    todos desconhecidos, começa por um nome que pode ser o do país)."""
    from . import geografia
    com = [c for c in cenas if str(c.get("lugar") or "").strip()]
    if not com or any(geografia._PAISES.get(str(c.get("epoca") or "")) for c in com):
        return None
    conta = Counter(n[0] for c in com if (n := DO_LUGAR.get(str(c["lugar"]).strip())))
    return None if not conta and do_comeco(str(com[0].get("epoca") or "")) else conta


def do_mundo(cenas: list[dict]) -> bool:
    """Vídeo sem um país só: o texto não diz o país e os lugares são de vários, ou de nenhum conhecido. A cena sem lugar não
    pode herdar a região: a abertura de um vídeo sobre Paris, Roma e Lima virava "France"."""
    conta, com = _dos_lugares(cenas), sum(1 for c in cenas if str(c.get("lugar") or "").strip())
    return conta is not None and (not conta or conta.most_common(1)[0][1] < QUASE_TODOS * com)  # o lugar desconhecido também conta


def de_fora(cenas: list[dict]) -> set[str]:
    """Os lugares de outro país, no vídeo quase todo de um só: a região da Londres citada 2 vezes não é a de um vídeo da França."""
    conta = _dos_lugares(cenas)
    return {lugar for lugar, n in DO_LUGAR.items() if n and n[0] != conta.most_common(1)[0][0]} if conta else set()


def regiao_do_video(regiao: str, cenas: list[dict]) -> str:
    """A região que a cena sem lugar herda ("" no vídeo do mundo): a que mais aparece ou o país de quase todos os lugares, nunca
    o do 1.º lugar citado. Ela fica com o país deles."""
    from . import geografia
    if do_mundo(cenas):
        return ""
    if conta := _dos_lugares(cenas):
        pais = conta.most_common(1)[0][0]
        regiao = geografia._REGIAO_DO_VIDEO[0] or pais
        if not DO_LUGAR.get(regiao):
            DO_LUGAR[regiao] = max((n for n in DO_LUGAR.values() if n and n[0] == pais), key=len)
    return regiao


def reconhecidos(cena: dict) -> list[str]:
    """Os nomes do país da cena: o do vídeo ou, no texto que não diz o país, o do lugar dela. [] se nenhum foi reconhecido."""
    from . import geografia
    return geografia._PAISES.get(str(cena.get("epoca") or "")) or DO_LUGAR.get(str(cena.get("lugar") or "").strip()) or []


def so_do_lugar(cena: dict) -> bool:
    """O país veio do lugar, e não do texto do vídeo? Aí só se sabe o nome em inglês dele."""
    from . import geografia
    return not geografia._PAISES.get(str(cena.get("epoca") or "")) and bool(reconhecidos(cena))


def citado(cena: dict, fonte: str) -> bool:
    """A fonte (já sem acento e em minúsculas) cita o país da cena? A sigla vale só como palavra inteira ("usa" não é "thousand").
    O começo do texto do vídeo também serve quando o país veio só do lugar ("Vale do Silício, 1970")."""
    from . import geografia
    from .julgamento import _plano
    valem = [*geografia._paises(cena), *(do_comeco(str(cena.get("epoca") or "")) if so_do_lugar(cena) else [])]
    planos, fonte = [n for n in map(_plano, valem) if n], sem_homonimos(fonte)
    return any(re.search(rf"\b{re.escape(n)}\b", fonte) if len(n) <= 3 and n.isascii() else n in fonte for n in planos)


def nomes_do_pais(cena: dict) -> list[str]:
    """Os nomes que são do país INTEIRO. O Texas prova que a foto é dos EUA, mas a cena do Texas não aceita a da Califórnia."""
    from .julgamento import _plano
    return [n for n in reconhecidos(cena) if _plano(n) not in PARTES]


def e_o_pais(lugar, cena: dict) -> bool:
    """O lugar da cena é o próprio país do vídeo?"""
    from .julgamento import _plano
    return _plano(lugar) in map(_plano, nomes_do_pais(cena))


def nomes_do_lugar(lugar: str, cena: dict) -> list[str]:
    """Como o lugar da cena pode estar escrito na fonte. Quando ele é o próprio país do vídeo, valem todos os nomes do país: a
    direção escreve "Itália" e o banco, "Italy", e o vídeo sobre um país inteiro não aceitava foto nenhuma."""
    return list(dict.fromkeys([lugar, em_ingles(lugar), *(nomes_do_pais(cena) if e_o_pais(lugar, cena) else [])]))


def em_ingles(lugar: str) -> str:
    """A Inglaterra, a Escócia e Gales são um pedaço do Reino Unido e os bancos escrevem "England"; os outros ficam como estão."""
    from .julgamento import _plano
    return PARTES_EM_INGLES.get(_plano(lugar), lugar)
