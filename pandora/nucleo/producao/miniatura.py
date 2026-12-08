# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Etapa MINIATURA: UMA capa (imagem + texto legível em tamanho pequeno), composta na GPU, por último, com o vídeo já
montado (regra do Suavi, 14/11; antes eram 3 propostas em paralelo com a produção).

Tela 24: funciona com o vídeo (usa o roteiro) ou sozinha (título e briefing da tela). A base pode ser
imagem gerada (Pollinations) ou uma imagem sua importada (miniatura/propria.*), reaproveitada nas 3 variações.
"""
from __future__ import annotations

from urllib.parse import unquote

from ..cerebro import guia
from ..estilos import estilo
from ..llm import perguntar
from ..midia.geracao import gerar_ia
from .. import idioma_tela
from .render import fontes_do
from ..util import gravar_json, ler_json, log, rodar_gpu, sha, sha_arquivo

# a ficha vem antes da imagem: a capa mostra o assunto que o título promete, no lugar ou na pessoa que ele diz (26/11)
FICHA = {"type": "object", "properties": {
    "objeto": {"type": "string", "description": "o assunto que a imagem tem de mostrar, como o título promete (coisa, lugar ou pessoa)"},
    "lugar": {"type": "string", "description": "onde é, como o título diz (vazio se o título não diz lugar)"},
    "sinais": {"type": "array", "items": {"type": "string"}, "minItems": 3, "maxItems": 3,
               "description": "3 coisas que se veem na imagem e provam que é esse assunto (e esse lugar)"},
    "numero": {"type": "string", "description": "o número do título, igual, redondo (vazio se não há)"}},
    "required": ["objeto", "lugar", "sinais", "numero"]}
# a lista de conferência que o código não confere: a IA responde sim (true) ou não (false); um "não" = o texto é refeito uma vez
PERGUNTAS = {"segue_o_modelo": "o texto segue o modelo de capa do canal do pedido (sem modelo no pedido: true)",
             "nao_contradiz": "o texto não contradiz o título",
             "numero_do_titulo": "o número da capa é o mesmo do título (ou a capa não tem número)"}
S = {"type": "object", "properties": {"propostas": {"type": "array", "minItems": 1, "maxItems": 1, "items": {
    "type": "object", "properties": {"ficha": FICHA,
                                     "texto": {"type": "string", "description": "nos limites de linhas e palavras do pedido, MAIÚSCULAS: linhas separadas por |; "
    "! no começo = faixa vermelha; * antes de uma palavra = ela em vermelho; "
    "+ no começo = linha amarela; linha extra opcional $>NÚMERO (amarelo grande, com seta para o herói se o canal usa seta)"},
                                     "prompt_ia": {"type": "string"}, "ideia": {"type": "string"},
                                     "conferencia": {"type": "object", "properties": {k: {"type": "boolean", "description": q} for k, q in PERGUNTAS.items()},
                                                     "required": list(PERGUNTAS)}},
    "required": ["ficha", "texto", "prompt_ia", "ideia", "conferencia"]}}}, "required": ["propostas"]}


CAUSAS = (  # beta F04: cada causa conhecida da capa não sair vira o que faltou e o que fazer
    (("desligado",), "o gerador de imagem está desligado: ligue um em Conexões ou importe uma imagem sua na tela Miniatura"),
    (("sem login", "verificação", "robô"), "o ChatGPT ou o Flow pediu login: entre na sua conta pelo navegador do PANDORA (Conexões)"),
    (("out of memory", "memória da placa"), "a placa de vídeo ficou sem memória: feche jogos e programas pesados e tente de novo"),
    (("pollinations", "internet", "http", "conex", "connection", "timed out", "tempo esgotado"),
     "o gerador da internet não respondeu: confira a internet e tente de novo mais tarde"),
    (("externo", "ninguém está lendo", "não chegou"),
     "o gerador externo não respondeu: abra a extensão do navegador e deixe a página do gerador aberta, depois tente de novo"),
    (("miniatura_gpu.py",), "a placa de vídeo falhou ao escrever o texto na capa"),
    (("sem imagem de base",), "o vídeo não tem foto que sirva para a capa: importe uma imagem sua na tela Miniatura"),
    (("passou na ficha",),"nenhuma imagem mostrou o objeto e o lugar do título: gere a capa de novo ou importe uma imagem sua na tela Miniatura"),
)


def motivo_claro(erro: str) -> str:
    e = str(erro).lower()
    dicas = [d for chaves, d in CAUSAS if any(k in e for k in chaves)]
    return "; ".join(dict.fromkeys(dicas)) or "causa não reconhecida"


# regras de TODA capa (o guia guias/producao/miniatura.md vai inteiro no pedido); o que vale para um canal vem do modelo
# dele (pandora/miniatura_modelo.py). 26/11: um texto contradizia o título e outro trazia um número que não era o dele
UNIVERSAIS = ("a imagem mostra o assunto que o título promete, no lugar ou na pessoa que o título diz; o texto nunca contradiz o "
              "título; se a capa tem número, é um número que está no título, igual e redondo; nada no canto de baixo à direita "
              "(lá fica a duração do vídeo); texto legível em tela pequena; não repita a capa anterior do canal.")
SUFIXO_IA = ", bright sunny day, blue sky, the main subject whole on the right third, clean open space on the left, no people"
SUFIXO_MODELO = ", the main subject whole and sharp on one third, clean open space on the other side for the text"  # luz e cor: o modelo
# o gerador lê só o começo do prompt e não entende negação: na capa de 03/12 o prompt tinha o dobro
# disso e a negação ("neither X nor Y") virou o próprio X. O que fica de fora já vai nos sufixos, depois deste texto
PROMPT_CURTO = ("O prompt tem até 35 palavras, com o essencial nas primeiras 20, e descreve só o que se VÊ, em frases "
                "afirmativas: nada de 'no', 'not', 'without', 'neither' nem do que deve ficar de fora (o sistema só "
                "acrescenta depois 'sem pessoas' e 'sem texto'); o que nunca entra vira o contrário positivo (em vez de 'not a poor house', "
                "'a whitewashed, well kept house').")


def texto_do_modelo(lim: dict) -> str:
    """Os limites do texto (do modelo do canal ou os padrões) em palavras para o pedido."""
    return (f"no máximo {lim['linhas']} linhas e {lim['palavras']} palavras ENORMES em MAIÚSCULAS, com UMA palavra ou linha de "
            "destaque em vermelho (*) ou numa faixa vermelha (!); "
            + ("quando o título tem número, 1 linha $> com ele: um só, o MESMO do título, redondo." if lim["preco"]
               else "sem linha de número ($>): o canal não usa."))


def aviso_sem_modelo(p, canal: str) -> None:
    como = (f'python -m pandora miniatura-modelo --canal "{canal}" --referencia <link do canal de referência>' if canal
            else "dê um canal ao projeto e modele as capas dele (python -m pandora miniatura-modelo)")
    p.aviso("MINIATURA_SEM_MODELO", ("o canal '" + canal + "' ainda não tem modelo de capa" if canal else "o projeto não tem canal")
            + f": a capa saiu só com as regras gerais. Para modelar: {como}")


def _de_lugar(p) -> bool:
    """Vídeo de lugar (ou canal de tema): a capa é imagem gerada pela ficha; dentro do vídeo, só imagem real."""
    from ..midia.geografia import lugar_do_video, so_vistas
    return lugar_do_video(ler_json(p.caminho("direcao", "cenas.json")) or []) is not None or so_vistas(p.entrada)


S_BASE = {"type": "object", "properties": {
    "mostra_o_objeto": {"type": "boolean"},
    "sinais_vistos": {"type": "array", "items": {"type": "string"}, "description": "quais dos SINAIS da ficha aparecem"},
    "um_heroi_ao_sol": {"type": "boolean", "description": "um herói só, inteiro, legível em tela pequena"},
    "sem_proibidos": {"type": "boolean", "description": "sem o que a lista NUNCA do pedido proíbe, sem logotipo, marca d'água nem texto"},
    "caixa_do_heroi": {"type": "array", "items": {"type": "number"}, "description": "[x0, y0, x1, y1] de 0 a 1: o herói, alvo da seta"},
    "problema": {"type": "string", "description": "o que falta, em uma frase, para corrigir o prompt"}},
    "required": ["mostra_o_objeto", "sinais_vistos", "um_heroi_ao_sol", "sem_proibidos", "caixa_do_heroi", "problema"]}


def conferir_base(p, base, ficha: dict, lim: dict | None = None) -> tuple:
    """(passou?, caixa do herói, motivo) da imagem de base contra a ficha: o objeto com 2 dos 3 sinais. passou None = sem
    conferência (juiz visual desligado, sem ficha ou IA sem olhos): a base segue, com aviso e sem seta.
    `lim`: o modelo do canal diz se pode ter rosto e o que nunca entra."""
    from ..config import cfg
    if not ficha.get("objeto") or not cfg().get("juiz_visual"):
        return None, None, ""
    lim = lim or {}
    nunca = list(lim.get("evitar") or []) + ([] if lim.get("rosto") else ["pessoas"])
    try:
        r = perguntar(f"Confira a imagem (i=0), base da capa de um vídeo, contra a FICHA.\nOBJETO: {ficha['objeto']}\n"
                      f"LUGAR: {ficha.get('lugar', '')}\nSINAIS: {'; '.join(ficha.get('sinais') or [])}\n"
                      + (f"NUNCA: {'; '.join(nunca)}\n" if nunca else "") +
                      "Responda com honestidade: a imagem mostra o OBJETO (não outra coisa)? Quais SINAIS se veem? "
                      "Dê a caixa do herói para a seta.", S_BASE, imagens=[base], projeto=p,
                      etapa="miniatura.base", timeout=300)
    except Exception as e:  # noqa: BLE001  sem IA que olhe imagem: segue sem a conferência, visível
        p.aviso("MINIATURA_SEM_CONFERENCIA", f"a imagem da capa ficou sem a conferência da ficha: {str(e)[:150]}")
        return None, None, ""
    if not isinstance(r, dict) or "mostra_o_objeto" not in r:
        return None, None, ""
    falhas = [m for ok, m in ((r["mostra_o_objeto"], f"não mostra {ficha['objeto']}"),
                              (len(r.get("sinais_vistos") or []) >= 2, "menos de 2 sinais do lugar"),
                              (r.get("um_heroi_ao_sol", True), "sem um herói inteiro e legível"),
                              (r.get("sem_proibidos", True), f"tem o que nunca entra ({'; '.join(nunca) or 'logotipo ou texto'})")) if not ok]
    if falhas and r.get("problema"):
        falhas.append(str(r["problema"])[:160])
    c = r.get("caixa_do_heroi") or []
    caixa = c if len(c) == 4 and 0 <= c[0] < c[2] <= 1 and 0 <= c[1] < c[3] <= 1 else None
    return not falhas, caixa, "; ".join(falhas)


def _extras(evitar: str, alvo) -> list:
    """Argumentos a mais do miniatura_gpu: regiões a não cobrir e, depois, o alvo da seta (o herói conferido)."""
    import json
    return [evitar or "[]", json.dumps(alvo)] if alvo else ([evitar] if evitar else [])


def escolher_base(p, i: int, prop: dict, fila: list, est: dict, lim: dict | None = None) -> tuple:
    """(base, regiões a evitar, alvo da seta): a primeira da fila que passa na ficha. Item da fila: (arquivo ou None =
    gerar, evitar, conferir?). Nenhuma passou: erro (a capa vira pendência), nunca outra imagem qualquer.
    `lim`: limites do modelo do canal (None = sem modelo: o sufixo de antes)."""
    ficha, motivos, gerar_ok, reprovadas, de_fora = prop.get("ficha") or {}, [], True, False, False
    sufixo = SUFIXO_IA if lim is None else SUFIXO_MODELO + ("" if lim.get("rosto") else ", no people")
    for k, (base, evitar, conferir) in enumerate(fila):
        feita_por = ""
        if base is None:
            if not gerar_ok:
                continue
            base = p.caminho("miniatura", f"base{i}.jpg")
            # a correção do juiz (em português) só acompanha a 2.ª tentativa quando o gerador é de fora (lê texto longo)
            fix = f". IMPORTANT FIX: {motivos[-1]}" if motivos and de_fora else ""
            try:
                info = gerar_ia((prop.get("prompt_ia") or "") + fix + sufixo, est["prompt_ia"], base, 1000 + i + 100 * k, importante=True)
                de_fora = isinstance(info, dict)
                feita_por = info.get("provedor") if isinstance(info, dict) else ""
            except Exception as e:  # noqa: BLE001  gerador fora: a foto do vídeo (se houver) ainda pode passar
                motivos.append(f"gerador: {str(e)[:300]}")
                gerar_ok = False
                continue
        if not conferir:
            return base, evitar, None
        ok, caixa, motivo = conferir_base(p, base, ficha, lim)
        if ok is not False:
            if feita_por:  # 04/12: o registro não dizia se a capa veio do Flow ou do gerador do PC
                log(f"  miniatura {i}: base feita pelo gerador {feita_por}")
            return base, evitar, caixa
        log(f"  miniatura {i}: base reprovada pela ficha ({motivo[:100]})")
        motivos.append(motivo)
        reprovadas = True
    if not reprovadas:  # nada foi conferido: o motivo é o do gerador
        raise RuntimeError("; ".join(motivos) or "sem imagem de base")
    raise RuntimeError(f"nenhuma imagem passou na ficha ({ficha.get('objeto', '?')} em {ficha.get('lugar', '?')}): "
                       + "; ".join(motivos))


def texto_da_capa(p) -> str:
    """O texto da capa escrito pelo usuário no projeto (vazio = a IA escolhe)."""
    return str(p.entrada.get("texto_capa") or (p.entrada.get("miniatura_cfg") or {}).get("texto") or "").strip()


def _fonte(p) -> str:
    return idioma_tela.fonte_capa(idioma_tela.do_projeto(p)) or fontes_do(p)["titulo"]


def imagem_propria(p):
    return next((f for f in sorted(p.pasta.joinpath("miniatura").glob("propria.*"))), None) if p.pasta.joinpath("miniatura").exists() else None


BANCOS = ("pixabay", "pexels", "unsplash")  # foto de banco é genérica: na capa só se o vídeo não tem outra


def _palavras(t: str) -> set[str]:
    """Palavras de comparação: 5 primeiras letras sem acento das de 3+ letras ("dom"); em japonês/chinês, pares de caracteres."""
    import re
    import unicodedata
    t = "".join(ch for ch in unicodedata.normalize("NFKD", str(t).lower()) if not unicodedata.combining(ch))
    out = {w[:5] for w in re.findall(r"[^\W\d_]{3,}", re.sub(r"[⺀-￯]+", " ", t))}
    for run in re.findall(r"[⺀-￯]+", t):
        out |= {run[i:i + 2] for i in range(len(run) - 1)}
    return out


def casa_com_a_capa(texto: str, fala: str, idioma: str) -> int:
    """Quanto a fala de uma cena fala do que a capa diz: o número da capa dito na cena vale 3, cada palavra 1."""
    from .. import numeros
    limpo = texto.replace("|", " ").replace("$>", " ").translate(str.maketrans("", "", "!*+$"))
    nums = {v for v, *_ in numeros.valores(limpo, idioma) if v >= 10}
    ditos = {v for v, *_ in numeros.valores(fala, idioma)}
    return 3 * len(nums & ditos) + len(_palavras(limpo) & _palavras(fala))


def foto_do_video(p, texto: str = ""):
    """Material próprio sem imagem importada: a foto real do próprio vídeo que mostra o que o texto da capa diz (a cena
    cuja fala diz o número e as palavras da capa), e entre as que empatam a do juiz 'certo', qualidade 'boa', fora dos
    bancos genéricos. 18/11: 'propria' sem imagem deixava a capa pendente; depois uma capa saiu com foto de banco que
    não tinha a ver com o número do texto, e outra com uma igreja para o texto de uma casa."""
    def nota(c):
        j = c.get("juiz") or {}
        return j.get("encaixe") == "certo", j.get("qualidade") == "boa"
    fotos = [c for c in ler_json(p.caminho("midia", "midia.json")) or [] if c.get("meio") == "foto" and c.get("arquivo")
             and (c.get("juiz") or {}).get("encaixe") != "errado" and not (c.get("juiz") or {}).get("problemas")
             and p.pasta.joinpath(str(c["arquivo"]).replace("\\", "/")).is_file()]
    falas = {c["n"]: " ".join(str(c.get(k) or "") for k in ("fala", "lugar")) for c in ler_json(p.caminho("direcao", "cenas.json")) or []}
    idioma = idioma_tela.do_projeto(p) if texto else ""
    def ordem(c):
        n = c.get("n", -1)
        # a própria cena vale o dobro; a vizinha conta porque o número às vezes é dito logo antes ou depois da foto
        # o nome do arquivo diz o que a foto mostra: "<lugar> Casa em estilo…" é a casa; "Igreja…" (a da fala do
        # preço) é igreja e não ganha nada por ele
        f = c.get("fonte") or {}
        nome = unquote(str(f.get("titulo") or f.get("pagina") or "").rsplit("/", 1)[-1].split(":", 1)[-1]).replace("_", " ")
        casa = (2 * casa_com_a_capa(texto, falas.get(n, ""), idioma) + 2 * casa_com_a_capa(texto, nome, idioma)
                + casa_com_a_capa(texto, f"{falas.get(n - 1, '')} {falas.get(n + 1, '')}", idioma)) if texto else 0
        return f.get("provedor") not in BANCOS, casa, *nota(c)
    melhor = max(fotos, key=ordem, default=None)
    return p.pasta.joinpath(str(melhor["arquivo"]).replace("\\", "/")) if melhor else None


def obra_e_regioes(p) -> tuple:
    """Vídeo de análise de pintura: o próprio quadro (obra/obra.jpg) e as caixas das regiões do mapa, que o texto da
    capa não cobre (18/11: o texto caiu em cima do assunto do quadro). (None, "") fora desse estilo."""
    import json
    from . import mapa_obra
    mapa = mapa_obra.ler(p) if p.entrada.get("obra") else None
    arq = mapa_obra.arquivo(p, "obra.jpg")
    if not mapa or not arq.is_file():
        return None, ""
    peso = {}  # região que o roteiro analisa (figura) pesa mais: é o assunto
    for f in (ler_json(p.caminho("roteiro.json")) or {}).get("figuras") or []:
        peso[f.get("regiao")] = peso.get(f.get("regiao"), 0) + 1
    return arq, json.dumps([[*r["caixa"], 1 + peso.get(r["id"], 0)] for r in mapa.get("regioes") or [] if len(r.get("caixa") or []) == 4])


def base_da_capa(p, texto: str) -> tuple:
    """(imagem de base, regiões a evitar em JSON) sem gerar imagem: a importada, o quadro analisado ou, com 'material
    próprio', a foto do vídeo que mostra o que o texto diz. (None, "") = gerar a imagem."""
    mc = p.entrada.get("miniatura_cfg") or {}
    obra, evitar = obra_e_regioes(p)
    if mc.get("gerador") == "propria" and (imp := imagem_propria(p)):
        return imp, evitar if obra and _mesma_proporcao(imp, obra) else ""
    if obra:
        return obra, evitar
    return (foto_do_video(p, texto), "") if mc.get("gerador") == "propria" else (None, "")


