// PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
// SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
/* PANDORA Hub — opções (editores de seletor por site) */

const el = {};
let overrides = {};

function msg(texto, tipo) {
  el.msg.textContent = texto;
  el.msg.className = tipo || "";
}

function preencherSites() {
  el.site.innerHTML = "";
  for (const s of AS_SITES) {
    if (s.id === "generic") continue;  // igual ao painel
    const o = document.createElement("option");
    o.value = s.id;
    o.textContent = s.name;
    el.site.appendChild(o);
  }
}

function siteAtual() {
  return AS_SITES.find((s) => s.id === el.site.value) || AS_SITES[0];
}

// só estes campos são lidos pelo content.js; o resto do adaptador não é gravado (não congela)
const CAMPOS = ["input", "send", "busy", "result", "mode"];
const so = (o) => Object.fromEntries(CAMPOS.filter((k) => o && k in o).map((k) => [k, o[k]]));

function mostrar() {
  const site = siteAtual();
  const efetivo = { ...so(site), ...so(overrides[site.id]) };
  el.json.value = JSON.stringify(efetivo, null, 2);
  msg(overrides[site.id] ? "personalizado" : "padrão", overrides[site.id] ? "ok" : "");
}

async function carregar() {
  const got = await chrome.storage.local.get("asAdapters");
  overrides = got.asAdapters || {};
  mostrar();
}

async function salvar() {
  const site = siteAtual();
  let obj;
  try {
    obj = JSON.parse(el.json.value);
  } catch (e) {
    msg("JSON inválido: " + e.message, "err");
    return;
  }
  if (!obj || typeof obj !== "object" || Array.isArray(obj)) {
    msg("precisa ser um objeto", "err");
    return;
  }
  overrides[site.id] = so(obj);
  await chrome.storage.local.set({ asAdapters: overrides });
  msg("salvo ✓", "ok");
}

async function resetar() {
  const site = siteAtual();
  delete overrides[site.id];
  await chrome.storage.local.set({ asAdapters: overrides });
  mostrar();
  msg("voltou ao padrão", "ok");
}

function ligar() {
  el.site.addEventListener("change", mostrar);
  el.salvar.addEventListener("click", salvar);
  el.reset.addEventListener("click", resetar);
  el.abrir.addEventListener("click", () => {
    const site = siteAtual();
    if (site.hosts && site.hosts.length) {
      chrome.tabs.create({ url: site.home || `https://${site.hosts[0]}/` });
    }
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  for (const id of ["site", "json", "salvar", "reset", "abrir", "msg"]) {
    el[id] = document.getElementById(id);
  }
  preencherSites();
  ligar();
  await carregar();
});
