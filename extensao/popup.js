// PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
// SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
/* PANDORA Hub — popup */

const el = {};
let settings = {};
let state = { running: false, pausedReason: "", queue: [], currentId: null };
let siteOptions = {};
let pandora = {};

const send = (msg) =>
  new Promise((resolve) => {
    chrome.runtime.sendMessage(msg, (r) => {
      if (chrome.runtime.lastError) resolve(null);
      else resolve(r);
    });
  });

function preencherSites() {
  for (const sel of [el.site, el.pandoraSite]) {
    sel.innerHTML = "";
    for (const s of AS_SITES) {
      if (s.id === "generic") continue;  // só os sites que a extensão tem permissão de abrir
      if (sel === el.pandoraSite && s.mode !== "media") continue;  // pedido do PANDORA é imagem/vídeo
      const o = document.createElement("option");
      o.value = s.id;
      o.textContent = s.name;
      sel.appendChild(o);
    }
  }
}

async function detectarSiteDaAbaAtiva() {
  try {
    const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
    const t = tabs && tabs[0];
    if (!t || !t.url) return;
    const u = new URL(t.url);
    const s = asSiteForHost(u.hostname);
    if (s && s.id !== "generic") {
      el.site.value = s.id;
    }
  } catch {
    /* fica no primeiro site */
  }
}

function siteAtual() {
  return AS_SITES.find((s) => s.id === el.site.value) || AS_SITES[0];
}

function opcoesDoSiteAtual() {
  const s = siteAtual();
  return { ...asDefaultSiteOptions(s), ...(siteOptions[s.id] || {}) };
}

async function salvarOpcaoDoSite(key, value) {
  const s = siteAtual();
  siteOptions[s.id] = { ...opcoesDoSiteAtual(), [key]: value };
  pintarControlesDoSite();
  await send({
    type: "as:setSiteOptions",
    siteId: s.id,
    options: { [key]: value }
  });
}

function pintarControlesDoSite() {
  const s = siteAtual();
  const controls = s.controls || [];
  const opts = opcoesDoSiteAtual();

  el.siteControlsTitle.textContent = `Opções · ${s.name}`;
  el.siteControlsCard.hidden = controls.length === 0;
  el.siteControls.innerHTML = "";

  for (const c of controls) {
    const row = document.createElement("div");
    row.className = "ctrl-row";

    const lab = document.createElement("span");
    lab.className = "ctrl-label";
    lab.textContent = c.label;
    row.appendChild(lab);

    const atual = opts[c.key] !== undefined ? String(opts[c.key]) : String(c.default ?? "");

    if (c.type === "select") {
      const wrap = document.createElement("div");
      wrap.className = "ctrl-select-wrap";

      const sel = document.createElement("select");
      let achou = false;
      for (const o of c.options || []) {
        const op = document.createElement("option");
        op.value = o.value;
        op.textContent = o.label;
        if (String(o.value) === atual) {
          op.selected = true;
          achou = true;
        }
        sel.appendChild(op);
      }

      if (c.allowCustom) {
        const opCustom = document.createElement("option");
        opCustom.value = "__custom__";
        opCustom.textContent = !achou && atual ? `Outro: ${atual}` : "Outro (digitar)…";
        if (!achou && atual) opCustom.selected = true;
        sel.appendChild(opCustom);
      }

      const customInput = document.createElement("input");
      customInput.type = "text";
      customInput.placeholder = "nome no site";
      customInput.value = !achou && atual ? atual : "";
      customInput.hidden = !(c.allowCustom && !achou && atual);

      sel.addEventListener("change", () => {
        if (sel.value === "__custom__") {
          customInput.hidden = false;
          customInput.focus();
        } else {
          customInput.hidden = true;
          salvarOpcaoDoSite(c.key, sel.value);
        }
      });

      customInput.addEventListener("change", () => {
        salvarOpcaoDoSite(c.key, customInput.value.trim());
      });

      wrap.append(sel, customInput);
      row.appendChild(wrap);
    } else {
      const pills = document.createElement("div");
      pills.className = "pills";
      for (const o of c.options || []) {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "pill" + (String(o.value) === atual ? " on" : "");
        b.textContent = o.label;
        b.addEventListener("click", () => salvarOpcaoDoSite(c.key, o.value));
        pills.appendChild(b);
      }
      row.appendChild(pills);
    }

    el.siteControls.appendChild(row);
  }
}

