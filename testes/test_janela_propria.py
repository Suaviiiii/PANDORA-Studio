# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Janela própria: a faixa retrátil traz os três botões e, sem o pacote de janela, o lançador cai na janela de antes."""
import sys
import unittest
from unittest import mock

from pandora.nucleo.servidor import janela_propria as j


class JanelaPropria(unittest.TestCase):
    def test_faixa_tem_os_tres_botoes_e_arrasta(self):
        for acao in ("'minimizar'", "'maximizar'", "'fechar'", "api.arrastar()"):
            self.assertIn(acao, j.BARRA_JS)
        self.assertIn("bandeja", j.BARRA_JS)  # o rótulo do fechar avisa que o PANDORA continua na bandeja

    def test_sem_o_pacote_devolve_false_para_abrir_a_janela_de_antes(self):
        with mock.patch.dict(sys.modules, {"webview": None}), mock.patch.object(j, "_trazer_a_que_ja_existe", return_value=False):
            self.assertFalse(j.abrir("http://127.0.0.1:4330/"))

    def test_fechar_do_windows_esconde_e_so_a_bandeja_encerra(self):
        with mock.patch.object(j, "fechar") as esconder, mock.patch.dict(j._estado, {"saindo": False}):
            self.assertFalse(j._ao_fechar())
            esconder.assert_called_once()
        with mock.patch.dict(j._estado, {"saindo": True}):
            self.assertTrue(j._ao_fechar())


if __name__ == "__main__":
    unittest.main()
