// PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
// SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
/* ============================================================================
   PANDORA Hub — background (service worker)
   Orquestra a fila, guarda as opções por site, digita/clica via chrome.debugger
   quando o site ignora eventos sintéticos (Flow, Dreamina) e captura a resposta
   `batchexecute` do Flow para amarrar cada mídia ao próprio prompt.
   A conversa com o PANDORA (pedidos, entrega, avisos) mora toda em pandora.js.
   ============================================================================ */

importScripts("adapters.js", "pandora.js");

// espera entre envios: sorteada entre X e Y s que a pessoa escolhe (padrão do estúdio), nunca abaixo de 15 s;
// abaixo de 30 s só anda com "Estou ciente". Limite por imagem 2,5 min; vídeo 15 min. Pausa a cada 30 entregas seguidas.
const ESPERA_MIN_S = 15, ESPERA_AVISO_S = 30, TENTATIVAS = 3, FALHAS_PARA_PARAR = 3, RECUSAS_PARA_PARAR = 8;
// no Flow: sem a aba do projeto o pedido gastava as 3 tentativas em segundos e a fila parava
const SEM_PROJETO = "Abra o Flow dentro de um projeto, neste navegador. A extensão segue sozinha quando a aba do projeto estiver aberta.";
// as paradas que a extensão faz sozinha (3 falhas, pausa de segurança): o Continuar do PANDORA também as tira
const PAROU = /^(?:\d+ pedidos seguidos sem resultado|\d+ prompts seguidos recusados|Pausa de segurança)/;
const DEFAULTS = {
  delayMin: 30,
  delayMax: 45,
  timeout: 150000,
  autoDownload: true,
  newChat: false,
  useActiveTab: true,
  useDebugger: true,
  safetyEvery: 30,
  cienteCurto: false,
  atenderPandora: false,   // atender o PANDORA = enviar sozinho, um por vez (desligado de fábrica)
  pandoraSite: "flow",
  pandoraProjeto: ""
};
const esperaMin = (st) => Math.max(ESPERA_MIN_S, Number(st.delayMin) || DEFAULTS.delayMin);
const esperaMax = (st) => Math.max(esperaMin(st), Number(st.delayMax) || DEFAULTS.delayMax);
const liberado = (st) => esperaMin(st) >= ESPERA_AVISO_S || st.cienteCurto === true;

const STATE_KEY = "asState";
const SETTINGS_KEY = "asSettings";
const SITE_OPTS_KEY = "asSiteOptions";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
// um ler-alterar-gravar do estado por vez (a gravação velha não desfaz a nova)
let cadeiaEstado = Promise.resolve();
const travar = (fn) => { const p = cadeiaEstado.then(fn); cadeiaEstado = p.catch(() => {}); return p; };
// mantém os últimos 50 pedidos terminados; o storage não cresce sem fim
function podar(q) {
  const fim = q.filter((j) => j.status === "done" || j.status === "error").sort((a, b) => (a.endedAt || 0) - (b.endedAt || 0));
  const sai = new Set(fim.slice(0, Math.max(0, fim.length - 50)));
  return q.filter((j) => !sai.has(j));
}
let seq = 0;
const uid = () => Date.now().toString(36) + (seq++).toString(36);

async function getSettings() {
  const got = await chrome.storage.local.get(SETTINGS_KEY);
  return { ...DEFAULTS, ...(got[SETTINGS_KEY] || {}) };
}

async function getSiteOptionsAll() {
  const got = await chrome.storage.local.get(SITE_OPTS_KEY);
  const saved = got[SITE_OPTS_KEY] || {};
  const out = {};
  for (const s of AS_SITES) {
    out[s.id] = { ...asDefaultSiteOptions(s), ...(saved[s.id] || {}) };
  }
  return out;
}

async function setSiteOptions(siteId, patch) {
  const got = await chrome.storage.local.get(SITE_OPTS_KEY);
  const all = got[SITE_OPTS_KEY] || {};
  const site = asSiteById(siteId);
  all[siteId] = { ...asDefaultSiteOptions(site), ...(all[siteId] || {}), ...(patch || {}) };
  await chrome.storage.local.set({ [SITE_OPTS_KEY]: all });
  notificar();
  return all[siteId];
}

async function getState() {
  const got = await chrome.storage.local.get(STATE_KEY);
  return got[STATE_KEY] || { running: false, pausedReason: "", streak: 0, queue: [], currentId: null };
}

