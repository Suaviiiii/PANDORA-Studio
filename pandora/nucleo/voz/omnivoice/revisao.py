# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""
Revisão automática de blocos com o Whisper (Fase 7, "modo qualidade").

Fluxo, bloco a bloco, logo depois de a voz gerar cada bloco:
  gera -> o Whisper ouve -> checagens óbvias -> (opcional) refaz com semente nova,
  no máximo 2 vezes, e FICA A MELHOR versão (nunca troca por uma pior).
No fim do trabalho: pontos fora da curva do próprio trabalho são MARCADOS para o
usuário ouvir (mediana + 2 x desvio robusto, com teto alto). Nunca um limite fixo.

Tudo desligado por padrão. Três chaves, escolhidas na tela para cada trabalho:
  - revisar:          o Whisper ouve e marca suspeitos;
  - refazer_sozinho:  refaz os reprovados (só com "revisar" ligado);
  - voz_com_sotaque:  o sotaque engana o Whisper (testes da Fase 7 com a voz [FR] Chloé:
                      todos os julgamentos errados). Desliga a checagem de idioma e a
                      refação; só marca o que foge muito da curva ou perdeu fala.

No PANDORA quem ouve é gpu/revisor_gpu.py: o Whisper fica carregado na placa (PyTorch ROCm) durante o
trabalho, num processo próprio, e sai no fim. Este arquivo é só a decisão (sem modelo, testável).
"""

from __future__ import annotations

import logging
import re
import difflib
import unicodedata
from collections import Counter
from math import gcd
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)

PADRAO = {
    "modelo": "small",
    "max_tentativas_extra": 2,
    "salto_semente": 10000,      # tentativa k usa semente + k * salto
    "p_idioma_min": 0.30,
    "wer_idioma": 0.70,          # idioma "errado" só reprova junto com WER alto
    "cobertura_min": 0.60,
    "cobertura_max": 1.60,
    "wer_teto": 0.90,
    "multiplo_desvio": 2.0,      # escuta da Fase 7: 3x deixou passar um bloco que alucinou
    # 14/11, com os números igualados dos dois lados: com 0,05 o limite caía a 0,10 e marcava grafia de nome e junção de
    # palavras ("<nome>"/"<nome parecido>", "confiro"/"confio", "en <lugar>"/"en<lugar>"); com 0,075 (limite 0,15) ficam os
    # blocos de fala a mais, fala a menos ou nome irreconhecível. Num idioma: 9, 13 e 6 marcados viram 4, 6 e 1; em português,
    # 5, 2, 6 e 3 viram 3, 1, 5 e 2
    "desvio_minimo": 0.075,
    # 18/11, medido nos manifestos guardados: com 5 pega as 7 frases perdidas de um vídeo em francês e as que já tinham
    # passado em outros idiomas, com 1 alarme falso em 1.247 blocos bons (pt, 0 nos outros); com 4 seriam 10 em pt
    "frase_perdida_min": 5,
}
JANELA_S = 30.0  # o Whisper só ouve 30 s por vez: blocos maiores são ouvidos em pedaços


def config_revisao(cfg: Optional[dict]) -> Dict[str, Any]:
    out = dict(PADRAO)
    out.update((cfg or {}).get("revisao_whisper") or {})
    return out


# ---------------------------------------------------------------------------
# Comparação texto x transcrição (sem modelo; testável)
# ---------------------------------------------------------------------------

def palavras(texto: str, idioma: str = "pt") -> List[str]:
    """Normaliza para comparar: números por extenso dos dois lados, no idioma do texto (o roteiro escreve "siete mil
    setecientas quince" e o Whisper devolve "7.715"; sem isso 6 blocos bons de um vídeo longo foram marcados e um foi
    refeito). Em português, também moedas, horários e unidades."""
    from ... import numeros

    t = texto or ""
    if idioma == "pt":
        t = re.sub(r"(?<![\d,.])\d{1,3}(?:\.\d{3})+(?![\d,])", lambda m: m.group(0).replace(".", ""), t)  # 7.715 -> 7715 (o milhar)
        try:
            from .normalizador_wer import expand_numbers_pt

            t = expand_numbers_pt(t)
        except Exception:  # num2words ausente: compara sem expandir
            pass
    elif _sem_espaco(idioma):  # japonês: compara caractere a caractere (com \w+ cada frase inteira virava uma "palavra")
        return [c for w in re.findall(r"\w+", numeros.trocar_algarismos(t, idioma)) for c in w]
    else:
        t = re.sub(r"(?<![\d,.])\d{1,3}(?:[ \u00a0]\d{3})+(?![\d,])", lambda m: re.sub(r"\s", "", m.group(0)), t)  # "7 581": o milhar com espaço (polonês, francês)
        t = " ".join(x for tok in t.split() for x in numeros.expandir(tok, idioma))
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return [numeros.canonico(w, idioma) for w in re.findall(r"\w+", t)]


def _sem_espaco(idioma: str) -> bool:
    from ..tempos import sem_espaco
    return sem_espaco(idioma)


def wer(ref: List[str], hyp: List[str]) -> float:
    d = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        prev, d[0] = d[0], i
        for j, h in enumerate(hyp, 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (r != h))
    return d[-1] / max(1, len(ref))


def repeticao(seq: List[str], max_n: int = 4, vezes: int = 3) -> Optional[str]:
    """Trecho de 1 a 4 palavras que aparece `vezes` ou mais seguidas."""
    for n in range(1, max_n + 1):
        for i in range(0, len(seq) - n * vezes + 1):
            trecho = seq[i:i + n]
            if all(seq[i + k * n:i + (k + 1) * n] == trecho for k in range(1, vezes)):
                return " ".join(trecho)
    return None


def frase_repetida(ref: List[str], hyp: List[str], n: int = 4) -> Optional[str]:
    """Trecho de n palavras que o áudio diz mais vezes que o texto (caso real, 17/11: uma frase de 5 palavras saiu 2x,
    com cobertura 0,96, e passou: `repeticao` só via o trecho repetido 3x seguidas)."""
    def conta(seq):
        return Counter(tuple(seq[i:i + n]) for i in range(len(seq) - n + 1))
    no_texto = conta(ref)
    # e o áudio tem ao menos n-1 palavras a mais que o texto (um "y" solto no fim casava "y cuatro mil y" 2x: alarme falso)
    a_mais = sum(max(0, (j2 - j1) - (i2 - i1)) for op, i1, i2, j1, j2 in
                 difflib.SequenceMatcher(None, ref, hyp, autojunk=False).get_opcodes() if op != "equal")
    if a_mais < n - 1:
        return None
    for trecho, vezes in conta(hyp).items():
        if vezes >= 2 and vezes > no_texto[trecho]:
            return " ".join(trecho)
    return None


def frase_perdida(ref: List[str], hyp: List[str], n: int = 5) -> Optional[str]:
    """Trecho de n palavras seguidas do texto que o áudio não diz (caso real, 18/11: uma frase de 6 palavras saiu
    trocada por outra de 4, com cobertura 0,97, e passou). Desconta metade do que se ouviu no
    lugar (nome mal ouvido troca 3 palavras por 2) e ignora troca por algarismo que a expansão não pegou ("RF325")."""
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ref, hyp, autojunk=False).get_opcodes():
        if op in ("delete", "replace") and (i2 - i1) - (j2 - j1) // 2 >= n and \
                not any(c.isdigit() for w in hyp[j1:j2] for c in w):
            return " ".join(ref[i1:i2])
    return None


def avaliar(texto: str, transcricao: str, idioma: str, p_idioma: Optional[float],
            sotaque: bool, par: Dict[str, Any]) -> Dict[str, Any]:
    ref, hyp = palavras(texto, idioma), palavras(transcricao, idioma)
    w = wer(ref, hyp)
    cobertura = len(hyp) / max(1, len(ref))
    rep = repeticao(hyp)
    if rep and repeticao(ref) == rep:
        rep = None
    rep = rep or frase_repetida(ref, hyp, 8 if _sem_espaco(idioma) else 4)  # japonês: 8 caracteres, perto de 4 palavras
    n_perdida = int(par.get("frase_perdida_min", 5))
    perdida = frase_perdida(ref, hyp, n_perdida * 2 if _sem_espaco(idioma) else n_perdida)  # japonês: caracteres, sem medição
    motivos = []
    if not sotaque and p_idioma is not None and p_idioma < par["p_idioma_min"] and w > par["wer_idioma"]:
        motivos.append("idioma diferente do texto")
    if rep:
        motivos.append(f"repetição ('{rep}')")
    if cobertura < par["cobertura_min"]:
        motivos.append("faltou parte da fala")
    elif cobertura > par["cobertura_max"]:
        motivos.append("fala a mais que o texto")
    elif perdida:  # bloco que já reprovou pelo tamanho não precisa do 2º motivo
        motivos.append(f"frase perdida ('{perdida}')")
    if w > par["wer_teto"]:
        motivos.append("muitas palavras diferentes do texto")
    if sotaque:
        # Com sotaque só a fala que sumiu é confiável como sinal "na hora".
        motivos = [m for m in motivos if m == "faltou parte da fala"]
    return {
        "wer": round(w, 3),
        "cobertura": round(cobertura, 2),
        "motivos": motivos,
        "aprovado": not motivos,
        "nota": round(len(motivos) * 10 + w, 3),  # menor é melhor
    }


def limite_fora_da_curva(wers: List[float], par: Dict[str, Any]) -> Optional[float]:
    if len(wers) < 3:
        return None
    v = np.asarray(wers, dtype=float)
    med = float(np.median(v))
    desvio = float(np.median(np.abs(v - med))) * 1.4826
    return min(par["wer_teto"], med + par["multiplo_desvio"] * max(desvio, par["desvio_minimo"]))


def marcar_para_ouvir(revisoes: Dict[int, Dict[str, Any]], par: Dict[str, Any]) -> Dict[str, Any]:
    """Recebe {idx: revisão} e devolve {idx: revisão com 'ouvir' e 'motivo_ouvir'} + resumo."""
    # bloco cujo revisor falhou (ex.: memória da placa) não foi ouvido: vai para "ouça" e fica fora da curva (wer 0 falso)
    limite = limite_fora_da_curva([r["wer"] for r in revisoes.values() if not r.get("erro_revisor")], par)
    marcados, sem_revisao = [], []
    for idx, r in revisoes.items():
        motivos = list(r.get("motivos") or [])
        if r.get("erro_revisor"):
            motivos.append("sem revisão (o revisor falhou)")
            sem_revisao.append(idx)
        elif limite is not None and r["wer"] > limite:
            motivos.append("fora da curva deste trabalho")
        r["ouvir"] = bool(motivos)
        r["motivo_ouvir"] = "; ".join(dict.fromkeys(motivos)) if motivos else None
        if r["ouvir"]:
            marcados.append(idx)
    return {"limite_fora_da_curva": None if limite is None else round(limite, 3), "marcados": sorted(marcados),
            "sem_revisao": sorted(sem_revisao)}