def _mesma_proporcao(a, b) -> bool:
    from PIL import Image
    with Image.open(a) as x, Image.open(b) as y:
        return abs(x.width / x.height - y.width / y.height) < 0.01 * y.width / y.height


def referencia(p):
    pasta = p.pasta.joinpath("miniatura")
    return next(iter(sorted(pasta.glob("referencia.*"))), None) if pasta.exists() else None


def recompor(p, i: int, texto: str) -> str:
    """Ajustar texto (tela 24): recompõe só a proposta i na GPU, com a mesma base."""
    saidas = ler_json(p.caminho("miniatura", "miniaturas.json")) or []
    item = next((x for x in saidas if x["arquivo"].replace("\\", "/").endswith(f"miniatura_{i}.jpg")), None)
    if not item:
        raise ValueError("Proposta não encontrada.")
    if item.get("base"):  # a base que passou na ficha, com o alvo da seta
        base, evitar = p.pasta / item["base"], item.get("evitar") or ""
    else:
        base, evitar = base_da_capa(p, texto)
        base = base or p.caminho("miniatura", f"base{i}.jpg")
    if not base.exists():
        raise ValueError("A imagem de base desta proposta não existe mais; gere as variações de novo.")
    final = p.caminho("saida", f"miniatura_{i}.jpg")
    rodar_gpu("miniatura_gpu.py", base, final, texto, estilo(p.entrada["estilo"])["paleta"]["acento"], _fonte(p), *_extras(evitar, item.get("alvo")))
    item["texto"] = texto
    gravar_json(p.caminho("miniatura", "miniaturas.json"), saidas)
    return str(final.relative_to(p.pasta))