function mostrarFeedback(texto, tipo) {
  if (!texto) {
    el.applyFeedback.hidden = true;
    el.applyFeedback.textContent = "";
    return;
  }
  el.applyFeedback.hidden = false;
  el.applyFeedback.className = "feedback" + (tipo ? " " + tipo : "");
  el.applyFeedback.textContent = texto;
}

async function carregar() {
  const res = await send({ type: "as:get" });
  if (!res || !res.ok) return;
  settings = res.settings || {};
  state = res.state || { running: false, queue: [] };
  siteOptions = res.siteOptions || {};
  pandora = res.pandora || {};
  pintarSettings();
  pintarPandora();
  pintarControlesDoSite();
  pintarFila();
}

function pintarSettings() {
  el.delayMin.value = settings.delayMin;
  el.delayMax.value = settings.delayMax;
  el.autoDownload.checked = Boolean(settings.autoDownload);
  el.useDebugger.checked = settings.useDebugger !== false;
  el.newChat.checked = Boolean(settings.newChat);
  el.cienteCurto.checked = settings.cienteCurto === true;
  el.cienteBox.hidden = Number(settings.delayMin) >= 30;
  el.atenderPandora.checked = settings.atenderPandora === true;
  el.pandoraSite.value = settings.pandoraSite || "flow";
  el.settingsInfo.textContent =
    (settings.autoDownload ? "baixar sozinho: ligado" : "baixar sozinho: desligado") +
    (settings.useDebugger !== false ? " · clique real" : "");}

// o quadro do PANDORA: ligado, conectado, código, projetos com cenas esperando imagem
function pintarPandora() {
  // a caixa só aparece sem código salvo ou com o código recusado; PANDORA fechado mostra só o aviso
  el.codigoBox.hidden = !!pandora.tem_codigo && !pandora.sem_codigo;
  el.ajudaPandora.hidden = !settings.atenderPandora;
  el.pandoraStatus.textContent = !settings.atenderPandora
    ? "desligado"
    : pandora.ok
      ? pandora.pausado
        ? "pausado no PANDORA"
        : `conectado · ${pandora.na_fila || 0} na fila da produção`
      : pandora.erro || "conectando…";
  el.pandoraStatus.title = pandora.erro || "";
  const atual = settings.pandoraProjeto || "";
  el.pandoraProjeto.innerHTML = '<option value="">só a fila da produção</option>';
  for (const p of pandora.projetos || []) {
    const o = document.createElement("option");
    o.value = p.nome;
    o.textContent = `${p.titulo} · ${p.cenas} cena(s)`;
    el.pandoraProjeto.appendChild(o);
  }
  if (atual && ![...el.pandoraProjeto.options].some((o) => o.value === atual)) {
    const o = document.createElement("option");
    o.value = atual;
    o.textContent = `${atual} (sem cenas agora)`;
    el.pandoraProjeto.appendChild(o);
  }
  el.pandoraProjeto.value = atual;
}

function rotuloStatus(j) {
  if (j.status === "pending") return j.stage || "na fila";
  if (j.status === "running") return j.stage || "rodando";
  if (j.status === "done") return "ok";
  return "erro";
}

function resumoTagJob(j) {
  const o = j.options || {};
  const partes = [];
  if (o.mediaType === "video") partes.push("vídeo");
  else if (o.mediaType === "image") partes.push("img");
  if (o.count && Number(o.count) > 1) partes.push(`${o.count}x`);
  if (o.aspect) partes.push(o.aspect);
  if (o.resolution) partes.push(o.resolution);
  return partes.join("·");
}

