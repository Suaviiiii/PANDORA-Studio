# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Lançador do servidor MCP do PANDORA (o 'plugue' da IA guia): funciona aberto de qualquer pasta."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pandora.nucleo.servidor.mcp import main  # noqa: E402

sys.exit(main())
