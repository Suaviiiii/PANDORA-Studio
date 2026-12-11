# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Conferência antes de produzir (achados 2.7, 2.8, 2.9 e 1.3 do teste da Beta 2, 22/11): o que vai faltar no vídeo,
uma linha por item. Aparece na pergunta "Produzir?" da tela (P.navegador em pandora/web/estudio/app.js, pelo campo
antes_de_produzir do projeto) e no ver_projeto da IA guia. Só lê arquivos e o config: sem rede, sem IA, sem placa.
"Tema com pouco material livre" fica de fora: medir pede buscar nos bancos, e rodadas seguidas bloqueiam os bancos."""
from __future__ import annotations

from pathlib import Path

from ..config import cfg


def guias_faltando() -> list[str]:
    """Guias da direção, do juiz e do plano de motion que não estão nem no pacote (guias/) nem na pasta de fora."""
    from . import direcao, ritmo
    from .. import midia
    faltam = [nome for _f, nome, arq, _q in direcao.GUIAS.values() if not Path(arq).is_file()]
    faltam += [f"juiz de mídia ({g})" for g, arq in midia.julgamento.GUIAS_JUIZ.items() if not Path(arq).is_file()]
    return faltam + [ritmo.GUIAS[i][1] for i in ritmo.GUIAS if not ritmo.arquivo_guia(i).is_file()]


def sem_musica(entrada: dict) -> Path | None:
    """A pasta de músicas sem nenhuma faixa; None se há trilha ou se a música está desligada no projeto."""
    from .montagem import EXT_MUSICA, pasta_musicas
    if (entrada.get("musica_cfg") or {}).get("ligada") is False:
        return None
    c = Path(entrada.get("musica") or pasta_musicas())
    if c.is_file() or (c.is_dir() and any(f.suffix.lower() in EXT_MUSICA for f in c.rglob("*"))):
        return None
    return c


def sem_login_nas_imagens() -> bool:
    """No automático, o ChatGPT do navegador do PANDORA sem login: fora os poucos planos importantes que vão à extensão,
    as imagens geradas caem no Pollinations (sem o gerador local, desde 04/12, é a maioria, mesmo com a extensão aberta).
    shortcut: 'sem login' = perfil do navegador nunca aberto ou marca de falha das últimas horas; login nunca testado
    num perfil já aberto só aparece depois da 1ª produção (testar de verdade abriria o navegador)."""
    from .. import midia
    if (cfg().get("imagem_ia") or "auto") != "auto":
        return False
    return "chatgpt" in midia.geracao.sem_login_recente() or not (midia.geracao.NAVEGADOR_IA / "perfil").exists()


SEM_IA = "Nenhuma IA de texto pronta"  # a tela procura este começo para pôr o botão que leva à tela Início (Projeto.jsx, PdJanelas.jsx)


def sem_ia_texto() -> list[str]:
    """O aviso do topo quando nenhuma IA de texto respondeu neste PC (preparo.checar nunca chama IA). Só aviso: o servidor
    não recusa a produção, porque quem usa só Antigravity ou OpenCode não pode ficar trancado."""
    from .. import preparo
    try:
        c = preparo.checar()
    except Exception:  # noqa: BLE001  o aviso nunca derruba a leitura do projeto
        return []
    ia = next((i for i in c["itens"] if i.get("id") != "placa"), None)  # o item da placa (se houver) vem antes e tem aviso próprio
    if ia is None or ia.get("estado") == "ok":
        return []
    return [f"{SEM_IA}. {ia['msg']} Na tela Início, a faixa do topo leva você até ela passo a passo."]


def sem_placa() -> list[str]:
    """Placa fora do mínimo (instalação leve): o vídeo não grava. Só aviso, como os outros; a produção falha clara na hora."""
    from ..requisitos import aviso_placa, placa_ok
    return [] if placa_ok() else [aviso_placa()]


def avisos_do_projeto(entrada: dict) -> list[str]:
    return sem_placa() + sem_ia_texto() + avisos(entrada)


def avisos(entrada: dict) -> list[str]:
    out = []
    faltam = [] if entrada.get("animado") else guias_faltando()  # o vídeo animado não passa pela direção
    if faltam:
        out.append(f"{len(faltam)} guia(s) da direção não estão nesta instalação ({', '.join(faltam[:3])}"
                   f"{'…' if len(faltam) > 3 else ''}): a direção roda sem eles e o vídeo sai com menos motion. "
                   "Reinstale o PANDORA para trazer a pasta guias.")
    if entrada.get("modo") in ("cortes", "recorte"):  # o vídeo é o seu: sem música da biblioteca nem busca de material
        return out
    pasta = sem_musica(entrada)
    if pasta:
        from .montagem import clima_da_busca
        if clima_da_busca(entrada, pasta):  # a produção baixa a faixa (a fonte e a licença estão em musica_online.py)
            out.append("Sem músicas na biblioteca ainda: na produção o PANDORA baixa uma faixa livre (Kevin MacLeod, licença CC BY 4.0) "
                       "e põe o crédito em saida/creditos.txt. Precisa de internet; sem rede o vídeo sai só com a voz.")
        else:
            out.append(f"Sem música de fundo: o vídeo sai sem trilha. Ponha músicas em {pasta}\\<clima>, "
                       "com o crédito de cada faixa no creditos.json.")
    if entrada.get("animado"):  # vídeo 100% animado: não busca vídeo nem gera imagem
        return out
    if (entrada.get("busca") or {}).get("origem") != "gerada":
        faltam_ch = [n for n, k in (("Pexels", "pexels_chave"), ("Pixabay", "pixabay_chave")) if not cfg().get(k)]
        if faltam_ch:
            out.append(f"Sem a chave grátis do {' e do '.join(faltam_ch)}, a busca de vídeo real fica fraca e o vídeo sai "
                       "com muita imagem de IA. Pegue a chave em Conexões.")
    if sem_login_nas_imagens():
        out.append("ChatGPT sem login no navegador do PANDORA: as imagens que não vão para a extensão saem do Pollinations "
                   "(mais lento e pior). Entre no ChatGPT em Conexões; é opcional.")
    return out
