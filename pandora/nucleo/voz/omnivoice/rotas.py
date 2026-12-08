# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Rotas /api/vozlab/... respondidas pelo próprio PANDORA (antes eram repassadas ao VozLab).

As URLs ficaram as mesmas para a tela de Voz não mudar; agora quem responde é o motor e a biblioteca internos.
"""
from __future__ import annotations

import re
from email.parser import BytesParser
from email.policy import default as politica
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import motor, painel, vozes, vozes_pasta

_JOB = re.compile(r"[0-9a-f]{12}")


def _arquivo(h, caminho: Path | str | None):
    if not caminho:
        return h._erro("não encontrado", 404)
    p = Path(caminho)
    return h._arquivo(p.parent, p.name)


def _envio(h, corpo: bytes, limite_mb: int = 50) -> tuple[bytes, str]:
    """Arquivo de um formulário multipart (o 'Meu arquivo' da tela; o pacote de vozes aceita até 300 MB)."""
    tipo = h.headers.get("Content-Type") or ""
    if "multipart/form-data" not in tipo:
        raise ValueError("Envie o arquivo pelo formulário.")
    if len(corpo) > limite_mb * 1024 * 1024:
        raise ValueError(f"Arquivo grande demais (máximo {limite_mb} MB).")
    msg = BytesParser(policy=politica).parsebytes(f"Content-Type: {tipo}\r\n\r\n".encode() + corpo)
    for parte in msg.iter_parts():
        if parte.get_param("name", header="content-disposition") == "arquivo":
            return parte.get_payload(decode=True) or b"", parte.get_filename() or "audio"
    raise ValueError("Nenhum arquivo recebido.")


def atender(h, metodo: str, resto: list[str], corpo: bytes | None):
    import json

    caminho = "/".join(resto)
    dados = {}
    if metodo == "POST" and corpo and "json" in (h.headers.get("Content-Type") or ""):
        dados = json.loads(corpo or b"{}")
    q = {k: v[-1] for k, v in parse_qs(urlparse(h.path).query).items()}

    if metodo == "GET":
        if caminho in ("omnivoice/status", "omnivoice/health"):
            return h._json(motor.status())
        if caminho == "omnivoice/voices":
            return h._json(vozes.lista())
        if caminho == "profiles":
            return h._json(vozes.perfis())
        if caminho == "omnivoice/importar-vozes":  # B04: a lista do que seria copiado, antes de pedir a autorização
            return h._json(vozes.previa_vozlab())
        if caminho == "omnivoice/catalogo":
            v = vozes.catalogo()
            return h._json({"count": len(v), "vozes": v})
        if caminho == "omnivoice/gpu/estado":
            return h._json(motor.gpu_estado())
        if len(resto) == 4 and resto[:3] == ["omnivoice", "catalogo", "audio"]:
            return _arquivo(h, vozes.caminho_catalogo(resto[3]))
        if len(resto) == 4 and resto[:2] == ["omnivoice", "referencia"] and resto[3] == "audio":
            return _arquivo(h, painel.caminho_referencia_avulsa(resto[2]))
        if len(resto) == 3 and resto[0] == "profiles" and resto[2] == "sample-audio":
            return _arquivo(h, vozes.amostra(resto[1]))
        if caminho == "omnivoice/historico":
            return h._json({"geracoes": painel.historico()})
        if len(resto) >= 3 and resto[:2] == ["omnivoice", "painel"] and _JOB.fullmatch(resto[2]):
            if resto[3:] == ["blocos"]:
                return h._json(painel.blocos(resto[2]))
            if len(resto) == 6 and resto[3] == "bloco" and resto[4].isdigit() and resto[5] == "audio":
                return _arquivo(h, painel.caminho_bloco(resto[2], int(resto[4])))
            if len(resto) == 3:
                e = painel.estado(resto[2])
                return h._json(e) if e else h._erro("Geração não encontrada", 404)
            if resto[3:] == ["audio"]:
                return _arquivo(h, painel.mp3(resto[2]) if q.get("format", "").lower() == "mp3" else painel.arquivo(resto[2]))
    else:
        if caminho == "omnivoice/control":
            return h._json(motor.controle(str(dados.get("action") or "")))
        if caminho == "omnivoice/importar-vozes":
            return h._json(vozes.importar_do_vozlab(autorizo=dados.get("autorizo") is True))
        if caminho == "omnivoice/remover-voz":
            return h._json(vozes.remover(str(dados.get("id") or "")))
        if caminho == "omnivoice/referencia":
            conteudo, nome = _envio(h, corpo or b"")
            return h._json(painel.salvar_referencia(conteudo, nome))
        if caminho == "omnivoice/pacote":  # prévia do .zip (nada entra na biblioteca ainda)
            conteudo, nome = _envio(h, corpo or b"", limite_mb=300)
            return h._json(vozes.previa_pacote(conteudo, nome))
        if caminho == "omnivoice/pacote/importar":
            return h._json(vozes.importar_pacote(str(dados.get("token") or ""), str(dados.get("nome") or ""),
                                                 str(dados.get("idioma") or "pt"), autorizo=dados.get("autorizo") is True))
        if caminho == "omnivoice/pacote/pasta":
            return h._json(vozes_pasta.previa(str(dados.get("pasta") or "")))
        if caminho == "omnivoice/pacote/pasta/importar":
            return h._json(vozes_pasta.importar(str(dados.get("pasta") or ""), str(dados.get("idioma") or "pt"),
                                                autorizo=dados.get("autorizo") is True))
        if len(resto) == 4 and resto[:2] == ["omnivoice", "historico"] and _JOB.fullmatch(resto[2]) and resto[3] == "excluir":
            return h._json(painel.excluir(resto[2]))
        if len(resto) == 4 and resto[:2] == ["omnivoice", "painel"] and _JOB.fullmatch(resto[2]) and resto[3] == "refazer":
            idxs = [int(i) for i in (dados.get("blocos") or []) if str(i).isdigit()]
            return h._json(painel.refazer(resto[2], idxs))
        if caminho == "omnivoice/painel/gerar":
            return h._json(painel.iniciar(dados))
        if len(resto) == 4 and resto[:2] == ["omnivoice", "painel"] and _JOB.fullmatch(resto[2]) and resto[3] == "cancelar":
            return h._json({"cancelado": painel.cancelar(resto[2])})
    return h._erro("rota do OmniVoice não encontrada", 404)
