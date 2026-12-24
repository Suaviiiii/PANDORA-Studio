# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""As vozes prontas do Gemini e o jeito de cada narração: o sotaque do Brasil e o jeito de falar que a pessoa escreve.

O Gemini recebe isso num texto só, o campo "style" do pedido (speech_metadata). A página de voz do Google diz que ele aceita
estilo, sotaque, ritmo e tom. O gênero e o estilo de cada voz vêm das tabelas do Google, lidas em 22/12/2026. A lista de
sotaques e as cores são sugestão de um usuário da comunidade.

A escolha fica no projeto em voz_gemini: {"id", "nome", "sotaque", "jeito"}.
"""
from __future__ import annotations

BASE = "narração clara e natural, em português do Brasil"  # a narração sem sotaque escolhido sai igual à de sempre
JEITO_MAX = 300

_F, _M = "Feminina", "Masculina"
CATALOGO = (  # voz, gênero, estilo, as duas cores do ícone
    ("Achernar", _F, "Suave", "#f59e0b", "#c4b5fd"),
    ("Achird", _M, "Amigável", "#fb923c", "#f59e0b"),
    ("Algenib", _M, "Rouca", "#c026d3", "#a78bfa"),
    ("Algieba", _M, "Aveludada", "#ec4899", "#f472b6"),
    ("Alnilam", _M, "Firme", "#818cf8", "#6366f1"),
    ("Aoede", _F, "Leve", "#86efac", "#34d399"),
    ("Autonoe", _F, "Brilhante", "#facc15", "#fb923c"),
    ("Callirrhoe", _F, "Tranquila", "#2dd4bf", "#818cf8"),
    ("Charon", _M, "Informativa", "#ef4444", "#fb7185"),
    ("Despina", _F, "Macia", "#94a3b8", "#cbd5e1"),
    ("Enceladus", _M, "Sussurrada", "#60a5fa", "#38bdf8"),
    ("Erinome", _F, "Clara", "#34d399", "#6ee7b7"),
    ("Fenrir", _M, "Empolgada", "#f97316", "#ef4444"),
    ("Gacrux", _F, "Madura", "#a855f7", "#c084fc"),
    ("Iapetus", _M, "Clara", "#38bdf8", "#0ea5e9"),
    ("Kore", _F, "Firme", "#10b981", "#2dd4bf"),
    ("Laomedeia", _F, "Animada", "#f43f5e", "#fb7185"),
    ("Leda", _F, "Jovem", "#f472b6", "#e879f9"),
    ("Orus", _M, "Firme", "#6366f1", "#4f46e5"),
    ("Puck", _M, "Animada", "#eab308", "#facc15"),
    ("Pulcherrima", _F, "Direta", "#06b6d4", "#22d3ee"),
    ("Rasalgethi", _M, "Informativa", "#3b82f6", "#60a5fa"),
    ("Sadachbia", _M, "Viva", "#14b8a6", "#34d399"),
    ("Sadaltager", _M, "Experiente", "#8b5cf6", "#a78bfa"),
    ("Schedar", _M, "Equilibrada", "#64748b", "#94a3b8"),
    ("Sulafat", _F, "Acolhedora", "#f59e0b", "#fbbf24"),
    ("Umbriel", _M, "Tranquila", "#475569", "#818cf8"),
    ("Vindemiatrix", _F, "Gentil", "#a78bfa", "#f472b6"),
    ("Zephyr", _F, "Brilhante", "#22d3ee", "#67e8f9"),
    ("Zubenelgenubi", _M, "Casual", "#84cc16", "#22c55e"),
)
VOZES = tuple(v[0] for v in CATALOGO)  # as 30 vozes prontas da página; falam os idiomas pelo texto

REGIOES = (  # só o sotaque: ritmo e humor são do "jeito", que a pessoa escreve
    ("Norte", (
        ("paraense", "Paraense", "com sotaque paraense de Belém"),
        ("amazonense", "Amazonense", "com sotaque amazonense de Manaus"))),
    ("Nordeste", (
        ("baiano", "Baiano", "com sotaque baiano de Salvador"),
        ("pernambucano", "Pernambucano", "com sotaque pernambucano do Recife"),
        ("cearense", "Cearense", "com sotaque cearense de Fortaleza"),
        ("potiguar_pb", "Potiguar e paraibano", "com sotaque potiguar e paraibano"),
        ("maranhense", "Maranhense", "com sotaque maranhense"))),
    ("Centro-Oeste", (
        ("goiano_goiania", "Goiano de Goiânia", "com sotaque goiano de Goiânia, R retroflexo suave"),
        ("goiano_interior", "Goiano do interior", "com sotaque goiano do interior, bem característico"),
        ("brasiliense", "Brasiliense", "com leve sotaque de Brasília"),
        ("cuiabano", "Cuiabano", "com sotaque cuiabano, de Mato Grosso"))),
    ("Sudeste", (
        ("mineiro_bh", "Mineiro de BH", "com sotaque mineiro de Belo Horizonte"),
        ("mineiro_triangulo", "Triângulo Mineiro", "com sotaque do Triângulo Mineiro, R puxado suave"),
        ("sul_de_minas", "Sul de Minas", "com sotaque do Sul de Minas Gerais"),
        ("carioca", "Carioca", "com sotaque carioca, chiado leve no S"),
        ("paulistano", "Paulistano", "com sotaque paulistano, da cidade de São Paulo"),
        ("interior_sp", "Interior paulista", "com sotaque do interior de São Paulo, R retroflexo"))),
    ("Sul", (
        ("gaucho_poa", "Gaúcho de Porto Alegre", "com sotaque gaúcho de Porto Alegre"),
        ("serra_gaucha", "Serra Gaúcha", "com sotaque da Serra Gaúcha, entonação cantada"),
        ("manezinho", "Manezinho da Ilha", "com sotaque manezinho de Florianópolis, musicalidade típica da ilha"),
        ("oeste_sc", "Oeste catarinense", "com sotaque do Oeste de Santa Catarina"),
        ("curitibano", "Curitibano", "com sotaque curitibano"))),
)
SOTAQUES = {sid: (nome, pedido) for _, itens in REGIOES for sid, nome, pedido in itens}


def lista() -> dict:
    """O que a tela mostra: as vozes e os sotaques por região (nome e id; o texto do pedido fica no servidor)."""
    return {"vozes": [{"id": v, "nome": v, "familia": "Gemini", "genero": g, "estilo": e, "detalhes": f"{g} · {e}", "cores": [c1, c2]}
                      for v, g, e, c1, c2 in CATALOGO],
            "regioes": [{"regiao": r, "itens": [{"id": sid, "nome": nome} for sid, nome, _ in itens]} for r, itens in REGIOES],
            "jeito_max": JEITO_MAX}


def portugues(idioma: str | None) -> bool:
    return (idioma or "pt").lower().startswith("pt")


def escolha(d) -> dict:
    """A escolha que veio da tela, conferida. Sempre com as quatro chaves: "sotaque" presente, mesmo vazio, diz que trocar de
    voz neste projeto refaz a narração (Projeto.hash_ate)."""
    d = d if isinstance(d, dict) else {}
    if d.get("id") not in VOZES:
        raise ValueError("Voz do Gemini inválida.")
    sotaque, jeito = str(d.get("sotaque") or ""), " ".join(str(d.get("jeito") or "").split())
    if sotaque and sotaque not in SOTAQUES:
        raise ValueError("Escolha um sotaque da lista.")
    if len(jeito) > JEITO_MAX:
        raise ValueError(f"O jeito de falar tem até {JEITO_MAX} caracteres (este tem {len(jeito)}).")
    voz = {"id": d["id"], "sotaque": sotaque, "jeito": jeito}
    return {**voz, "nome": rotulo(voz, "pt")}


def estilo(voz: dict, idioma: str | None) -> str | None:
    """O texto que diz ao Gemini como narrar. Em outro idioma o sotaque do Brasil não entra: só o jeito, se houver."""
    jeito = voz.get("jeito") or ""
    if not portugues(idioma):
        return jeito or None
    sotaque = SOTAQUES.get(voz.get("sotaque") or "")
    texto = f"{BASE}, {sotaque[1]}" if sotaque else BASE
    return f"{texto}. Jeito de falar: {jeito}" if jeito else texto


def chave(voz: dict, idioma: str | None) -> str:
    """Marca das partes já narradas. Sem sotaque nem jeito é a de sempre: a narração que parou no meio continua de onde estava."""
    como = estilo(voz, idioma)
    base = ("gemini_tts", voz.get("id") or "")
    return repr(base if como == estilo({}, idioma) else (*base, como))


def rotulo(voz: dict, idioma: str | None) -> str:
    """O nome da voz com o sotaque que valeu: "Kore · Carioca"."""
    sotaque = SOTAQUES.get(voz.get("sotaque") or "") if portugues(idioma) else None
    return f"{voz.get('id') or ''} · {sotaque[0]}" if sotaque else voz.get("id") or ""