async function setState(s) {
  await chrome.storage.local.set({ [STATE_KEY]: s });
  notificar();
}

function notificar() {
  chrome.runtime.sendMessage({ type: "as:stateChanged" }).catch(() => {});
}

/* ------------------------------------------------------------------ *
 *  chrome.debugger — digitação e clique reais + rede do Flow
 *  (mesma técnica provada na extensão 0.5.2 do PANDORA)
 * ------------------------------------------------------------------ */

const LIGADAS = new Set();
const PEDIDOS_REDE = new Map();
const DO_FLOW = /^https:\/\/(?:[\w-]+\.)*(?:google\.com|googleapis\.com|google|googleusercontent\.com)\//;

async function ligarDebugger(tabId) {
  if (LIGADAS.has(tabId)) return;
  try {
    await chrome.debugger.attach({ tabId }, "1.3");
  } catch (e) {
    const msg = String((e && e.message) || e);
    if (!msg.includes("already attached")) throw e;
  }
  LIGADAS.add(tabId);
  await chrome.debugger.sendCommand({ tabId }, "Network.enable", {}).catch(() => {});
}

// solta o depurador (some a faixa amarela e para de gravar a rede)
async function desligarTodos() {
  // getTargets vale mesmo se o service worker foi morto e o Set voltou vazio
  const alvos = await chrome.debugger.getTargets().catch(() => []);
  for (const t of alvos) if (t.attached && t.tabId) await chrome.debugger.detach({ tabId: t.tabId }).catch(() => {});
  LIGADAS.clear();
  PEDIDOS_REDE.clear();
}

if (chrome.debugger) {
  chrome.debugger.onDetach.addListener((source) => {
    if (source && source.tabId !== undefined) LIGADAS.delete(source.tabId);
  });

  chrome.debugger.onEvent.addListener((source, method, params) => {
    const tabId = source.tabId;
    if (
      method === "Network.requestWillBeSent" &&
      DO_FLOW.test(params.request.url) &&
      !/\.(?:js|css|woff2?|ico|svg)(?:\?|$)/.test(params.request.url)
    ) {
      PEDIDOS_REDE.set(params.requestId, {
        tabId,
        quando: Date.now(),
        metodo: params.request.method,
        url: params.request.url.slice(0, 400)
      });
    } else if (method === "Network.responseReceived" && PEDIDOS_REDE.has(params.requestId)) {
      Object.assign(PEDIDOS_REDE.get(params.requestId), {
        status: params.response.status,
        mime: params.response.mimeType
      });
    } else if (method === "Network.loadingFailed") {
      PEDIDOS_REDE.delete(params.requestId);
    } else if (method === "Network.loadingFinished" && PEDIDOS_REDE.has(params.requestId)) {
      const r = PEDIDOS_REDE.get(params.requestId);
      PEDIDOS_REDE.delete(params.requestId);
      r.bytes = params.encodedDataLength || 0;
      const isText = /json|text|protobuf/.test(r.mime || "") && r.bytes < 4_000_000;
      if (!isText) return pandoraRede(r);
      chrome.debugger
        .sendCommand({ tabId }, "Network.getResponseBody", { requestId: params.requestId })
        .then((b) => {
          if (!b || b.base64Encoded || !b.body) return pandoraRede({ ...r, resposta: b && b.base64Encoded ? "(binário)" : "" });
          pandoraRede({ ...r, resposta: String(b.body).slice(0, 6000) });
          if (!/batchexecute/.test(r.url)) return;
          chrome.tabs
            .sendMessage(tabId, {
              type: "as:flowNet",
              url: r.url,
              body: String(b.body).slice(0, 350_000)
            })
            .catch(() => {});
        })
        .catch(() => pandoraRede(r));
    }
  });
}

chrome.tabs.onRemoved.addListener((tabId) => LIGADAS.delete(tabId));

const cdp = (tabId, method, params) => chrome.debugger.sendCommand({ tabId }, method, params);

async function cdpClicar(tabId, x, y) {
  const rx = Math.round(+x);
  const ry = Math.round(+y);
  await cdp(tabId, "Input.dispatchMouseEvent", { type: "mouseMoved", x: rx, y: ry, button: "none", buttons: 0 });
  await sleep(50);
  await cdp(tabId, "Input.dispatchMouseEvent", { type: "mousePressed", x: rx, y: ry, button: "left", buttons: 1, clickCount: 1 });
  await sleep(70);
  await cdp(tabId, "Input.dispatchMouseEvent", { type: "mouseReleased", x: rx, y: ry, button: "left", buttons: 0, clickCount: 1 });
}

