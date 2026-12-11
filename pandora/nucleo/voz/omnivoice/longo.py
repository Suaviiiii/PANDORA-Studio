# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Texto longo do OmniVoice: porte do sistema do VozLab (long_jobs + long_generation + revisão Whisper).

- Manifesto no disco (manifesto.json na pasta do trabalho): cada bloco pronto é gravado com flush físico antes do
  próximo. Faltou luz ou o programa fechou: gerar de novo o MESMO texto com a MESMA voz e ajustes continua de onde
  parou (só os blocos pendentes são feitos).
- Bloco que falha no motor (queda, erro): tenta de novo até 3 vezes, religando o motor se ele caiu.
- Revisão (escolha do trabalho): o Whisper ouve cada bloco logo depois de gerado; reprovado, é refeito com semente
  nova (semente + k * 10000), no máximo 2 vezes, e fica a MELHOR versão (nunca troca por uma pior). No fim, blocos
  fora da curva do próprio trabalho são marcados para ouvir (mediana + 2 x desvio robusto). Mesmas regras do VozLab.
"""
from __future__ import annotations

import json
import os
import queue
import subprocess
import threading
import time
from pathlib import Path
from typing import Callable

import numpy as np

from ...util import PROGRAMA, RAIZ, acusar_memoria_voz, exigir_placa, log, python_gpu, sha
from . import motor, revisao

TENTATIVAS_MOTOR = 3


class Cancelado(Exception):
    pass


def _gravar(caminho: Path, dados: dict) -> None:
    """JSON atômico com flush físico: depois de uma queda de luz o manifesto está inteiro (o velho ou o novo)."""
    tmp = caminho.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, caminho)


def _gravar_audio(caminho: Path, onda: np.ndarray, sr: int) -> None:
    import soundfile as sf

    tmp = caminho.with_name(caminho.stem + ".tmp.wav")
    sf.write(str(tmp), np.asarray(onda, dtype=np.float32), sr, subtype="PCM_16")
    with open(tmp, "rb+") as f:
        os.fsync(f.fileno())
    os.replace(tmp, caminho)


OUVINTE_ABRIR_S = 600  # carregar o Whisper na placa leva segundos; 10 min sem "pronto" é placa ou driver travado
OUVINTE_BLOCO_S = 120  # ouvir um bloco de ~20 s leva poucos segundos na placa


class Ouvinte:
    """Whisper na GPU (gpu/revisor_gpu.py) aberto durante o trabalho; sai no fim (libera a placa).
    Prazo para abrir e para cada bloco (auditoria 11/12: o revisor pendurado prendia a narração sem fim). Estourou: fica
    desligado até o fim deste texto e os blocos seguintes saem sem revisão, com o aviso no manifesto."""

    def __init__(self, modelo: str):
        self.modelo, self.proc, self._fila, self.desligado = modelo, None, None, False

    def _abrir(self):
        exigir_placa()  # placa fora do mínimo: falha na hora
        env = dict(os.environ, PYTHONIOENCODING="utf-8", TRANSFORMERS_VERBOSITY="error", PYTHONWARNINGS="ignore",
                   HF_HUB_DISABLE_SYMLINKS_WARNING="1")
        self.proc = subprocess.Popen([python_gpu(), str(PROGRAMA / "gpu" / "revisor_gpu.py"), self.modelo], env=env,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     text=True, encoding="utf-8", creationflags=0x08000000 if os.name == "nt" else 0)
        self._fila = None  # a fila do revisor anterior (que fechou sozinho) não vale para este
        if '"pronto"' not in self._linha(OUVINTE_ABRIR_S):
            self.fechar()
            raise RuntimeError("o Whisper do revisor não abriu na GPU (veja se há memória livre na placa)")
        log(f"  revisor Whisper ({self.modelo}) carregado na GPU")

    def _linha(self, prazo: float = OUVINTE_BLOCO_S) -> str:
        """A próxima linha JSON do revisor: o ROCm às vezes solta avisos soltos na saída ("[WARNING] offload-arch…") antes.
        A saída é lida numa linha de execução à parte, para o prazo valer mesmo com o revisor mudo."""
        if self._fila is None:
            self._fila = queue.Queue()

            def ler(saida, fila):
                for linha in saida:
                    fila.put(linha)
                fila.put(None)  # saída acabou = o revisor fechou
            threading.Thread(target=ler, args=(self.proc.stdout, self._fila), daemon=True).start()
        limite = time.monotonic() + prazo
        while True:
            try:
                linha = self._fila.get(timeout=max(0.0, limite - time.monotonic()))
            except queue.Empty:
                self.fechar()
                self.desligado = True
                log(f"  revisor Whisper sem resposta em {prazo:.0f} s: desligado; os próximos blocos saem sem revisão")
                raise RuntimeError(f"o revisor Whisper não respondeu em {prazo:.0f} s e foi desligado neste texto") from None
            if linha is None:
                return ""
            if linha.lstrip().startswith("{"):
                return linha

    def ouvir(self, wav: Path, idioma: str) -> tuple[str, float | None]:
        if self.desligado:  # não reabre a cada bloco: cada tentativa custaria mais 10 min de espera
            raise RuntimeError("o revisor Whisper foi desligado depois de não responder")
        if self.proc is None or self.proc.poll() is not None:
            self._abrir()
        self.proc.stdin.write(json.dumps({"wav": str(wav), "idioma": idioma}) + "\n")
        self.proc.stdin.flush()
        r = json.loads(self._linha() or '{"erro": "o revisor fechou"}')
        if r.get("erro"):
            raise RuntimeError(f"revisor: {r['erro']}")
        return r.get("transcricao") or "", r.get("p_idioma")

    def fechar(self):
        if self.proc and self.proc.poll() is None:
            self.proc.kill()
        self.proc, self._fila = None, None


def chave(texto: str, base: dict, semente, pausas, escolha: dict) -> str:
    """O mesmo pedido de novo cai na mesma pasta: é isso que permite continuar de onde parou."""
    return sha(json.dumps({"texto": texto, "base": {k: v for k, v in base.items() if k != "pedido_id"},
                           "semente": semente, "pausas": pausas, "revisao": escolha}, sort_keys=True, ensure_ascii=False))[:20]


def executar(pasta: Path, blocos: list, base: dict, semente, idioma: str, escolha: dict, cfg: dict,
             gerar: Callable[[str, int | None, str], tuple[np.ndarray, int]], cancelar: threading.Event,
             progresso: Callable[[dict], None], gerar_lote: Callable | None = None) -> tuple[list, list, int, dict]:
    """Gera (ou retoma) os blocos. Devolve (ondas em ordem, tipos, sr, manifesto).
    Com gerar_lote, a 1ª tentativa de cada bloco já gera o próximo bloco pendente junto (2 na mesma passada da GPU);
    as refações da revisão continuam uma por vez."""
    import soundfile as sf

    pasta.mkdir(parents=True, exist_ok=True)
    arq = pasta / "manifesto.json"
    man = None
    if arq.exists():
        try:
            man = json.loads(arq.read_text(encoding="utf-8"))
        except ValueError:
            man = None  # manifesto ilegível: recomeça
    if not man or [b["texto"] for b in man["blocos"]] != [b.text for b in blocos]:
        man = {"versao": 1, "criado": time.strftime("%Y-%m-%d %H:%M"), "estado": "em_andamento", "revisao_escolha": escolha,
               "blocos": [{"idx": i, "texto": b.text, "tipo": b.boundary_type,
                           "semente": (semente + i - 1) if semente is not None else None, "estado": "pendente"}
                          for i, b in enumerate(blocos, 1)]}
    prontos = [b for b in man["blocos"] if b["estado"] == "pronto" and (pasta / b["arquivo"]).exists()]
    if prontos and len(prontos) < len(man["blocos"]):
        log(f"  texto longo: retomando ({len(prontos)} de {len(man['blocos'])} blocos já prontos)")
    man["estado"] = "em_andamento"
    _gravar(arq, man)
    progresso({"blocos_prontos": len(prontos), "blocos_total": len(man["blocos"])})  # retomada já mostra o que estava pronto
    par = revisao.config_revisao(cfg)
    revisar = bool(escolha.get("revisar"))
    sotaque = bool(escolha.get("voz_com_sotaque"))
    refazer = bool(escolha.get("refazer_sozinho")) and not sotaque and revisar
    ouvinte = Ouvinte(par["modelo"] if "/" in par["modelo"] else f"openai/whisper-{par['modelo']}") if revisar else None

    def gerar_com_retentativa(texto: str, s, pid: str):
        for n in range(1, TENTATIVAS_MOTOR + 1):
            if cancelar.is_set():
                raise Cancelado()
            try:
                return gerar(texto, s, pid)
            except Cancelado:
                raise
            except Exception as e:
                acusar_memoria_voz(str(e))
                if n == TENTATIVAS_MOTOR:
                    raise
                log(f"  bloco falhou no motor ({str(e)[:120]}); tentando de novo ({n}/{TENTATIVAS_MOTOR - 1})")
                time.sleep(3 * n)
                motor.garantir_ligado()

    adiantado: dict = {}  # idx -> (onda, sr) gerado junto com o bloco anterior

    def primeira(b: dict, s, pid: str):
        if b["idx"] in adiantado:
            return adiantado.pop(b["idx"])
        prox = next((x for x in man["blocos"] if x["idx"] > b["idx"] and x["idx"] not in adiantado
                     and not (x["estado"] == "pronto" and (pasta / x.get("arquivo", "")).is_file())), None)
        if gerar_lote is None or prox is None:
            return gerar_com_retentativa(b["texto"], s, pid)
        try:
            ondas_l, sr_l = gerar_lote([b["texto"], prox["texto"]], s, pid)
        except Cancelado:
            raise
        except Exception as e:  # o lote falhou: segue um por vez (nada se perde)
            acusar_memoria_voz(str(e))
            log(f"  lote de 2 blocos falhou ({str(e)[:120]}); gerando um por vez")
            return gerar_com_retentativa(b["texto"], s, pid)
        adiantado[prox["idx"]] = (ondas_l[1], sr_l)
        return ondas_l[0], sr_l

    try:
        for b in man["blocos"]:
            if b["estado"] == "pronto" and (pasta / b["arquivo"]).exists():
                continue
            if cancelar.is_set():
                raise Cancelado()
            destino = pasta / f"bloco_{b['idx']:03d}.wav"
            if "semente_usada" in b:  # já foi gerado e voltou (pendente ou .wav apagado): a mesma semente daria o mesmo som
                # 18/11: sem semente (None) o motor recém-aberto sorteia igual e o bloco 2 perdeu a mesma frase 2x;
                # mesma conta do painel.refazer, então pedir pelos dois lados não soma duas vezes
                b["semente"] = (b.pop("semente_usada") or 0) + 7919
            tentativas, k = [], 0
            while True:
                s = b["semente"] if k == 0 or b["semente"] is None else b["semente"] + k * int(par["salto_semente"])
                pid = f"{pasta.name}_{b['idx']}_{k}"
                onda, sr = primeira(b, s, pid) if k == 0 else gerar_com_retentativa(b["texto"], s, pid)
                if not revisar:
                    tentativas.append({"onda": onda, "sr": sr, "semente": s, "nota": 0})
                    break
                tmp = pasta / f"ouvir_{b['idx']:03d}_{k}.wav"
                _gravar_audio(tmp, onda, sr)
                try:
                    transcricao, p_idioma = ouvinte.ouvir(tmp, idioma)
                    av = revisao.avaliar(b["texto"], transcricao, idioma, p_idioma, sotaque, par)
                except RuntimeError as e:  # o revisor falhou: o bloco segue sem revisão, com aviso no manifesto
                    acusar_memoria_voz(str(e))
                    av = {"wer": 0.0, "cobertura": 1.0, "motivos": [], "aprovado": True, "nota": 0.0, "erro_revisor": str(e)[:200]}
                    transcricao, p_idioma = "", None
                finally:
                    tmp.unlink(missing_ok=True)
                tentativas.append({"onda": onda, "sr": sr, "semente": s, **av, "transcricao": transcricao[:400],
                                   "p_idioma": None if p_idioma is None else round(p_idioma, 3)})
                if av["aprovado"] or not refazer or k >= par["max_tentativas_extra"]:
                    break
                k += 1
                log(f"  bloco {b['idx']} reprovado ({'; '.join(av['motivos'])}): refazendo com outra semente")
            escolhida = min(range(len(tentativas)), key=lambda i: tentativas[i]["nota"])  # índice: comparar dicts com áudio (numpy) dá erro
            melhor = tentativas[escolhida]
            _gravar_audio(destino, melhor["onda"], melhor["sr"])
            b.update(estado="pronto", arquivo=destino.name, semente_usada=melhor["semente"],
                     duracao=round(len(melhor["onda"]) / melhor["sr"], 2))
            if revisar:
                b["revisao"] = {**{c: melhor.get(c) for c in ("wer", "cobertura", "motivos", "aprovado", "transcricao",
                                                               "p_idioma", "erro_revisor")},
                                "tentativas": [{"semente": t["semente"], "wer": t.get("wer"), "motivos": t.get("motivos")}
                                               for t in tentativas],
                                "escolhida": escolhida, "refeito": len(tentativas) > 1, "voz_com_sotaque": sotaque}
            man["atualizado"] = time.strftime("%Y-%m-%d %H:%M:%S")
            _gravar(arq, man)
            progresso({"blocos_prontos": sum(1 for x in man["blocos"] if x["estado"] == "pronto"),
                       "blocos_total": len(man["blocos"])})
    except Cancelado:
        man["estado"] = "cancelado"
        _gravar(arq, man)
        raise
    except Exception as e:
        man.update(estado="interrompido", erro=str(e)[:300])  # gerar de novo continua daqui
        _gravar(arq, man)
        raise
    finally:
        if ouvinte:
            ouvinte.fechar()
    if revisar:
        revs = {b["idx"]: b["revisao"] for b in man["blocos"] if b.get("revisao")}
        man["revisao_resumo"] = revisao.marcar_para_ouvir(revs, par)
        for b in man["blocos"]:
            if b["idx"] in revs:
                b["revisao"] = revs[b["idx"]]
    man["estado"] = "concluido"
    _gravar(arq, man)
    ondas, tipos, sr = [], [], 24000
    for b in man["blocos"]:
        onda, sr = sf.read(str(pasta / b["arquivo"]), dtype="float32")
        ondas.append(onda.mean(axis=1) if onda.ndim > 1 else onda)
        tipos.append(b["tipo"])
    return ondas, tipos, sr, man
