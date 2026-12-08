# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""OmniVoice dentro do PANDORA: motor, biblioteca de vozes e painel, sem depender do VozLab aberto.

- omnivoice_motor/ (na raiz): serviço e código do OmniVoice (Apache-2.0), tudo dentro do PANDORA: pacote em
  omnivoice_motor/omnivoice, Python com ROCm em runtime/venv_omnivoice, pesos em runtime/modelos/hub
  (migração completa em 05/11/2026: nada mais é lido de fora do PANDORA para gerar voz).
- vozes/ (na raiz, fora do git): biblioteca de vozes, catálogo, favoritas e ajustes, importados do VozLab.
- chunked_tts.py, emendas_v2.py, texto_longo_defaults.py: divisor de texto em blocos e emendas com pausas,
  copiados do VozLab sem mudança (mesmo resultado do painel original).
"""
