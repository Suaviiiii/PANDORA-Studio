# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Sistema fora do Windows (porte Linux): placas, VRAM, trava de arquivo, fontes e abrir pasta.

No Windows estes testes pulam ou conferem o despacho (o comportamento de lá continua o de sempre);
o que vale aqui é o despacho: cada sistema recebe a resposta do seu utilitário, com o mesmo contrato.
"""
import contextlib
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from pandora.nucleo import sistema, util


class TestEscolherPlacaLinux(unittest.TestCase):
    def test_nomes_do_lspci(self):
        """O lspci traz "NVIDIA Corporation AD106 [GeForce RTX 4070 Ti]" (marca antes do nome comercial)."""
        casos = {("NVIDIA Corporation AD106 [GeForce RTX 4070 Ti]",): "nvidia",
                 ("Advanced Micro Devices, Inc. [AMD/ATI] Navi 32 [Radeon Pro W7800 / RX 7800]",): "amd",
                 ("Intel Corporation Meteor Lake-P [Intel UHD Graphics]",): None,
                 ("Advanced Micro Devices, Inc. [AMD/ATI] Navi 32", "NVIDIA Corporation AD106"): "nvidia",
                 (): None}
        for nomes, esperado in casos.items():
            self.assertEqual(util.escolher_placa(nomes), esperado, nomes)


@unittest.skipIf(os.name == "nt", "só o que roda fora do Windows")
class TestPlacasLinux(unittest.TestCase):
    def test_lspci_traz_os_nomes_das_placas(self):
        saida = ("01:00.0 VGA compatible controller: NVIDIA Corporation AD106 [GeForce RTX 4070 Ti]\n"
                 "00:02.0 Display controller: Intel Corporation Raptor Lake-P [UHD Graphics]\n"
                 "02:00.0 Ethernet controller: Realtek RTL8111\n")
        with mock.patch.object(sistema.subprocess, "run", lambda *a, **k: mock.Mock(returncode=0, stdout=saida)):
            self.assertEqual(sistema.placas_linux(), ("NVIDIA Corporation AD106 [GeForce RTX 4070 Ti]",
                                                      "Intel Corporation Raptor Lake-P [UHD Graphics]"))

    def test_sem_lspci_e_sem_sys_nao_levantam(self):
        def falso(cmd, *a, **k):
            raise FileNotFoundError(cmd[0])
        with mock.patch.object(sistema.subprocess, "run", falso), \
                mock.patch.object(sistema.Path, "glob", lambda self, p: iter([])):
            self.assertEqual(sistema.placas_linux(), ())
        # e o util despacha para cá fora do Windows (o nome agora mora importado no util: mocka-se nele)
        with mock.patch("os.name", "posix"), mock.patch.object(util, "placas_linux", lambda: ("nvidia",)):
            self.assertEqual(util.placas(), ("nvidia",))

    def test_vram_livre_pelo_nvidia_smi(self):
        saida = "8192, 2048\n"

        def falso(cmd, *a, **k):
            if "nvidia-smi" in cmd[0]:
                return mock.Mock(returncode=0, stdout=saida)
            raise FileNotFoundError(cmd[0])
        with mock.patch.object(sistema.subprocess, "run", falso):
            self.assertEqual(sistema.vram_livre_linux(), 6144.0)

    def test_vram_sem_nenhuma_ferramenta(self):
        def falso(cmd, *a, **k):
            raise FileNotFoundError(cmd[0])
        with mock.patch.object(sistema.subprocess, "run", falso):
            self.assertIsNone(sistema.vram_livre_linux())


@unittest.skipUnless(os.name == "nt", "no Windows o despacho continua no PowerShell")
class TestPlacasWindowsIntactas(unittest.TestCase):
    def test_despacho_no_windows_vai_ao_powershell(self):
        with mock.patch.object(util, "_placas_windows", lambda: ("AMD Radeon RX 7600",)):
            self.assertEqual(util.placas(), ("AMD Radeon RX 7600",))


class TestTravaArquivo(unittest.TestCase):
    def test_uma_vez_por_arquivo(self):
        """A trava e a fila: o segundo esperando levanta; em sequência, entra de novo na hora."""
        if os.name == "nt":
            return  # msvcrt já é o de sempre; aqui vale a travagem em fcntl
        with tempfile.TemporaryDirectory() as pasta:
            arq = Path(pasta) / "trava"
            erros = []
            with util.trava_arquivo(arq):
                def tentar():
                    try:
                        with mock.patch.object(util.time, "sleep", lambda *a: None):
                            with util.trava_arquivo(arq):
                                pass
                    except OSError:
                        erros.append(1)
                t = threading.Thread(target=tentar)
                t.start()
                t.join()
            self.assertEqual(erros, [1])
            with util.trava_arquivo(arq):  # solta e entra de novo na hora
                pass


class TestAbrirPasta(unittest.TestCase):
    def test_windows_usa_startfile(self):
        chamadas = []
        with mock.patch("os.name", "nt"), mock.patch.object(util.os, "startfile", lambda s: chamadas.append(s), create=True):
            self.assertTrue(util.abrir_pasta("C:\\x"))
        self.assertEqual(chamadas, ["C:\\x"])

    @unittest.skipIf(os.name == "nt", "fora do Windows")
    def test_linux_usa_xdg_open(self):
        """Só confere o comando montado: nada abre de verdade na máquina do teste."""
        with mock.patch.object(sistema, "shutil") as sh, mock.patch.object(sistema.subprocess, "Popen") as abrir:
            sh.which.return_value = "/usr/bin/xdg-open"
            self.assertTrue(util.abrir_pasta("/tmp"))
            abrir.assert_called_once()
        with mock.patch.object(sistema, "shutil") as sh, mock.patch.object(sistema.subprocess, "Popen") as abrir:
            sh.which.return_value = None
            self.assertFalse(util.abrir_pasta("/tmp"))
            abrir.assert_not_called()


class TestFonte(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "o caminho das fontes é do Windows: só prova lá")
    def test_windows_devolve_da_pasta_de_fontes(self):
        with mock.patch.dict(os.environ, {"WINDIR": "C:\\Windows"}):
            self.assertEqual(util.fonte(["nome_que_nao_existe.ttf"]), "C:\\Windows\\Fonts\\arial.ttf")

    @unittest.skipIf(os.name == "nt", "fora do Windows")
    def test_linux_usa_o_fontconfig_e_devolve_arquivo_real(self):
        with tempfile.TemporaryDirectory() as pasta:
            falso = Path(pasta) / "DejaVuSans.ttf"
            falso.write_bytes(b"")
            with mock.patch.object(sistema.subprocess, "run",
                                   lambda *a, **k: mock.Mock(returncode=0, stdout=str(falso))):
                self.assertEqual(util.fonte(["ariblk.ttf"]), str(falso))

    @unittest.skipIf(os.name == "nt", "fora do Windows")
    def test_linux_sem_fonte_nenhuma_devolve_vazio(self):
        def falso(cmd, *a, **k):
            raise FileNotFoundError(cmd[0])
        with mock.patch.object(sistema.subprocess, "run", falso), \
                mock.patch.object(sistema.Path, "rglob", lambda self, p: iter([])):
            self.assertEqual(util.fonte(["arial.ttf"]), "")


class TestPythonGpuPadrao(unittest.TestCase):
    def test_cada_sistema_tem_o_seu(self):
        from pandora.nucleo.config import python_gpu_padrao
        with mock.patch("os.name", "nt"):
            self.assertTrue(python_gpu_padrao().replace("\\", "/").endswith("Scripts/python.exe"))
        with mock.patch("os.name", "posix"):
            self.assertTrue(python_gpu_padrao().replace("\\", "/").endswith("bin/python"))


class TestHwaccel(unittest.TestCase):
    def test_windows_decodifica_pela_placa(self):
        with mock.patch("os.name", "nt"), mock.patch("pandora.nucleo.pc_fraco.ligado", lambda: False):
            self.assertEqual(util._hwaccel_args(), ["-hwaccel", "d3d11va", "-hwaccel_output_format", "d3d11"])

    def test_fora_do_windows_nada_por_enquanto(self):
        with mock.patch("os.name", "posix"):
            self.assertEqual(util._hwaccel_args(), [])


class TestCodificadorLinux(unittest.TestCase):
    @contextlib.contextmanager
    def _com(self, cfg_extra=None):
        with mock.patch.dict(os.environ, {"PANDORA_PLACA": "amd"}), \
                mock.patch("pandora.nucleo.config.cfg", lambda: cfg_extra or {}), \
                mock.patch.object(util, "exigir_placa", lambda: "amd"):
            yield

    def test_amd_grava_pelo_vaapi(self):
        with self._com():
            self.assertEqual(util.codificador(), ["-vaapi_device", "/dev/dri/renderD128", "-vf", "format=nv12,hwupload",
                                                  "-c:v", "av1_vaapi"])
            self.assertEqual(util.codificador("hevc"), util.codificador())  # o hardware dela é o AV1 nos dois

    def test_sem_hardware_o_instalador_grava_cpu_com_consentimento(self):
        with self._com({"codificador_linux": "cpu"}):
            self.assertEqual(util.codificador()[:2], ["-c:v", "libx264"])

    def test_nvidia_linux_continua_nvenc(self):
        with mock.patch.dict(os.environ, {"PANDORA_PLACA": "nvidia"}), \
                mock.patch("pandora.nucleo.config.cfg", lambda: {}), mock.patch.object(util, "exigir_placa", lambda: "nvidia"):
            self.assertEqual(util.codificador()[:2], ["-c:v", "h264_nvenc"])

    def test_dicionario_de_placas_por_sistema(self):
        with mock.patch("os.name", "nt"):
            self.assertIs(util.placas_de(), util.PLACAS)
        with mock.patch("os.name", "posix"):
            self.assertIs(util.placas_de(), util.PLACAS_LINUX)


class TestCamadaRegistro(unittest.TestCase):
    """A camada de compatibilidade do winreg: fora do Windows, cada consulta dá a resposta real do Linux."""

    def test_sem_modulo_fora_do_windows(self):
        with mock.patch("os.name", "posix"):
            self.assertIsNone(sistema.winreg())

    @unittest.skipIf(os.name == "nt", "fora do Windows")
    def test_pasta_downloads_pelo_xdg(self):
        def falso(cmd, *a, **k):
            return mock.Mock(returncode=0, stdout="/mnt/otherdisk/Transferências\n")
        with mock.patch.object(sistema.subprocess, "run", falso):
            self.assertEqual(sistema.pasta_downloads_linux(), Path("/mnt/otherdisk/Transferências"))

    @unittest.skipIf(os.name == "nt", "fora do Windows")
    def test_pasta_downloads_quando_o_xdg_nao_sabe(self):
        def falso(cmd, *a, **k):
            raise FileNotFoundError("xdg-user-dir")
        with mock.patch.object(sistema.subprocess, "run", falso), \
                mock.patch.object(sistema.Path, "read_text", lambda self, *a, **k: "XDG_DOWNLOAD_DIR=\"$HOME/Baixados\"\n"):
            self.assertEqual(sistema.pasta_downloads_linux(), Path.home() / "Baixados")

    @unittest.skipIf(os.name == "nt", "fora do Windows")
    def test_processador_pelo_proc(self):
        with mock.patch.object(sistema.Path, "read_text",
                               lambda self, *a, **k: "processor\t: 0\nmodel name\t: AMD Ryzen 7 5700X\nflags\t: fpu"):
            self.assertEqual(sistema.nome_do_processador(), "AMD Ryzen 7 5700X")

    @unittest.skipIf(os.name == "nt", "fora do Windows")
    def test_usos_do_winreg_nao_quebram_a_tela(self):
        from pandora.nucleo import ia_aplicativos
        from pandora.nucleo.servidor import navegador_pc, web
        self.assertEqual(ia_aplicativos._pacotes("OpenAI.Codex_"), [])  # a Loja é do Windows: vazio, nunca erro
        self.assertEqual(navegador_pc._progid(), "")
        self.assertEqual(navegador_pc._exe_app_paths("msedge.exe"), "")
        self.assertTrue(web._config_publica()["pasta_downloads_efetiva"])  # a rota inteira abre


class TestCamadasNovas(unittest.TestCase):
    def test_mcp_comando_do_venv_de_cada_sistema(self):
        from pandora.nucleo.servidor import rotas_ia_guia
        with mock.patch("os.name", "posix"):
            exe, _ = rotas_ia_guia.comando()
            self.assertTrue(exe.replace("\\", "/").endswith("bin/python"))
        with mock.patch("os.name", "nt"):
            exe, _ = rotas_ia_guia.comando()
            self.assertTrue(exe.replace("\\", "/").endswith("Scripts/python.exe"))

    @unittest.skipIf(os.name == "nt", "fora do Windows")
    def test_login_da_ia_numa_janela_de_terminal(self):
        from pandora.nucleo.servidor import rotas_inteligencia
        with mock.patch("shutil.which", lambda n: "/usr/bin/konsole" if n == "konsole" else None):
            j = rotas_inteligencia._com_no_terminal(["claude"])
            self.assertEqual(j, ["/usr/bin/konsole", "-e", "claude"])
        with mock.patch("shutil.which", lambda n: None):
            self.assertIsNone(rotas_inteligencia._com_no_terminal(["claude"]))
        # o claude de Windows vira o binário direto no Linux (sem o cmd /k, que é de Windows)
        self.assertEqual(rotas_inteligencia.comando_login("claude", "/usr/bin/claude"), ["/usr/bin/claude"])


if __name__ == "__main__":
    unittest.main()