def etapa_miniatura(p) -> str:
    from ..estilos_arte import texto_imagem
    est = estilo(p.entrada["estilo"])
    est = {**est, "prompt_ia": texto_imagem(p.entrada, p) or est["prompt_ia"]}
    mc = p.entrada.get("miniatura_cfg") or {}
    rot = ler_json(p.caminho("roteiro.json")) or {}
    titulo = mc.get("titulo") or rot.get("titulo") or p.entrada["titulo"]
    contexto = f"Briefing visual do usuário: {mc['briefing'][:600]}\n" if mc.get("briefing") else ""
    if rot.get("texto"):
        contexto += f"Resumo do roteiro: {rot['texto'][:1500]}"
    g = guia("titulos")  # R11: guia de título/miniatura lido na hora (storytelling-skills)
    if g:
        contexto += f"\n\nGUIA — {g['nome']} (siga no que couber; não copie exemplos):\n{g['texto'][:6000]}"
    ref = referencia(p)
    propria = imagem_propria(p) if mc.get("gerador") == "propria" else None
    obra = obra_e_regioes(p)[0]
    lugar = not obra and _de_lugar(p)  # vídeo de lugar: a capa é gerada pela ficha, a foto do vídeo é a reserva
    # a base sem gerar imagem (a importada, o quadro analisado ou a foto do vídeo) sai depois do texto: a foto do vídeo é
    # a da cena que diz o que a capa diz
    sem_gerar = bool(propria or obra or (mc.get("gerador") == "propria" and not lugar))
    if mc.get("gerador") == "propria" and not propria and not obra and not lugar and not foto_do_video(p):
        raise RuntimeError("Escolheu 'material próprio' mas nenhuma imagem foi importada e o vídeo não tem foto que sirva.")
    proprio = texto_da_capa(p)  # texto da capa escrito no projeto: vale o dele, a IA não escreve outro
    from . import miniatura_modelo
    canal = str(p.entrada.get("canal") or "").strip()
    modelo = miniatura_modelo.do_canal(canal)  # o modelo de capa do canal (feito das capas das referências dele)
    lim = miniatura_modelo.limites(modelo)
    if not modelo:
        aviso_sem_modelo(p, canal)
    pedido = (
        f"Crie 1 proposta de miniatura de YouTube para o vídeo '{titulo}' ({est['nome']}).\n"
        "Antes de tudo, preencha a 'ficha' a partir do título e do roteiro: OBJETO (o assunto que a imagem tem de mostrar, como "
        "o título promete), LUGAR (onde, como o título diz; vazio se não diz), 3 SINAIS que se veem e provam esse assunto, e o "
        "NÚMERO do título (vazio se não há). A imagem sai da ficha.\n"
        f"Regras de toda capa: {UNIVERSAIS}\n"
        + (f"MODELO DE CAPA DO CANAL (siga; vale acima dos costumes seus):\n{str(modelo.get('modelo') or '')[:2000]}\n" if modelo else "")
        + (f"O texto da capa já foi escolhido pelo usuário (repita-o igual em 'texto'): {proprio}\nEla tem" if proprio else
           f"Ela tem: texto escrito em {idioma_tela.nome(p.entrada)} (o idioma falado no vídeo), {texto_do_modelo(lim)}\nE tem") +
        (": a imagem de base é do usuário; 'prompt_ia' pode ficar vazio.\n" if sem_gerar else
         ": prompt de imagem em inglês, feito da ficha" + (" e do modelo do canal" if modelo else "") + ": o OBJETO inteiro "
         "como herói, de um lado (1/3 a 1/2 da capa), com pelo menos 2 dos 3 SINAIS; o outro lado limpo para o texto; "
         + ("" if lim["rosto"] else "sem pessoas; ") + "sem texto nem logotipo na imagem"
         + (f"; nunca: {'; '.join(lim['evitar'])}" if lim["evitar"] else "") + ". " + PROMPT_CURTO + "\n") +
        "Em 'conferencia', responda true (sim) ou false (não), com honestidade, a cada pergunta sobre o seu texto.\n" + contexto)
    if proprio and propria:  # texto e imagem do usuário: nada para a IA decidir
        r = {"propostas": [{"texto": proprio, "prompt_ia": "", "ideia": "texto e imagem do usuário"}]}
    elif ref:  # referência visual do usuário: só o Claude Code abre imagens; outra IA segue sem ela, com aviso
        try:
            r = perguntar(pedido + f"\n\nReferência visual do usuário em {ref.relative_to(p.pasta).as_posix()}: abra com Read e siga "
                          "composição, paleta e clima, sem copiar.", S, ferramentas=["Read"], pasta=p.pasta, projeto=p, etapa="miniatura")
        except Exception as e:
            p.aviso("MINIATURA_SEM_REFERENCIA", f"referência ignorada: {str(e)[:200]}")
            r = perguntar(pedido, S, projeto=p, etapa="miniatura")
    else:
        r = perguntar(pedido, S, projeto=p, etapa="miniatura")
    saidas, motivos = [], []
    if proprio:
        for prop in r["propostas"]:
            prop["texto"] = proprio
    else:
        # trava antes da miniatura (regra de 15/11): texto em português num vídeo de outro idioma é traduzido ou vira aviso
        textos = [{"motion": {"texto": prop.get("texto", "")}} for prop in r["propostas"]]
        idioma_tela.conferir(p, textos, [])
        from .micro_entrega import miniatura as conferir_texto  # limites do modelo do canal, por código (item 8)
        for prop, t in zip(r["propostas"], textos):
            nao = [q for k, q in PERGUNTAS.items() if (prop.get("conferencia") or {}).get(k) is False]  # "não" da IA: refaz uma vez
            prop["texto"] = conferir_texto(p, t["motion"]["texto"], idioma_tela.nome(p.entrada), titulo=titulo,
                                           idioma=idioma_tela.codigo(p.entrada), nao=nao, lim=lim,
                                           modelo=str((modelo or {}).get("modelo") or ""))
    for prop in r["propostas"]:
        if prop.get("ficha"):
            gravar_json(p.caminho("miniatura", "ficha.json"), {"titulo": titulo, **prop["ficha"]})
    if idioma_tela.codigo(p.entrada) == "ja":  # um estilo só de número na capa: o de 万 ("16,900円")
        from ..numeros import estilo_ja
        for prop in r["propostas"]:
            prop["texto"] = estilo_ja(prop["texto"])
    bases = []
    for i, prop in enumerate(r["propostas"], 1):
        try:
            bruta, evitar = base_da_capa(p, prop["texto"])
            if propria or obra:  # a imagem importada (escolha do usuário) e o quadro analisado valem sem a ficha
                fila = [(bruta, evitar, False)]
            elif lugar or (lim["base"] == "foto" and not sem_gerar):
                # gerada primeiro (2 tentativas, a 2.ª com a correção), a foto do vídeo só se passar na ficha; canal cujo
                # modelo usa foto real (ex.: capa com a pessoa do título) fica só na foto: gerada de pessoa real não serve
                foto = foto_do_video(p, prop["texto"])
                fotos = [(foto, "", True)] if foto else []
                fila = fotos if lim["base"] == "foto" else [(None, "", True), (None, "", True)] + fotos
            else:
                fila = [(bruta, "", True)] if bruta else [(None, "", True), (None, "", True)]
            bruta, evitar, alvo = escolher_base(p, i, prop, fila, est, lim if modelo else None)
            alvo = alvo if lim["seta"] else None  # sem alvo, o miniatura_gpu não desenha seta
            log(f"  miniatura {i}: base {bruta.relative_to(p.pasta).as_posix()}")
            bases.append(bruta)
            final = p.caminho("saida", f"miniatura_{i}.jpg")
            rodar_gpu("miniatura_gpu.py", bruta, final, prop["texto"], est["paleta"]["acento"], _fonte(p), *_extras(evitar, alvo))
            saidas.append({**prop, "arquivo": str(final.relative_to(p.pasta)), "base": bruta.relative_to(p.pasta).as_posix(),
                           "evitar": evitar, "alvo": alvo})
            log(f"  miniatura {i}: {prop['texto']}")
        except Exception as e:
            p.aviso("MINIATURA_FALHOU", f"proposta {i}: {motivo_claro(e)} (detalhe: {str(e)[:300]})")
            motivos.append(motivo_claro(e))
    gravar_json(p.caminho("miniatura", "miniaturas.json"), saidas)
    if len(saidas) < len(r["propostas"]):  # 13/11: a capa faltava e a etapa fechava como concluída; nunca mais tentava
        raise RuntimeError(f"a capa não saiu. Motivo: {'; '.join(dict.fromkeys(motivos))}. O registro completo está em Ver log")
    return sha(repr(saidas) + "".join(sha_arquivo(b) for b in bases if b.is_file()) + (sha_arquivo(ref) if ref else ""))