async function cdpDigitar(tabId, texto) {
  await cdp(tabId, "Input.dispatchKeyEvent", {
    type: "rawKeyDown",
    key: "a",
    code: "KeyA",
    windowsVirtualKeyCode: 65,
    modifiers: 2,
    commands: ["selectAll"]
  });
  await cdp(tabId, "Input.dispatchKeyEvent", {
    type: "keyUp",
    key: "a",
    code: "KeyA",
    windowsVirtualKeyCode: 65,
    modifiers: 2
  });
  await cdp(tabId, "Input.dispatchKeyEvent", {
    type: "rawKeyDown",
    key: "Backspace",
    code: "Backspace",
    windowsVirtualKeyCode: 8
  });
  await cdp(tabId, "Input.dispatchKeyEvent", {
    type: "keyUp",
    key: "Backspace",
    code: "Backspace",
    windowsVirtualKeyCode: 8
  });
  await cdp(tabId, "Input.insertText", { text: String(texto || "") });
}

async function tratarCdp(msg, tabId) {
  if (tabId == null) return { ok: false, error: "não achei a aba do site aberta" };
  try {
    await ligarDebugger(tabId);
    if (msg.type === "as:cdp:click") {
      await cdpClicar(tabId, msg.x, msg.y);
      return { ok: true };
    }
    if (msg.type === "as:cdp:text") {
      await cdpClicar(tabId, msg.x, msg.y);
      await sleep(140);
      await cdpDigitar(tabId, msg.text);
      return { ok: true };
    }
    return { ok: false, error: "a extensão pediu algo que ela não sabe fazer no site" };
  } catch (e) {
    return { ok: false, error: String((e && e.message) || e) };
  }
}

/* ------------------------------------------------------------------ *
 *  Aba do site
 * ------------------------------------------------------------------ */

function padroes(adapter) {
  if (!adapter.hosts || !adapter.hosts.length) return [];
  const out = [];
  for (const h of adapter.hosts) {
    out.push(`*://${h}/*`, `*://*.${h}/*`);
  }
  return out;
}