function pintarFila() {
  const q = state.queue || [];
  const feitos = q.filter((j) => j.status === "done").length;
  const erros = q.filter((j) => j.status === "error").length;
  el.counts.textContent = `${feitos} prontos · ${erros} com erro · ${q.length} no total`;

  el.statusLine.textContent = state.running
    ? "rodando"
    : state.pausedReason
      ? "pausada"
      : q.some((j) => j.status === "pending")
        ? "aguardando"
        : "pronta";

  if (state.pausedReason) {
    el.pauseBanner.hidden = false;
    el.pauseBanner.textContent = "⏸ " + state.pausedReason;
  } else {
    el.pauseBanner.hidden = true;
  }

  // parada por falhas: o Iniciar acende também só com pedidos com erro (ele os devolve à fila)
  el.start.disabled = state.running || !q.some((j) => j.status === "pending" || (state.pausedReason && j.status === "error"));
  el.stop.disabled = !state.running;
  el.clear.disabled = !q.length;

  el.queue.innerHTML = "";
  for (const j of q.slice(-60)) {
    const li = document.createElement("li");
    li.className = "qitem " + j.status;

    const tagTxt = resumoTagJob(j);
    if (tagTxt) {
      const tag = document.createElement("span");
      tag.className = "tag";
      tag.textContent = tagTxt;
      li.appendChild(tag);
    }

    const p = document.createElement("span");
    p.className = "p";
    p.textContent = (j.pandora ? "PANDORA · " : "") + j.prompt;
    const det = [
      j.prompt,
      j.applied && j.applied.length ? "aplicado: " + j.applied.join(", ") : "",
      j.missing && j.missing.length ? "opções do site que não apareceram: " + j.missing.map((k) => ((siteAtual().controls || []).find((c) => c.key === k) || {}).label || k).join(", ") : "",
      j.error ? "erro: " + j.error : ""
    ]
      .filter(Boolean)
      .join("\n");
    p.title = det;

    const s = document.createElement("span");
    s.className = "s";
    s.textContent = rotuloStatus(j).slice(0, 22);

    const x = document.createElement("button");
    x.className = "x";
    x.textContent = "✕";
    x.title = "remover";
    x.addEventListener("click", async () => {
      await send({ type: "as:remove", id: j.id });
      await carregar();
    });

    li.append(p, s, x);
    el.queue.appendChild(li);
  }

  if (erros) {
    const b = document.createElement("button");
    b.className = "bt largo";
    b.textContent = `Tentar de novo os ${erros} com erro`;
    b.addEventListener("click", async () => {
      await send({ type: "as:retry" });
      await carregar();
    });
    el.queue.appendChild(b);
  }
}

function lerSettingsDaTela() {
  return {
    delayMin: Math.max(1, Number(el.delayMin.value) || 30),
    delayMax: Math.max(1, Number(el.delayMax.value) || 45),
    autoDownload: el.autoDownload.checked,
    useDebugger: el.useDebugger.checked,
    newChat: el.newChat.checked,
    cienteCurto: el.cienteCurto.checked,
    atenderPandora: el.atenderPandora.checked,
    pandoraSite: el.pandoraSite.value || "flow",
    pandoraProjeto: el.pandoraProjeto.value || ""
  };
}

async function salvarSettings() {
  const res = await send({ type: "as:settings", settings: lerSettingsDaTela() });
  if (res && res.ok) {
    settings = res.settings;
    pintarSettings();
  }
}

/* ---------------- eventos ---------------- */

