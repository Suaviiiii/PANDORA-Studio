# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Os testes rodam dentro de uma trava de memória do Windows (Job Object, a mesma de limitar_recursos), com teto de 15%
da RAM (~4,8 GB): sobra espaço para uma produção rodando ao lado (que tem o teto dela, de 80%). Em 24/11 um teste
descontrolado chegou a 59 GB, o Windows ficou sem memória para desenhar a tela e o PC apagou três vezes; com o teto,
o teste cai sozinho e o PC segue."""
import os
from pathlib import Path
from unittest import mock

# sem PANDORA_DADOS, os testes usam a pasta do programa como dados: teste nenhum toca nos dados de verdade
# (os da placa precisam do runtime: rodar com PANDORA_DADOS na pasta de dados)
os.environ.setdefault("PANDORA_DADOS", str(Path(__file__).resolve().parents[1]))

from ferramentas import temporarios  # noqa: E402,F401  os temporários dos testes vão para o disco do projeto, não o do Windows
from pandora.nucleo import config  # noqa: E402
from pandora.nucleo.servidor import navegador_galeria, navegador_historico  # noqa: E402
from pandora.nucleo.util import limitar_recursos  # noqa: E402

# teste nenhum grava no histórico de verdade da geração no navegador (login, pausa e entrega fingidos apareceriam na tela)
_tmp = Path(__import__("tempfile").mkdtemp(prefix="pandora_teste_"))
navegador_historico.ARQ = _tmp / "navegador_historico.jsonl"
navegador_galeria.PASTA, navegador_galeria.INDICE, navegador_galeria.OPCOES = _tmp / "geracao_ia", _tmp / "geracao_ia" / "produzidos.jsonl", _tmp / "geracao_ia" / "opcoes.json"

_cfg = config.cfg
with mock.patch.object(config, "cfg", lambda: {**_cfg(), "limite_ram_pct": 15}):
    limitar_recursos("Local\\PANDORA_limite_teste")  # nome próprio: não regrava o teto da produção
