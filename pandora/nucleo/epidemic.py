# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Epidemic Sound no PANDORA: voz, música e efeitos pelo servidor MCP oficial da Epidemic.

A chave é a da conta de quem usa (epidemicsound.com/account/api-keys), salva em Conexões
("epidemic_chave") ou na variável EPIDEMIC_SOUND_MCP_API_KEY. Sem chave, o PANDORA segue como antes.
Só rede, arquivo e decodificação com ffmpeg; o processamento pesado continua na placa.
"""
from __future__ import annotations

import json
import os
import random
import threading
import time
from pathlib import Path

import requests

from .config import cfg
from .util import RAIZ, gravar_json, ler_json, log, run_ffmpeg

MCP_URL = "https://www.epidemicsound.com/a/mcp-service/mcp"
PASTA = RAIZ / "biblioteca_audio" / "epidemic"  # musica/<clima>/ e efeitos/, fora do git
PASTA_MUSICA = PASTA / "musica"
PASTA_EFEITOS = PASTA / "efeitos"

_TRAVA = threading.RLock()


class ErroEpidemic(RuntimeError):
    """definitivo=True: não adianta tentar de novo (chave, limite, nada encontrado)."""

    def __init__(self, msg: str, definitivo: bool = False):
        super().__init__(msg)
        self.definitivo = definitivo


# ---------- chave ----------

def chave() -> str:
    return str(cfg().get("epidemic_chave") or os.environ.get("EPIDEMIC_SOUND_MCP_API_KEY") or "").strip()


def som_ligado() -> bool:
    """Música e efeitos vêm da Epidemic? Sim quando há chave e a opção não foi desligada."""
    return cfg().get("epidemic_som", "auto") != "desligado" and bool(chave())


def liberada() -> str | None:
    """None se a Epidemic pode ser usada; senão o motivo, que vira pendência visível."""
    if not chave():
        return "EPIDEMIC_SEM_CHAVE: o Epidemic Sound não tem chave em Conexões → Vozes por API. Ponha a chave ou escolha outra voz."
    return None


def testar() -> dict:
    """Confere a chave listando vozes (não narra nem baixa nada)."""
    try:
        v = vozes()
    except ErroEpidemic as e:
        return {"ok": False, "msg": str(e)}
    minhas = [x["nome"] for x in v if x.get("detalhes") == "sua voz"]
    return {"ok": True, "msg": f"chave aceita · {len(v)} voz(es) em português"
            + (f" · sua voz: {', '.join(minhas)}" if minhas else "")
            + (" · música e efeitos da Epidemic ligados" if som_ligado() else " · música e efeitos desligados")}


# ---------- cliente MCP ----------

class MCP:
    def __init__(self):
        if motivo := liberada():
            raise ErroEpidemic(motivo.split(": ", 1)[-1], True)
        self.chave, self.sessao, self.n = chave(), None, 0
        self._rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                 "clientInfo": {"name": "pandora", "version": "1.0"}})
        self._enviar({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _enviar(self, corpo: dict):
        h = {"Authorization": f"Bearer {self.chave}", "Content-Type": "application/json",
             "Accept": "application/json, text/event-stream", "User-Agent": "PANDORA/1.0"}
        if self.sessao:
            h["Mcp-Session-Id"] = self.sessao
        try:
            r = requests.post(MCP_URL, headers=h, data=json.dumps(corpo).encode(), timeout=120)
        except requests.RequestException as e:
            raise ErroEpidemic(f"sem conexão com a Epidemic ({type(e).__name__})")
        if r.status_code in (401, 403):
            raise ErroEpidemic("a Epidemic recusou a chave (vencida ou apagada): crie outra em epidemicsound.com/account/api-keys", True)
        if r.status_code == 429:
            raise ErroEpidemic("limite da Epidemic atingido por agora: tente mais tarde", True)
        if r.status_code >= 400:
            raise ErroEpidemic(f"a Epidemic respondeu erro {r.status_code}")
        self.sessao = r.headers.get("Mcp-Session-Id") or self.sessao
        texto = r.content.decode("utf-8", "replace").strip()
        if not texto:
            return None
        if texto.startswith("{"):
            return json.loads(texto)
        msg = None  # resposta em eventos (SSE): vale a última linha "data:"
        for linha in texto.splitlines():
            if linha.startswith("data:"):
                try:
                    msg = json.loads(linha[5:].strip())
                except ValueError:
                    pass
        return msg

    def _rpc(self, metodo: str, params: dict):
        self.n += 1
        r = self._enviar({"jsonrpc": "2.0", "id": self.n, "method": metodo, "params": params})
        if r and r.get("error"):
            raise ErroEpidemic(f"a Epidemic recusou o pedido ({str(r['error'])[:200]})")
        return (r or {}).get("result") or {}

    def chamar(self, nome: str, args: dict) -> dict:
        res = self._rpc("tools/call", {"name": nome, "arguments": args})
        texto = "".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
        if res.get("isError"):
            raise ErroEpidemic(f"{nome}: {texto[:200]}")
        if res.get("structuredContent") is not None:
            return res["structuredContent"]
        try:
            return json.loads(texto)
        except ValueError:
            raise ErroEpidemic(f"{nome}: resposta inesperada ({texto[:120]})")


_SESSAO: dict = {}  # shortcut: uma sessão por processo, vale 10 min e é descartada ao falhar; subir se a Epidemic exigir uma por usuário


def sessao() -> MCP:
    with _TRAVA:
        if not _SESSAO or time.monotonic() - _SESSAO["em"] > 600 or _SESSAO["m"].chave != chave():
            _SESSAO.update(m=MCP(), em=time.monotonic())
        return _SESSAO["m"]


def com_tentativas(fazer, esperas=(3, 8, 15)):
    """`fazer(m)` com a sessão aberta; falha que não é definitiva: sessão nova e outra tentativa."""
    for k in range(len(esperas) + 1):
        try:
            return fazer(sessao())
        except ErroEpidemic as e:
            _SESSAO.clear()
            if e.definitivo or k == len(esperas):
                raise
            log(f"  Epidemic falhou ({str(e)[:120]}); tentando de novo em {esperas[k]} s")
            time.sleep(esperas[k])


def _achar(d, campo: str):
    """Primeiro valor de `campo` em qualquer nível (as respostas vêm em {"data": {...}})."""
    if isinstance(d, dict):
        if campo in d:
            return d[campo]
        for v in d.values():
            r = _achar(v, campo)
            if r is not None:
                return r
    return None


def _estado(d) -> dict:
    """O dict que tem "id" e "status", esteja onde estiver na resposta."""
    if isinstance(d, dict):
        if "id" in d and "status" in d:
            return d
        for v in d.values():
            if r := _estado(v):
                return r
    return {}


def _baixar(url: str, destino: Path) -> Path:
    try:
        r = requests.get(url, headers={"User-Agent": "PANDORA/1.0"}, timeout=300)
    except requests.RequestException as e:
        raise ErroEpidemic(f"o download da Epidemic falhou ({type(e).__name__})")
    if r.status_code != 200 or len(r.content) < 1000:
        raise ErroEpidemic(f"o download da Epidemic falhou (HTTP {r.status_code}, {len(r.content)} bytes)")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_name(destino.name + ".part")
    tmp.write_bytes(r.content)
    tmp.replace(destino)
    return destino


# ---------- voz ----------

def idioma_da_voz(entrada: dict | None) -> str:
    """O idioma em que a narração do projeto sai (o da voz; em "Automático" ou sem ele, o do projeto). Sem projeto ou com
    idioma que o programa não sabe nomear: português, como a lista sempre foi."""
    from .idioma_tela import codigo
    from .voz.idioma_fala import do_roteiro  # o idioma da fala: a tabela da tela só conhece 8 e mostrava vozes de português para o resto
    e = entrada or {}
    da_voz = str((e.get("voz_cfg") or {}).get("idioma") or "").lower()
    cod = str((da_voz if da_voz != "auto" else "") or do_roteiro(e) or codigo(e)).lower().split("-")[0]
    return "pt" if cod in ("", "auto", "xx") else cod


def vozes(m: MCP | None = None, idioma: str = "pt") -> list[dict]:
    """Vozes próprias da conta primeiro (a "minha voz"), depois as vozes do catálogo que falam o idioma pedido."""
    m = m or sessao()
    cod = str(idioma).lower().split("-")[0] or "pt"
    minhas = _achar(m.chamar("ListUserGeneratedVoices", {}), "userGeneratedVoices") or {}
    out = [{"id": v["id"], "nome": v.get("title") or "minha voz", "detalhes": "sua voz"} for v in minhas.get("nodes") or []]
    try:
        catalogo = _achar(m.chamar("ListVoices", {"limit": 100}), "nodes") or []
    except ErroEpidemic:
        catalogo = []
    for v in catalogo:
        if any(str(i).lower().startswith(cod) for i in [v.get("languageCode"), *(v.get("languages") or [])]):
            meta = v.get("metadata") or {}
            out.append({"id": v["id"], "nome": v.get("title") or "voz",
                        "detalhes": ", ".join(x for x in (meta.get("gender"), meta.get("location")) if x)[:80],
                        "amostra": v.get("exampleAudioUrl")})
    return out


def gerar_voz(texto: str, destino: Path, voz_id: str | None = None, idioma: str = "pt") -> dict:
    """Gera a locução (MP3) em `destino`. Sem voz escolhida, usa a primeira voz própria da conta."""
    def uma(m: MCP) -> dict:
        voz = voz_id
        if not voz:
            minhas = (_achar(m.chamar("ListUserGeneratedVoices", {}), "userGeneratedVoices") or {}).get("nodes") or []
            if not minhas:
                raise ErroEpidemic("a conta não tem voz própria: escolha uma voz na etapa Voz do projeto", True)
            voz = minhas[0]["id"]
        st = _estado(m.chamar("GenerateVoiceover", {"input": {"voiceId": voz, "text": texto, "languageCode": idioma}}))
        vid = st.get("id")
        if not vid:
            raise ErroEpidemic("a Epidemic não aceitou o texto")
        inicio = time.time()
        while st.get("status") not in ("DONE", "FAILED"):
            if time.time() - inicio > 300:
                raise ErroEpidemic("a Epidemic demorou mais de 5 min para gerar a voz")
            time.sleep(2)
            r = m.chamar("PollVoiceoverGenerationStatus", {"id": vid})
            st = {"status": _achar(r, "status"), "failedReason": _achar(r, "failedReason")}
        if st["status"] == "FAILED":
            raise ErroEpidemic(f"a Epidemic não gerou a voz: {st.get('failedReason')}")
        url = _achar(m.chamar("DownloadVoiceover", {"input": {"id": vid}}), "assetUrl")
        _baixar(url, destino)
        return {"voz_id": voz}
    return com_tentativas(uma)


# ---------- música ----------

MUSICA_BUSCA = {"ambiente": "ambient documentary underscore", "suspense": "suspense tension underscore",
                "terror": "horror dark drone", "epica": "epic cinematic orchestral", "triste": "sad emotional piano",
                "misteriosa": "mysterious investigation", "energia": "driving energetic beat",
                "calma": "calm relaxing", "alegre": "happy playful", "corporativa": "uplifting corporate"}
MUSICAS_POR_CLIMA = 3


def baixar_musica(clima: str, pasta: Path) -> Path | None:
    """Baixa 1 faixa nova do clima para pasta/<clima>/ e anota o nome no creditos.json."""
    def uma(m: MCP) -> Path | None:
        r = m.chamar("SearchRecordings", {"query": {"term": MUSICA_BUSCA[clima]},
                                          "filter": {"vocals": False, "duration": {"min": 90000, "max": 360000}}, "first": 20})
        faixas = [n["recording"] for n in _achar(r, "nodes") or [] if n.get("recording")]
        destino = pasta / clima
        tem = "".join(f.name for f in destino.glob("*.mp3")) if destino.is_dir() else ""
        faixas = [f for f in faixas if f["id"][:8] not in tem]
        if not faixas:
            return None
        f = random.SystemRandom().choice(faixas[:10])
        autor = next((c["artist"]["name"] for c in f.get("credits") or [] if c.get("role") == "MAIN_ARTIST"), "")
        url = _achar(m.chamar("DownloadRecording", {"id": f["id"], "options": {"fileType": "MP3", "stemType": "FULL"}}), "assetUrl")
        titulo = "".join(c for c in f["title"] if c.isalnum() or c in " -_'").strip()[:60] or "faixa"
        arq = _baixar(url, destino / f"{titulo} {f['id'][:8]}.mp3")
        cred = pasta / "creditos.json"
        c = ler_json(cred, {}) or {}
        c[arq.name] = f'"{f["title"]}"' + (f" {autor}" if autor else "") + " (Epidemic Sound)"
        gravar_json(cred, c)
        log(f"  Epidemic Sound: faixa nova de {clima}: {f['title']}")
        return arq
    with _TRAVA:
        return com_tentativas(uma)


# ---------- efeitos sonoros ----------

EFEITO_BUSCA = {"impacto": ("cinematic impact hit", 2.0, False), "baque": ("deep thud", 1.0, False),
                "sopro": ("whoosh transition", 1.0, False), "passada": ("short soft swish", 0.6, False),
                "estalo": ("click snap", 0.5, False), "tique": ("interface tick", 0.3, False),
                "papel": ("paper page turn", 1.0, False), "zumbido": ("electric hum buzz", 1.2, False),
                "subida": ("riser tension", 1.8, True), "sino": ("bell ding", 1.5, False),
                "digitar": ("keyboard typing", 1.2, False), "estatica": ("radio static noise", 1.0, False),
                "estrondo": ("explosion boom", 2.5, False), "trovao": ("thunder clap", 3.0, False),
                "pop": ("pop bubble", 0.4, False), "pop2": ("pop cartoon", 0.4, False), "whoosh": ("fast whoosh", 1.0, False)}


def efeito(nome: str) -> Path | None:
    """WAV do efeito da Epidemic para o som `nome`, baixado uma vez e guardado."""
    if nome not in EFEITO_BUSCA:
        return None
    wav = PASTA_EFEITOS / f"{nome}.wav"
    with _TRAVA:
        if wav.is_file():
            return wav
        termo, dur, do_fim = EFEITO_BUSCA[nome]

        def uma(m: MCP) -> Path:
            r = m.chamar("SearchSoundEffects", {"query": {"term": termo}, "filter": {"duration": {"max": 8000}}, "first": 1})
            nos = _achar(r, "nodes") or []
            if not nos:
                raise ErroEpidemic(f"nenhum efeito para '{termo}'", True)
            s = nos[0]["soundEffect"]
            url = _achar(m.chamar("DownloadSoundEffect", {"id": s["id"], "options": {"fileType": "MP3"}}), "assetUrl")
            mp3 = _baixar(url, PASTA_EFEITOS / f"{nome}.mp3")
            corte = f"silenceremove=start_periods=1:start_threshold=-50dB,atrim=0:{dur},afade=t=out:st={max(0.0, dur - 0.1):.2f}:d=0.1"
            if do_fim:
                corte = f"areverse,silenceremove=start_periods=1:start_threshold=-50dB,atrim=0:{dur},areverse"
            tmp = wav.with_name(f"{nome}.tmp.wav")
            run_ffmpeg(["-i", str(mp3), "-vn", "-af", corte, "-c:a", "pcm_s16le", str(tmp)])
            tmp.replace(wav)
            creditos = PASTA_EFEITOS / "creditos.json"
            c = ler_json(creditos, {}) or {}
            c[wav.name] = f'"{s["title"]}" (Epidemic Sound)'
            gravar_json(creditos, c)
            return wav
        return com_tentativas(uma)


def trocar_efeitos(eventos: list[dict], aviso=None) -> list[dict]:
    """Troca os sons sintetizados pelos da Epidemic quando ligada."""
    if not som_ligado():
        return eventos
    out, falhas = [], {}
    for e in eventos:
        nome = e.get("som")
        if not nome or e.get("arquivo"):
            out.append(e)
            continue
        if nome in falhas:
            continue
        try:
            wav = efeito(nome)
        except (ErroEpidemic, RuntimeError, OSError) as x:
            falhas[nome] = str(x)[:120]
            continue
        if wav is None:
            falhas[nome] = "sem equivalente na tabela"
            continue
        out.append({**e, "arquivo": str(wav)})
    if falhas and aviso:
        aviso("EPIDEMIC_EFEITO", "efeitos que ficaram de fora: " + "; ".join(f"{k} ({v})" for k, v in falhas.items()))
    return out