function ligarEventos() {
  el.site.addEventListener("change", () => {
    mostrarFeedback("");
    pintarControlesDoSite();
  });

  el.openSite.addEventListener("click", () => {
    const site = siteAtual();
    const url = site.home || (site.hosts && site.hosts[0] ? `https://${site.hosts[0]}/` : "");
    if (url) chrome.tabs.create({ url });
  });

  el.applyNow.addEventListener("click", async () => {
    const site = siteAtual();
    mostrarFeedback("aplicando opções na aba do site…", "");
    const res = await send({
      type: "as:applyNow",
      siteId: site.id,
      options: opcoesDoSiteAtual()
    });
    if (!res || !res.ok) {
      mostrarFeedback((res && res.error) || "abra o site primeiro", "err");
      return;
    }
    if (res.missing && res.missing.length) {
      mostrarFeedback(
        `aplicado: ${(res.applied || []).join(", ") || "—"} · não achei na tela: ${res.missing.map((k) => ((site.controls || []).find((c) => c.key === k) || {}).label || k).join(", ")}`,
        "err"
      );
    } else {
      mostrarFeedback(`✓ ${(res.applied || []).join(" · ") || "opções aplicadas na aba"}`, "ok");
    }
  });

  el.add.addEventListener("click", async () => {
    const texto = el.prompts.value.trim();
    if (!texto) return;
    const site = siteAtual();
    const folder = el.folder.value.trim();
    localStorage.setItem("pandora_hub_folder", folder);

    const res = await send({
      type: "as:add",
      prompts: texto,
      siteId: site.id,
      options: opcoesDoSiteAtual(),
      folder
    });
    if (res && res.ok) {
      el.prompts.value = "";
      await carregar();
    }
  });

  el.start.addEventListener("click", async () => {
    await salvarSettings();
    const res = await send({ type: "as:start" });
    await carregar();
    if (res && !res.ok) el.statusLine.textContent = res.error || "não deu";
  });

  el.stop.addEventListener("click", async () => {
    await send({ type: "as:stop" });
    await carregar();
  });

  el.clear.addEventListener("click", async () => {
    await send({ type: "as:clear" });
    await carregar();
  });

  for (const k of ["delayMin", "delayMax", "autoDownload", "useDebugger", "newChat", "cienteCurto", "pandoraSite", "pandoraProjeto"]) {
    el[k].addEventListener("change", salvarSettings);
  }

  el.atenderPandora.addEventListener("change", async () => {
    await salvarSettings();
    await send({ type: "as:pandoraLer" });
    await carregar();
  });

  el.salvarCodigo.addEventListener("click", async () => {
    const r = await send({ type: "as:pandoraCodigo", codigo: el.pandoraCodigo.value });
    if (r && r.ok) el.pandoraCodigo.value = "";
    await carregar();
    // escrita depois do carregar(), que repinta a linha de situação
    el.statusLine.textContent = r && r.ok ? "código salvo" : (r && r.error) || "código inválido: copie de novo no PANDORA";
  });

  el.opts.addEventListener("click", (e) => {
    e.preventDefault();
    chrome.runtime.openOptionsPage();
  });

  chrome.runtime.onMessage.addListener((msg) => {
    if (msg && msg.type === "as:stateChanged") carregar();
  });
}

async function init() {
  for (const id of [
    "site", "openSite", "versao",
    "pandoraCard", "pandoraStatus", "atenderPandora", "pandoraSite", "pandoraProjeto", "codigoBox", "pandoraCodigo", "salvarCodigo", "ajudaPandora",
    "cienteCurto", "cienteBox",
    "siteControlsCard", "siteControlsTitle", "siteControls", "applyNow", "applyFeedback",
    "prompts", "folder", "add",
    "delayMin", "delayMax", "autoDownload", "useDebugger", "newChat",
    "pauseBanner", "start", "stop", "clear", "queue", "counts", "statusLine", "opts", "settingsInfo"
  ]) {
    el[id] = document.getElementById(id);
  }

  const savedFolder = localStorage.getItem("pandora_hub_folder");
  if (savedFolder) el.folder.value = savedFolder;

  el.versao.textContent = `pandora hub · ${chrome.runtime.getManifest().version}`;
  preencherSites();
  await detectarSiteDaAbaAtiva();
  ligarEventos();
  await carregar();
}

document.addEventListener("DOMContentLoaded", init);