async function acharAba(adapter) {
  const patterns = padroes(adapter);
  if (!patterns.length) return null;
  try {
    const tabs = await chrome.tabs.query({ url: patterns });
    // site com projeto (Flow, Dreamina): a aba do projeto aberto vale mais que qualquer outra do mesmo site
    return (adapter.keepProjectUrl && tabs.find((t) => /\/project\//.test(t.url || ""))) || tabs[0] || null;
  } catch {
    return null;
  }
}

function aguardarCarregar(tabId, timeout = 45000) {
  return new Promise((resolve) => {
    let pronto = false;
    const fim = () => {
      if (pronto) return;
      pronto = true;
      clearTimeout(timer);
      chrome.tabs.onUpdated.removeListener(listener);
      resolve();
    };
    const timer = setTimeout(fim, timeout);
    function listener(id, info) {
      if (id === tabId && info.status === "complete") fim();
    }
    chrome.tabs.onUpdated.addListener(listener);
  });
}

async function abrirOuReusar(adapter, settings) {
  let tab = await acharAba(adapter);

  // No Flow e no Dreamina o prompt vive dentro de /project/<id>: navegar para a home fecharia o projeto.
  if (tab && settings.newChat && adapter.home && !adapter.keepProjectUrl) {
    const promessa = aguardarCarregar(tab.id);
    await chrome.tabs.update(tab.id, { url: adapter.home, active: settings.useActiveTab });
    await promessa;
    await sleep(1200);
    return tab;
  }

  // shortcut: só o Flow é conferido; a URL de projeto do Dreamina não foi provada
  if (adapter.id === "flow" && !(tab && /\/project\//.test(tab.url || ""))) throw Object.assign(new Error(SEM_PROJETO), { semProjeto: true });

  if (!tab) {
    if (!adapter.home) throw new Error("site sem URL inicial — abra a página manualmente");
    tab = await chrome.tabs.create({ url: adapter.home, active: settings.useActiveTab });
    await aguardarCarregar(tab.id);
    await sleep(1500);
    return tab;
  }

  if (settings.useActiveTab) {
    await chrome.tabs.update(tab.id, { active: true }).catch(() => {});
  }
  return tab;
}

async function garantirScript(tabId) {
  try {
    const pong = await chrome.tabs.sendMessage(tabId, { type: "as:ping" });
    if (pong && pong.ok) return true;
  } catch {
    /* não está lá */
  }
  try {
    await chrome.scripting.executeScript({
      target: { tabId },
      files: ["adapters.js", "content.js"]
    });
    await sleep(400);
    const pong = await chrome.tabs.sendMessage(tabId, { type: "as:ping" });
    return Boolean(pong && pong.ok);
  } catch {
    throw new Error("recarregue a aba do site (F5)");
  }
}

/* ------------------------------------------------------------------ *
 *  Download dos resultados
 * ------------------------------------------------------------------ */

function extensaoDe(url) {
  if (url.startsWith("data:")) {
    const m = url.match(/^data:([^;,]+)/);
    if (!m) return "bin";
    if (/video\/mp4/.test(m[1])) return "mp4";
    if (/video\/webm/.test(m[1])) return "webm";
    if (/image\/png/.test(m[1])) return "png";
    if (/image\/jpe?g/.test(m[1])) return "jpg";
    if (/image\/webp/.test(m[1])) return "webp";
    return "bin";
  }
  const m = url.split("?")[0].match(/\.([a-z0-9]{2,5})$/i);
  return m ? m[1].toLowerCase() : "webp";
}

function limparPasta(nome) {
  return String(nome || "PANDORA Hub")
    .split("/")
    .map((t) => t.replace(/[<>:"\\|?*\x00-\x1f]/g, "_").trim())
    .filter((t) => t && !/^\.+$/.test(t))
    .join("/")
    .slice(0, 60) || "PANDORA Hub";
}

async function baixar(outputs, folder, siteId) {
  const feitos = [];
  const pasta = limparPasta(folder || `PANDORA Hub/${siteId || "saida"}`);
  let idx = 1;
  for (const o of outputs || []) {
    if (o.kind !== "url") continue;
    const ext = o.ext || extensaoDe(o.value);
    const sufixo = (outputs.length > 1 ? `-${idx++}` : "");
    const nome = `${pasta}/${Date.now()}-${uid()}${sufixo}.${ext}`;
    try {
      const id = await chrome.downloads.download({ url: o.value, filename: nome, saveAs: false });
      feitos.push(id);
    } catch {
      /* url inválida, ignora */
    }
  }
  return feitos;
}

/* ------------------------------------------------------------------ *
 *  Execução de um job
 * ------------------------------------------------------------------ */

async function rodarJob(job, settings, allSiteOpts) {
  const adapter = AS_SITES.find((s) => s.id === job.siteId) || AS_SITES[0];
  const siteOptions = {
    ...asDefaultSiteOptions(adapter),
    ...(allSiteOpts[adapter.id] || {}),
    ...(job.options || {})
  };

  const tab = await abrirOuReusar(adapter, settings);
  await garantirScript(tab.id);

  // sem o depurador o content.js cai na detecção pela tela
  let usarDebugger = Boolean(settings.useDebugger && adapter.useDebugger);
  if (usarDebugger) usarDebugger = await ligarDebugger(tab.id).then(() => true, () => false);

  // vídeo demora mais: sobe o limite automaticamente para 15 min
  const isVideo = siteOptions.mediaType === "video";
  const timeout = isVideo ? Math.max(settings.timeout, 900_000) : settings.timeout;

  // prazo próprio (o limite que a página usa + 60 s): a aba travada não segura a fila para sempre
  const prazo = Math.max(30_000, Number(timeout) || 240_000) + 60_000;
  let relogio;
  const estouro = new Promise((r) => {
    relogio = setTimeout(() => r({ ok: false, estourou: true, error: `a aba do site não respondeu em ${Math.round(prazo / 1000)} s` }), prazo);
  });
  const res = await Promise.race([chrome.tabs.sendMessage(tab.id, {
    type: "as:run",
    job: {
      id: job.id,
      prompt: job.prompt,
      adapter,
      options: siteOptions,
      useDebugger: usarDebugger,
      timeout,
      dados: Boolean(job.pandora)  // pedido do PANDORA: a página manda os bytes (data URL) para a entrega
    }
  }), estouro]).finally(() => clearTimeout(relogio));
  if (res && res.estourou) await desligarTodos();  // solta o depurador da aba travada; a falha conta em bombear

  if (!res) return { ok: false, error: "sem resposta da página" };
  if (res.ok && job.pandora) {
    const e = await pandoraEntregar(job, res);
    if (e.ok) return res;
    // gerou e só a entrega falhou: não gera de novo (gasta cota); guarda o arquivo em Downloads
    await baixar(res.outputs, job.folder, adapter.id);
    return { ...res, ok: false, skipRetry: true, vencido: e.vencido, error: e.vencido
      ? "gerou depois que a produção desistiu do pedido: o arquivo foi salvo em Downloads"
      : `gerou, mas o PANDORA não recebeu (${e.error}): o arquivo foi salvo em Downloads` };
  }
  if (res.ok && settings.autoDownload) {
    await baixar(res.outputs, job.folder, adapter.id);
  }
  return res;
}

/* ------------------------------------------------------------------ *
 *  Bomba da fila
 * ------------------------------------------------------------------ */

let bombeando = false;

// tira a pausa local quando `vale(motivo)`; a fase nova vai na hora ao PANDORA (a produção lê o "parado"). true = tirou.
// Quem chama (pandoraLer) põe a fila para andar depois de sincronizar: assim não gera o pedido que a produção já largou
async function tirarPausa(vale) {
  const tirou = await travar(async () => {
    const s = await getState();
    if (!s.pausedReason || !vale(s.pausedReason)) return false;
    s.pausedReason = "";
    s.running = s.queue.some((j) => j.status === "pending");
    await setState(s);
    return true;
  });
  if (tirou) pandoraContar();
  return tirou;
}

// a aba do projeto do Flow abriu: a pausa por falta dela sai sozinha, e o aviso "sem_projeto" no PANDORA também
// (pandoraLer chama a cada leitura, 30 s)
async function retomarSemProjeto() {
  const tirou = await tirarPausa((m) => m === SEM_PROJETO);
  if (tirou) await pandoraContinuar();
  return tirou;
}

// a pessoa tirou no PANDORA (Continuar) a pausa que o aviso "parou" pôs: a extensão volta junto. O aviso do site (robô,
// atividade incomum, limite) não sai assim: ele espera o Iniciar dela, depois de a pessoa resolver na aba
function retomarParou() {
  return tirarPausa((m) => PAROU.test(m));
}

async function bombear() {
  if (bombeando) return;
  bombeando = true;
  try {
    while (true) {
      const [settings, allSiteOpts] = await Promise.all([getSettings(), getSiteOptionsAll()]);
      // le e grava o estado dentro do mutex, para nao apagar o que outra acao gravou no meio
      const job = await travar(async () => {
        const s = await getState();
        if (!s.running) return null;
        if (!liberado(settings)) {
          s.running = false;
          s.pausedReason = `Espera abaixo de ${ESPERA_AVISO_S} s: marque "Estou ciente" ou use ${ESPERA_AVISO_S} s ou mais.`;
          await setState(s);
          return null;
        }
        const j = s.queue.find((x) => x.status === "pending");
        if (!j) {
          s.running = false;
          s.currentId = null;
          await setState(s);
          return null;
        }
        j.status = "running";
        j.stage = "abrindo";
        j.startedAt = Date.now();
        s.currentId = j.id;
        s.pausedReason = "";
        await setState(s);
        return j;
      });
      if (!job) break;
      pandoraContar();  // a fase "parado" de antes sai do PANDORA na hora

      let res;
      try {
        res = await rodarJob(job, settings, allSiteOpts);
      } catch (e) {
        res = { ok: false, error: String(e && e.message ? e.message : e), semProjeto: Boolean(e && e.semProjeto) };
      }

      // fim: parar o laço; parou: avisar o PANDORA que a extensão parou sozinha
      const { fim, parou } = await travar(async () => {
      const s2 = await getState();
      const alvo = s2.queue.find((j) => j.id === job.id);

      // Parada imediata em captcha / atividade incomum / limite da conta
      // falta só abrir o projeto no site: não é falha de geração (não gasta tentativa nem conta para as 3 falhas)
      if (res && (res.halt || res.semProjeto)) {
        if (alvo) {
          alvo.status = "pending";
          alvo.stage = res.halt || "";
          alvo.error = res.error || res.halt;
        }
        // sem projeto o PANDORA desiste na hora dos pedidos dele (aviso "sem_projeto"): saem daqui para não serem gerados
        // depois à toa; a próxima leitura da fila traz de volta os que ainda valem
        if (res.semProjeto) s2.queue = s2.queue.filter((j) => !j.pandora || j.status !== "pending");
        s2.running = false;
        s2.currentId = null;
        s2.pausedReason = res.error || "O site pediu verificação ou acusou limite. Resolva na aba e clique Iniciar.";
        await setState(s2);
        return { fim: true };
      }

      if (alvo) {
        alvo.status = res.ok ? "done" : "error";
        alvo.stage = "";
        alvo.outputs = job.pandora ? null : res.outputs || null;  // bytes do PANDORA não ficam no storage
        alvo.applied = res.applied || null;
        alvo.missing = res.missing || null;
        alvo.error = res.error || null;
        alvo.endedAt = Date.now();

        if (!res.ok && !res.skipRetry && (alvo.tries = (alvo.tries || 0) + 1) < TENTATIVAS) {
          alvo.status = "pending";
          alvo.stage = "retry";
        }
      }

      s2.currentId = null;
      // 3 pedidos seguidos sem resultado = para e espera a pessoa conferir o site. A entrega recusada porque a produção já
      // tinha desistido do pedido (prazo dela) não conta: o site gerou
      // o prompt recusado pela política do site também não conta (auditoria 11/12: 3 recusas paravam a fila da noite):
      // a cena vai para a reserva e a fila segue; só muitas recusas seguidas param, com o motivo certo
      const politica = Boolean(res && res.politica);
      s2.recusasSeguidas = politica ? (s2.recusasSeguidas || 0) + 1 : res && res.ok ? 0 : s2.recusasSeguidas || 0;
      s2.falhasSeguidas = res && res.ok ? 0 : res && (res.vencido || politica) ? s2.falhasSeguidas || 0 : (s2.falhasSeguidas || 0) + 1;
      if (s2.falhasSeguidas >= FALHAS_PARA_PARAR || s2.recusasSeguidas >= RECUSAS_PARA_PARAR) {
        const recusas = s2.recusasSeguidas >= RECUSAS_PARA_PARAR;
        s2.running = false;
        s2.pausedReason = recusas
          ? `${RECUSAS_PARA_PARAR} prompts seguidos recusados pela política do site. Confira os pedidos e clique Iniciar.`
          : `${FALHAS_PARA_PARAR} pedidos seguidos sem resultado (${(res && res.error) || "?"}). Confira o site e clique Iniciar.`;
        s2.falhasSeguidas = s2.recusasSeguidas = 0;
        s2.queue = podar(s2.queue);
        await setState(s2);
        return { fim: true, parou: recusas ? "recusas" : "parou" };
      }
      if (res && res.ok) {
        s2.streak = (s2.streak || 0) + 1;
        if (settings.safetyEvery > 0 && s2.streak >= settings.safetyEvery && s2.queue.some((j) => j.status === "pending")) {
          s2.running = false;
          s2.streak = 0;
          s2.pausedReason = `Pausa de segurança após ${settings.safetyEvery} entregas seguidas. Clique Iniciar para continuar.`;
          s2.queue = podar(s2.queue);
          await setState(s2);
          return { fim: true, parou: true };
        }
      }
      s2.queue = podar(s2.queue);
      await setState(s2);
      return {};
      });
      if (res && res.halt) await pandoraVerificacao(res.halt);  // o PANDORA pausa a fila dele e mostra o aviso
      if (res && res.semProjeto) await pandoraParou("sem_projeto");  // antes a pausa era calada e a produção esperava 5 min
      if (res && res.politica && job.pandora && job.pandora.fila) await pandoraRecusado(job.pandora.fila);  // a cena não espera 5 min
      if (parou) await pandoraParou(parou === "recusas" ? "recusas" : "parou");
      if (fim) break;
      await pandoraLer();  // o pedido que a produção largou sai antes do próximo envio
      pandoraContar();

      const s3 = await getState();
      if (!s3.running || !s3.queue.some((j) => j.status === "pending")) break;

      // a espera conta a partir da entrega: o próximo prompt sai logo depois do sorteio
      const min = esperaMin(settings);
      const max = esperaMax(settings);
      const pausa = min + Math.random() * (max - min);
      await sleep(Math.round(pausa * 1000));
    }
  } finally {
    bombeando = false;
    pandoraContar();  // a parada chega ao PANDORA na hora (fase "parado")
    // parada sozinha (falhas, pausa, verificacao) tambem solta o depurador
    const s = await getState();
    if (!s.running || !s.queue.some((j) => j.status === "pending")) await desligarTodos();
  }
}

/* ------------------------------------------------------------------ *
 *  Alarme de 30s para acordar abas em segundo plano
 * ------------------------------------------------------------------ */

if (chrome.alarms) {
  chrome.alarms.create("pandora-hub-tick", { periodInMinutes: 0.5 });
  chrome.alarms.onAlarm.addListener((a) => {
    if (a.name !== "pandora-hub-tick") return;
    pandoraLer();  // a fila do PANDORA é lida mesmo com um pedido rodando (ele desiste sem leitor em 90 s)
    pandoraContar();
    travar(async () => {
      const s = await getState();
      // o navegador pode ter encerrado o serviço no meio de um pedido: o que ficou "rodando" volta para a fila (gastando uma tentativa)
      if (!bombeando && s.queue.some((j) => j.status === "running")) {
        s.queue.forEach((j) => {
          if (j.status !== "running") return;
          j.status = (j.tries = (j.tries || 0) + 1) < TENTATIVAS ? "pending" : "error";
          j.stage = "retry";
          if (j.status === "error") j.error = "o navegador encerrou no meio do pedido";
        });
        // também conta para as 3 falhas seguidas (a parada vem no próximo resultado)
        s.falhasSeguidas = (s.falhasSeguidas || 0) + 1;
        s.currentId = null;
        await setState(s);
      }
      return s;
    }).then((s) => { if (s.running && !bombeando) bombear(); });
  });
}

/* ------------------------------------------------------------------ *
 *  Mensagens do popup e do content script
 * ------------------------------------------------------------------ */

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (!msg || typeof msg !== "object") return undefined;

  if (msg.type && msg.type.startsWith("as:cdp:")) {
    const tabId = sender && sender.tab ? sender.tab.id : msg.tabId;
    tratarCdp(msg, tabId).then(sendResponse);
    return true;
  }

  if (msg.type === "as:get") {
    (async () => {
      const [state, settings, siteOptions, extra] = await Promise.all([
        getState(),
        getSettings(),
        getSiteOptionsAll(),
        chrome.storage.local.get(["pandora_estado", "pandora_codigo"])
      ]);
      sendResponse({ ok: true, state, settings, siteOptions,
        pandora: { ...(extra.pandora_estado || {}), tem_codigo: Boolean(extra.pandora_codigo) } });
    })();
    return true;
  }

  if (msg.type === "as:setSiteOptions") {
    (async () => {
      const opts = await setSiteOptions(msg.siteId, msg.options || {});
      sendResponse({ ok: true, options: opts });
    })();
    return true;
  }

  if (msg.type === "as:applyNow") {
    (async () => {
      try {
        const adapter = asSiteById(msg.siteId);
        const allOpts = await getSiteOptionsAll();
        const options = { ...allOpts[adapter.id], ...(msg.options || {}) };
        const settings = await getSettings();
        const tab = await abrirOuReusar(adapter, settings);
        await garantirScript(tab.id);
        let usarDebugger = Boolean(settings.useDebugger && adapter.useDebugger);
        if (usarDebugger) usarDebugger = await ligarDebugger(tab.id).then(() => true, () => false);
        const res = await chrome.tabs.sendMessage(tab.id, {
          type: "as:applyControls",
          adapter,
          options,
          useDebugger: usarDebugger
        });
        sendResponse(res || { ok: false, error: "sem resposta da página" });
      } catch (e) {
        sendResponse({ ok: false, error: String((e && e.message) || e) });
      }
      if (!(await getState()).running) await desligarTodos();  // so aplicou controles: solta o depurador
    })();
    return true;
  }

  if (msg.type === "as:add") {
    (async () => {
      const [s, allOpts] = await Promise.all([getState(), getSiteOptionsAll()]);
      const siteId = msg.siteId || "flow";
      const siteOpts = { ...(allOpts[siteId] || {}), ...(msg.options || {}) };
      const raw = String(msg.prompts || "");
      const sep = msg.byParagraph ? /\n\s*\n/ : /\n/;
      const prompts = raw
        .split(sep)
        .map((p) => p.trim())
        .filter(Boolean);

      for (const p of prompts) {
        s.queue.push({
          id: uid(),
          siteId,
          prompt: p,
          options: siteOpts,
          folder: msg.folder || "",
          status: "pending"
        });
      }
      await setState(s);
      sendResponse({ ok: true, added: prompts.length });
    })();
    return true;
  }

  if (msg.type === "as:pandoraCodigo") {
    pandoraGuardarCodigo(msg.codigo).then(async (r) => { if (r.ok) await pandoraLer(); sendResponse(r); });
    return true;
  }

  if (msg.type === "as:pandoraLer") {
    pandoraLer().then(() => sendResponse({ ok: true }));
    return true;
  }

  if (msg.type === "as:start") {
    (async () => {
      await pandoraContinuar();  // o Iniciar tira a pausa que o aviso do site pôs no PANDORA
      const s = await getState();
      // parou por falhas: o aviso manda clicar em Iniciar, então o Iniciar devolve à fila os que deram erro
      if (s.pausedReason && !s.queue.some((j) => j.status === "pending")) {
        for (const j of s.queue) if (j.status === "error") Object.assign(j, { status: "pending", error: null, outputs: null, tries: 0 });
      }
      if (!s.queue.some((j) => j.status === "pending")) {
        sendResponse({ ok: false, error: "fila vazia" });
        return;
      }
      s.running = true;
      s.pausedReason = "";
      await setState(s);
      bombear();
      sendResponse({ ok: true });
    })();
    return true;
  }

  if (msg.type === "as:stop") {
    (async () => {
      const s = await getState();
      s.running = false;
      await setState(s);
      await desligarTodos();
      sendResponse({ ok: true });
    })();
    return true;
  }

  if (msg.type === "as:clear") {
    (async () => {
      const s = await getState();
      s.queue = [];
      s.running = false;
      s.currentId = null;
      s.pausedReason = "";
      s.streak = 0;
      await setState(s);
      sendResponse({ ok: true });
    })();
    return true;
  }

  if (msg.type === "as:retry") {
    (async () => {
      const s = await getState();
      for (const j of s.queue) {
        if (j.status === "error") {
          j.status = "pending";
          j.error = null;
          j.outputs = null;
          j.tries = 0;
        }
      }
      await setState(s);
      sendResponse({ ok: true });
    })();
    return true;
  }

  if (msg.type === "as:remove") {
    (async () => {
      const s = await getState();
      s.queue = s.queue.filter((j) => j.id !== msg.id);
      await setState(s);
      sendResponse({ ok: true });
    })();
    return true;
  }

  if (msg.type === "as:settings") {
    (async () => {
      const atual = await getSettings();
      const novo = { ...atual, ...(msg.settings || {}) };
      novo.delayMin = esperaMin(novo);
      novo.delayMax = esperaMax(novo);
      await chrome.storage.local.set({ [SETTINGS_KEY]: novo });
      sendResponse({ ok: true, settings: novo });
    })();
    return true;
  }

  if (msg.type === "as:progress") {
    (async () => {
      await travar(async () => {
        const s = await getState();
        const atual = s.queue.find((j) => j.status === "running");
        if (atual && msg.stage) {
          atual.stage = msg.stage;
          await chrome.storage.local.set({ [STATE_KEY]: s });
          notificar();
        }
      });
      sendResponse({ ok: true });
    })();
    return true;
  }

  return undefined;
});

chrome.runtime.onInstalled.addListener(async () => {
  const got = await chrome.storage.local.get([SETTINGS_KEY, SITE_OPTS_KEY]);
  await chrome.storage.local.set({
    [SETTINGS_KEY]: { ...DEFAULTS, ...(got[SETTINGS_KEY] || {}) }
  });
  if (!got[SITE_OPTS_KEY]) {
    const init = {};
    for (const s of AS_SITES) init[s.id] = asDefaultSiteOptions(s);
    await chrome.storage.local.set({ [SITE_OPTS_KEY]: init });
  }
});

chrome.runtime.onStartup.addListener(() => {
  Promise.all([getState(), getSettings()]).then(([s, st]) => {
    s.queue.forEach((j) => {
      if (j.status === "running") j.status = "pending";
    });
    // com "Atender o PANDORA" ligado, pedido pendente e sem pausa, a fila volta a andar sozinha
    s.running = Boolean(st.atenderPandora && !s.pausedReason && s.queue.some((j) => j.status === "pending"));
    setState(s).then(() => { if (s.running) bombear(); });
  });
});
