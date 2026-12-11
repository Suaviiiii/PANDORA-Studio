// PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
// SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
/* ============================================================================
   PANDORA Hub — runner (content script) + dock flutuante na página
   1. Aplica os controles específicos do site (Saída: Imagem/Vídeo, Qtd 1..4,
      Proporção 16:9/9:16/1:1, Resolução 720p/1080p/4K, Duração, Modelo),
      abrindo o "Gatilho de configurações" quando a opção vive num popover.
   2. Digita e clica via chrome.debugger nos sites que ignoram eventos
      sintéticos (Flow, Dreamina), com fallback sintético nos demais.
   3. No Flow, casa a mídia pelo retorno de rede `batchexecute` que contém o
      próprio prompt + `/asb/<chave>` (e cai na detecção de tela quando não há).
   4. Para na hora se o site mostrar captcha, atividade incomum ou limite.
   5. Mostra um dock recolhível no canto da página com os mesmos botões do site.
   ============================================================================ */
(() => {
  "use strict";

  if (globalThis.__asRunnerLoaded) return;
  globalThis.__asRunnerLoaded = true;

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  const ROBO =
    /(?:verif|confirm)(?:ique|icar|ication|y|e|ar|m)?[^.\n]{0,40}(?:humano|human|robô|robot)|não sou um robô|i'?m not a robot|are you a robot|você é um robô|captcha/i;
  const SUSPEITA =
    /atividade (?:incomum|suspeita|estranha)|tráfego incomum|unusual activity|unusual traffic|suspicious activity|comportamento automatizado|automated (?:behavior|activity|queries|requests)/i;
  const LIMITE =
    /(?:limite|limit)[^.\n]{0,40}(?:atingid|reached|diári|daily|hit)|(?:reached|hit|atingiu|chegou ao)[^.\n]{0,40}limit|try again later|tente novamente mais tarde|too many requests|muitas solicitações/i;

  let textoRecente = "";
  const entregues = new Set(); // URLs de mídia já entregues nesta aba: nunca entregar a mesma de novo
  const flowRespostas = [];

  const dockHostId = "__pandora_hub_dock";
  const dentroDoDock = (el) => {
    const h = document.getElementById(dockHostId);
    return Boolean(h && (el === h || h.contains(el)));
  };

  new MutationObserver((ms) => {
    for (const m of ms) {
      for (const n of m.addedNodes) {
        if (n.nodeType !== 1 || n.tagName === "SCRIPT" || n.tagName === "STYLE") continue;
        if (n.isContentEditable || (n.closest && n.closest("[contenteditable]:not([contenteditable='false']), textarea"))) continue;
        if (!dentroDoDock(n)) {
          textoRecente = (textoRecente + " " + (n.textContent || "").slice(0, 500)).slice(-4000);
        }
      }
    }
  }).observe(document.documentElement, { childList: true, subtree: true });

  const visivel = (el) => {
    if (!el || !el.isConnected || dentroDoDock(el)) return false;
    const r = el.getBoundingClientRect();
    if (r.width < 4 || r.height < 4) return false;
    const st = getComputedStyle(el);
    return st.visibility !== "hidden" && st.display !== "none" && st.opacity !== "0";
  };

  function report(stage, extra) {
    try {
      chrome.runtime.sendMessage({ type: "as:progress", stage, ...(extra || {}) });
    } catch {
      /* popup fechado */
    }
  }

  function askBg(msg) {
    return new Promise((resolve) => {
      try {
        chrome.runtime.sendMessage(msg, (r) => {
          if (chrome.runtime.lastError) resolve({ ok: false, error: chrome.runtime.lastError.message });
          else resolve(r || { ok: false });
        });
      } catch (e) {
        resolve({ ok: false, error: e.message });
      }
    });
  }

  /* ------------------------------------------------------------------ *
   *  1. Selecionar opções na UI do site (Imagem/Vídeo, 1..4, 16:9, 1080p, Modelo)
   * ------------------------------------------------------------------ */

  const norm = (s) =>
    String(s || "")
      .replace(/\s+/g, " ")
      .trim()
      .toLowerCase();

  // remove nomes de ícones do Material Symbols que o Flow concatena no textContent
  const limparIcones = (s) =>
    norm(s)
      .replace(
        /\b(?:crop_landscape|crop_portrait|crop_square|crop_16_9|crop_9_16|aspect_ratio|tune|settings|videocam|image|photo|movie|auto_awesome|spark|check|expand_more|expand_less|arrow_drop_down|chevron_right|add|close)\b/g,
        " "
      )
      .replace(/\s+/g, " ")
      .trim();

  function textoCurto(el) {
    const aria = norm(el.getAttribute("aria-label") || "");
    const title = norm(el.getAttribute("title") || "");
    const txt = limparIcones(el.innerText || el.textContent || "");
    return { aria, title, txt };
  }

  function jaMarcado(el) {
    return (
      el.getAttribute("aria-selected") === "true" ||
      el.getAttribute("aria-checked") === "true" ||
      el.getAttribute("aria-pressed") === "true" ||
      el.getAttribute("data-state") === "active" ||
      el.getAttribute("data-state") === "on" ||
      el.getAttribute("data-state") === "checked" ||
      /\b(?:active|selected|checked|is-active|is-selected)\b/i.test(el.className || "")
    );
  }

  function bateTermo(el, termo) {
    const t = norm(termo);
    if (!t) return 0;
    const { aria, title, txt } = textoCurto(el);
    if (txt.length > 60) return 0;

    // números curtos ("1", "2", "3", "4"): exigem casamento exato para não clicar em "16:9" ou "1080p"
    if (/^\d+$/.test(t)) {
      if (txt === t || txt === `${t}x` || txt === `x${t}`) return 100;
      if (aria === t || new RegExp(`^(?:${t}\\s+(?:saída|saídas|output|outputs|imagem|imagens|vídeo|vídeos|image|images|video|videos))$`, "i").test(aria || txt)) {
        return 90;
      }
      return 0;
    }

    if (txt === t || aria === t || title === t) return 100;
    if (txt.startsWith(t + " ") || txt.endsWith(" " + t)) return 85;
    if (aria && (aria.startsWith(t + " ") || aria.endsWith(" " + t) || aria.includes(t))) return 75;
    if (t.length >= 4 && txt.includes(t)) return 65;
    return 0;
  }

  function acharOpcaoNaTela(termos) {
    const seletores =
      "button, [role='tab'], [role='radio'], [role='option'], [role='menuitem'], [role='menuitemradio'], [role='switch'], label, li";
    const candidatos = [...document.querySelectorAll(seletores)].filter(visivel);

    let melhor = null;
    let melhorNota = 0;

    for (const el of candidatos) {
      for (const termo of termos) {
        const nota = bateTermo(el, termo);
        if (nota > melhorNota) {
          melhorNota = nota;
          melhor = el;
        }
      }
    }

    if (melhor) return melhor;

    // fallback para chips/divs clicáveis sem role
    const secundarios = [...document.querySelectorAll("span, div")].filter(
      (e) => visivel(e) && (e.onclick || getComputedStyle(e).cursor === "pointer")
    );
    for (const el of secundarios) {
      for (const termo of termos) {
        const nota = bateTermo(el, termo);
        if (nota >= 85 && nota > melhorNota) {
          melhorNota = nota;
          melhor = el;
        }
      }
    }
    return melhor;
  }

  async function clicarElemento(el, useDebugger) {
    if (!el) return false;
    try {
      el.scrollIntoView({ block: "nearest", inline: "nearest" });
    } catch {
      /* ignora */
    }
    if (useDebugger) {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) {
        const res = await askBg({
          type: "as:cdp:click",
          x: r.left + r.width / 2,
          y: r.top + r.height / 2
        });
        if (res && res.ok) return true;
      }
    }
    el.click();
    return true;
  }

  function acharGatilhoConfig(adapter) {
    const gatilhos = (adapter && adapter.settingsTriggers) || [
      "gatilho de configurações",
      "configurações",
      "settings",
      "tune",
      "opções",
      "options"
    ];
    const botoes = [...document.querySelectorAll("button, [role='button']")].filter(visivel);
    for (const g of gatilhos) {
      const t = norm(g);
      const b = botoes.find((el) => {
        const { aria, title, txt } = textoCurto(el);
        return aria.includes(t) || title.includes(t) || txt === t || txt.endsWith(" " + t);
      });
      if (b) return b;
    }
    return null;
  }

  function termosDoControle(ctrl, valor) {
    if (valor === undefined || valor === null || valor === "") return [];
    const opt = (ctrl.options || []).find((o) => String(o.value) === String(valor));
    if (opt) {
      const lista = [...(opt.match || []), opt.value, opt.label].filter(Boolean);
      return [...new Set(lista)];
    }
    // valor customizado (ex.: modelo digitado pelo usuário)
    return [String(valor)];
  }

  async function aplicarControlesDoSite(adapter, options, useDebugger) {
    const aplicados = [];
    const faltando = [];
    const faltandoChaves = [];
    const controles = (adapter && adapter.controls) || [];
    if (!controles.length || !options) return { applied: aplicados, missing: faltando, missingKeys: faltandoChaves };

    let abriuPainel = false;
    let gatilho = null;

    for (const ctrl of controles) {
      const val = options[ctrl.key];
      if (val === undefined || val === null || val === "") continue;

      const opt = (ctrl.options || []).find((o) => String(o.value) === String(val));
      const termos = termosDoControle(ctrl, val);

      // controles que funcionam apenas mudando o texto do prompt (ex.: proporção no ChatGPT) não precisam de botão na UI
      if (opt && (opt.promptSuffix || opt.prefix) && (!opt.match || !opt.match.length)) {
        aplicados.push(`${ctrl.label}: ${opt.label}`);
        continue;
      }

      if (!termos.length) continue;

      let alvo = acharOpcaoNaTela(termos);

      // Se não está na superfície, abre o "Gatilho de configurações" do site (Flow / Dreamina / Meta AI)
      if (!alvo && !abriuPainel) {
        gatilho = acharGatilhoConfig(adapter);
        if (gatilho) {
          await clicarElemento(gatilho, useDebugger);
          abriuPainel = true;
          await sleep(320);
          alvo = acharOpcaoNaTela(termos);
        }
      }

      // Em alguns menus o modelo fica dentro de um combobox/select interno
      if (!alvo && ctrl.key === "model") {
        const combo = [...document.querySelectorAll("[role='combobox'], button[aria-haspopup='listbox']")].find(visivel);
        if (combo) {
          await clicarElemento(combo, useDebugger);
          await sleep(260);
          alvo = acharOpcaoNaTela(termos);
        }
      }

      if (alvo) {
        if (!jaMarcado(alvo)) {
          await clicarElemento(alvo, useDebugger);
          await sleep(220);
        }
        aplicados.push(`${ctrl.label}: ${opt ? opt.label : val}`);
      } else {
        // Se tem fallback de sufixo/prefixo no prompt, usa sem marcar como falha
        if (opt && (opt.promptSuffix || opt.prefix)) {
          aplicados.push(`${ctrl.label}: ${opt.label} (no prompt)`);
        } else {
          faltando.push(`${ctrl.label} (${opt ? opt.label : val})`);
          faltandoChaves.push(ctrl.key);
        }
      }
    }

    if (abriuPainel) {
      document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", code: "Escape", bubbles: true }));
      await sleep(160);
    }

    return { applied: aplicados, missing: faltando, missingKeys: faltandoChaves };
  }

  function montarPromptComOpcoes(promptOriginal, adapter, options) {
    let p = String(promptOriginal || "").trim();
    if (!options || !adapter || !adapter.controls) return p;

    for (const ctrl of adapter.controls) {
      const val = options[ctrl.key];
      if (!val) continue;
      const opt = (ctrl.options || []).find((o) => String(o.value) === String(val));
      if (!opt) continue;
      if (opt.prefix && !p.toLowerCase().startsWith(opt.prefix.trim().toLowerCase())) {
        p = opt.prefix + p;
      }
      if (opt.promptSuffix && !p.toLowerCase().includes(opt.promptSuffix.trim().toLowerCase())) {
        p = p + opt.promptSuffix;
      }
    }
    return p;
  }

  function modoEfetivo(adapter, options) {
    if (options && adapter && adapter.controls) {
      const c = adapter.controls.find((x) => x.key === "mediaType");
      const opt = c && (c.options || []).find((o) => String(o.value) === String(options.mediaType));
      if (opt && opt.mode) return opt.mode;
    }
    return (adapter && adapter.mode) || "text";
  }

  /* ------------------------------------------------------------------ *
   *  2. Campo de prompt, digitação e botão de enviar
   * ------------------------------------------------------------------ */

  function bySelectors(list) {
    for (const sel of list || []) {
      let nodes = [];
      try {
        nodes = [...document.querySelectorAll(sel)];
      } catch {
        continue;
      }
      const ok = nodes.filter(visivel);
      if (ok.length) return ok[ok.length - 1];
    }
    return null;
  }

  function acharCampo(adapter) {
    const porSeletor = bySelectors(adapter.input);
    if (porSeletor) return porSeletor;
    const a = document.activeElement;
    if (a && (a.tagName === "TEXTAREA" || a.isContentEditable) && visivel(a) && !a.readOnly) {
      return a;
    }

    const cands = [
      ...document.querySelectorAll("textarea, [contenteditable='true'], [contenteditable=''], [role='textbox']")
    ]
      .filter(visivel)
      .filter((el) => el.getBoundingClientRect().width > 80 && !el.readOnly && !el.disabled);

    if (!cands.length) return null;

    let melhor = null;
    let melhorNota = -Infinity;
    for (const el of cands) {
      const r = el.getBoundingClientRect();
      const area = Math.min(r.width, 1400) * Math.min(r.height, 600);
      const nota = area + (r.top / window.innerHeight) * 40000 + (r.width / window.innerWidth) * 20000;
      if (nota > melhorNota) {
        melhorNota = nota;
        melhor = el;
      }
    }
    return melhor;
  }

  function setNativeValue(el, value) {
    const proto = el.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    const desc = Object.getOwnPropertyDescriptor(proto, "value");
    if (desc && desc.set) desc.set.call(el, value);
    else el.value = value;
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
  }

  function digitarSintetico(el, texto) {
    el.focus();
    try {
      el.click();
    } catch {
      /* ignora */
    }

    if (el.tagName === "TEXTAREA" || el.tagName === "INPUT") {
      setNativeValue(el, texto);
      if ((el.value || "").includes(texto)) return true;
    }

    try {
      document.execCommand("selectAll", false, null);
      document.execCommand("insertText", false, texto);
    } catch {
      /* ignora */
    }
    if ((el.textContent || "").includes(texto)) return true;

    try {
      const dt = new DataTransfer();
      dt.setData("text/plain", texto);
      el.dispatchEvent(new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true }));
    } catch {
      /* ignora */
    }
    if ((el.textContent || "").includes(texto)) return true;

    try {
      el.textContent = texto;
      el.dispatchEvent(new InputEvent("input", { bubbles: true, inputType: "insertText", data: texto }));
    } catch {
      /* ignora */
    }
    return (el.textContent || "").includes(texto);
  }

  async function digitar(el, texto, useDebugger) {
    if (useDebugger) {
      const r = el.getBoundingClientRect();
      const d = await askBg({
        type: "as:cdp:text",
        text: texto,
        x: r.left + Math.min(40, r.width / 2),
        y: r.top + r.height / 2
      });
      if (d && d.ok) {
        await sleep(220);
        const val = (el.value ?? el.innerText ?? el.textContent ?? "").trim();
        if (val.length > 0) return { ok: true, via: "debugger" };
      }
    }
    const ok = digitarSintetico(el, texto);
    return { ok, via: "synthetic" };
  }

  // Mesma regra da extensão 0.5.2 do PANDORA: evita clicar em "Gatilho de configurações" (que também tem type="submit" padrão)
  function acharEnviar(adapter, campo) {
    const evita =
      /config|settings|gatilho|ajust|opç|option|menu|mais|more|novo projeto|new project|excluir|delete|apagar|remover|remove|cancel|fechar|close|attach|anexar|upload|mic|microfone|voice|voz/i;
    const nomeBom =
      /iniciar gera|gerar|generate|enviar|send|submit|arrow_forward|arrow_upward|criar$|create$|imagine/i;
    const rotulo = (b) => `${b.getAttribute("aria-label") || ""} ${b.getAttribute("title") || ""} ${b.textContent || ""}`.trim();
    const habilitado = (b) => visivel(b) && !b.disabled && b.getAttribute("aria-disabled") !== "true";

    const porSeletor = bySelectors(adapter.send);
    if (porSeletor && habilitado(porSeletor) && !evita.test(rotulo(porSeletor))) return porSeletor;

    for (let el = campo; el; el = el === document.body ? null : el.parentElement) {
      const bs = [...el.querySelectorAll("button, [role='button']")].filter(
        (b) => habilitado(b) && !evita.test(rotulo(b)) && (b.getAttribute("type") === "submit" || nomeBom.test(rotulo(b)))
      );
      const melhor = bs.find((b) => /iniciar gera|generate|gerar|enviar|send|imagine/i.test(rotulo(b)));
      if (melhor || bs.length) return melhor || bs[bs.length - 1];
    }
    return null;
  }

  /* ------------------------------------------------------------------ *
   *  3. Segurança: captcha, atividade incomum, limite e erros do site
   * ------------------------------------------------------------------ */

  function checarBloqueio() {
    const iframeRobo = [...document.querySelectorAll("iframe")].some(
      (f) => /captcha|challenge/i.test(f.src || "") && f.getBoundingClientRect().width > 50
    );
    if (iframeRobo || ROBO.test(textoRecente)) {
      return {
        halt: "captcha",
        error: "Verificação de robô na tela. Resolva no site e clique Iniciar para continuar."
      };
    }
    if (SUSPEITA.test(textoRecente)) {
      return {
        halt: "atividade incomum",
        error: "O site acusou atividade incomum na conta. Pare por hoje ou clique Iniciar se quiser continuar."
      };
    }
    if (LIMITE.test(textoRecente)) {
      return {
        halt: "limite",
        error: "O site avisou de limite atingido. Aguarde o tempo pedido e clique Iniciar."
      };
    }
    return null;
  }

  function textosDeAlerta() {
    return [...document.querySelectorAll("[role='alert'], [role='status'], [aria-live='assertive'], [aria-live='polite']")]
      .filter((e) => !dentroDoDock(e))
      .map((e) => (e.innerText || e.textContent || "").trim().toLowerCase())
      .filter(Boolean);
  }

  function erroDoSite(vistosAntes) {
    for (const t of textosDeAlerta()) {
      if (vistosAntes && vistosAntes.has(t)) continue;
      if (/polic|polític|violat|viola as|não é permitid|not allowed|can'?t generate|não (?:podemos|posso) gerar|unsafe|nsfw/.test(t)) {
        return { tipo: "politica", msg: "O site recusou o prompt (política de conteúdo)." };
      }
      if (/busy|ocupad|server|servidor|something went wrong|algo deu errado|failed to generate|falha ao gerar|não foi possível gerar|try again/.test(t)) {
        return { tipo: "servidor", msg: t.slice(0, 140) };
      }
    }
    return null;
  }

  /* ------------------------------------------------------------------ *
   *  4. Rede do Flow (`batchexecute` → `/asb/<chave>` do próprio prompt)
   * ------------------------------------------------------------------ */

  const plano = (t) =>
    String(t || "")
      .toLowerCase()
      .normalize("NFD")
      .replace(/[^a-z0-9]/g, "");
  const desescapar = (t) =>
    String(t || "").replace(/\\+u([0-9a-fA-F]{4})/g, (_, h) => String.fromCharCode(parseInt(h, 16)));

  function extrairUrlsFlowDaRede(texto, prompt) {
    const t = desescapar(texto);
    const chave = plano(prompt).slice(0, 80);
    if (chave.length < 8) return [];
    const re = /https:\/\/(?:lh3\.googleusercontent\.com|flow\.google\.com)(\/asb\/[A-Za-z0-9_-]{20,})/g;
    const achadas = [];
    let m;
    while ((m = re.exec(t))) {
      const janela = plano(t.slice(Math.max(0, m.index - 6000), m.index + 1500));
      if (janela.includes(chave)) {
        const url = `https://flow.google.com${m[1]}`;
        if (!achadas.includes(url)) achadas.push(url);
      }
    }
    return achadas;
  }

  /* ------------------------------------------------------------------ *
   *  5. Estado de geração e coleta de resultados (mídia e texto)
   * ------------------------------------------------------------------ */

  function estaOcupado(adapter) {
    const porSeletor = bySelectors(adapter.busy);
    if (porSeletor) return true;
    return [...document.querySelectorAll("button, [role='button']")].some((b) => {
      if (!visivel(b)) return false;
      const t = (b.getAttribute("aria-label") || "") + " " + (b.textContent || "");
      return /(\bstop\b|parar|cancelar|cancel)/i.test(t);
    });
  }

  function bySelectorsAll(list) {
    for (const sel of list || []) {
      let nodes = [];
      try {
        nodes = [...document.querySelectorAll(sel)];
      } catch {
        continue;
      }
      const ok = nodes.filter((n) => visivel(n) || (n.innerText || "").trim().length > 0);
      if (ok.length) return ok;
    }
    return [];
  }

  function textosResultado(adapter) {
    return bySelectorsAll(adapter.result)
      .map((x) => (x.innerText || x.textContent || "").trim())
      .filter(Boolean);
  }

  function srcDe(el) {
    if (!el) return "";
    if (el.tagName === "VIDEO") {
      return el.currentSrc || el.src || (el.querySelector("source") || {}).src || "";
    }
    return el.currentSrc || el.src || "";
  }

  function elementosMidia(querVideo) {
    const out = [];
    if (querVideo !== false) {
      for (const v of document.querySelectorAll("video")) {
        if (dentroDoDock(v)) continue;
        const r = v.getBoundingClientRect();
        if (r.width < 120 || r.height < 100) continue;
        if (!srcDe(v)) continue;
        out.push(v);
      }
    }
    if (querVideo !== true) {
      for (const i of document.querySelectorAll("img")) {
        if (dentroDoDock(i)) continue;
        const src = srcDe(i);
        if (!src || src.startsWith("data:image/svg")) continue;
        const r = i.getBoundingClientRect();
        const nw = i.naturalWidth || r.width;
        const nh = i.naturalHeight || r.height;
        if (r.width < 140 || r.height < 120 || nw < 256 || nh < 200) continue;
        out.push(i);
      }
    }
    return out;
  }

  async function paraDataUrl(url, limiteMb) {
    try {
      const res = await fetch(url, { credentials: "include" }).catch(() => fetch(url, { credentials: "omit" }));
      if (!res || !res.ok) return { motivo: "não consegui baixar a mídia do site" };
      const blob = await res.blob();
      if (!/^(image|video)\//.test(blob.type)) return { motivo: "o arquivo não é imagem nem vídeo" };
      if (blob.size > limiteMb * 1024 * 1024) {
        return { motivo: `grande demais para enviar ao PANDORA (${Math.round(blob.size / 1048576)} MB, limite ${limiteMb} MB)` };
      }
      const ext = /video\/mp4/.test(blob.type)
        ? "mp4"
        : /video\/webm/.test(blob.type)
          ? "webm"
          : /image\/png/.test(blob.type)
            ? "png"
            : /image\/jpe?g/.test(blob.type)
              ? "jpg"
              : "webp";
      return await new Promise((resolve) => {
        const fr = new FileReader();
        fr.onload = () => resolve({ dataUrl: fr.result, ext });
        fr.onerror = () => resolve({ motivo: "falha ao ler a mídia" });
        fr.readAsDataURL(blob);
      });
    } catch {
      return { motivo: "não consegui baixar a mídia do site" };
    }
  }

  // teste real no Flow (03/12): o endereço /asb/ sem sufixo devolve a miniatura de 512 px; o próprio site pede "=s1600".
  // "=s0" pede o tamanho original; se o site recusar, cai para 1600 e, por último, para o endereço puro. Só para imagem.
  async function baixarMidia(src, limiteMb, imagem) {
    if (!imagem || !/flow\.google\.com\/asb\/[^=?]+$/.test(src)) return paraDataUrl(src, limiteMb);
    let r;
    for (const sufixo of ["=s0", "=s1600", ""]) {
      r = await paraDataUrl(src + sufixo, limiteMb);
      if (r && r.dataUrl && r.ext !== "mp4" && r.ext !== "webm") return r;
    }
    return r;
  }

  function areaPrincipal() {
    return document.querySelector("main") || document.querySelector("[role='main']") || document.body;
  }

  function textoDaArea() {
    try {
      return areaPrincipal().innerText || "";
    } catch {
      return "";
    }
  }

  function textoNovo(adapter, antesArea, antesQtd) {
    const lista = textosResultado(adapter);
    if (lista.length > antesQtd) return lista[lista.length - 1];
    const agora = textoDaArea();
    if (agora.length > antesArea.length && agora.startsWith(antesArea)) {
      const novo = agora.slice(antesArea.length).trim();
      if (novo.length > 1) return novo;
    }
    if (lista.length) return lista[lista.length - 1];
    return "";
  }

  async function esperar(pred, timeoutMs, step = 400) {
    const fim = Date.now() + timeoutMs;
    while (Date.now() < fim) {
      try {
        if (await pred()) return true;
      } catch {
        /* ignora */
      }
      await sleep(step);
    }
    return false;
  }

  async function esperarValor(fn, timeoutMs, step = 300) {
    const fim = Date.now() + timeoutMs;
    while (Date.now() < fim) {
      let v = null;
      try {
        v = fn();
      } catch {
        v = null;
      }
      if (v) return v;
      await sleep(step);
    }
    return null;
  }

  /* ------------------------------------------------------------------ *
   *  6. Execução completa de um job
   * ------------------------------------------------------------------ */

  async function executar(job) {
    let adapter = job.adapter || {};
    const options = job.options || {};
    const useDebugger = Boolean(job.useDebugger);

    try {
      const got = await chrome.storage.local.get("asAdapters");
      const ov = got.asAdapters && got.asAdapters[adapter.id];
      if (ov) adapter = { ...adapter, ...ov };
    } catch {
      /* sem overrides */
    }

    const bloq0 = checarBloqueio();
    textoRecente = "";
    if (bloq0) return { ok: false, ...bloq0 };

    const modo = modoEfetivo(adapter, options);
    const querVideo = options.mediaType === "video" ? true : options.mediaType === "image" ? false : null;
    const qtdEsperada = Math.max(1, Math.min(4, Number(options.count) || 1));
    const timeout = Math.max(30000, Number(job.timeout) || 240000);

    report("procurando campo");
    const campo = await esperarValor(() => acharCampo(adapter), 25000);
    if (!campo) {
      return {
        ok: false,
        error:
          adapter.id === "flow"
            ? "Caixa de prompt não encontrada — abra ou crie um projeto no Flow."
            : "Caixa de prompt não encontrada — abra a tela de criação do site."
      };
    }

    // 1) Aplica opções específicas do site (Imagem/Vídeo, 1..4, 16:9, 1080p, Modelo)
    report("ajustando opções");
    const { applied, missingKeys } = await aplicarControlesDoSite(adapter, options, useDebugger);

    const promptFinal = montarPromptComOpcoes(job.prompt, adapter, options);
    const antesTexto = textosResultado(adapter).length;
    const antesMidia = new Set(elementosMidia( null ));
    const antesSrcs = new Set([...antesMidia].map(srcDe).filter(Boolean));
    const alertasAntes = new Set(textosDeAlerta());
    flowRespostas.length = 0;

    // 2) Digita o prompt
    report("digitando");
    const dig = await digitar(campo, promptFinal, useDebugger);
    if (!dig.ok) return { ok: false, error: "não consegui digitar no campo" };

    await sleep(500);

    // 3) Espera até 15s pelo botão de enviar habilitado e clica
    report("enviando");
    const botao = await esperarValor(() => acharEnviar(adapter, campo), 15000, 400);
    if (!botao) return { ok: false, error: "botão de enviar não habilitou em 15s" };

    await clicarElemento(botao, useDebugger);
    textoRecente = "";

    // a caixa deve esvaziar depois do envio; se não esvaziar, só avisa (não derruba o pedido)
    const vazia = () => !(campo.value ?? campo.innerText ?? campo.textContent ?? "").trim();
    if (!(await esperar(vazia, 5000, 250))) report("enviado, mas a caixa não esvaziou (conferir no site)");

    await esperar(() => estaOcupado(adapter), 5000, 300);

    /* ---------- MODO MÍDIA (Flow, Dreamina, Meta AI imagem/vídeo, etc.) ---------- */
    if (modo === "media") {
      report(querVideo ? "gerando vídeo" : "gerando mídia");
      const urlsColetadas = [];
      const fim = Date.now() + timeout;
      let primeiroAchadoEm = 0;

      while (Date.now() < fim) {
        await sleep(900);

        const bloq = checarBloqueio();
        if (bloq) return { ok: false, ...bloq };

        const err = erroDoSite(alertasAntes);
        if (err) {
          return {
            ok: false,
            error: err.msg,
            skipRetry: err.tipo === "politica",
            politica: err.tipo === "politica"
          };
        }

        // a) Rede do Flow (`batchexecute` amarrado ao prompt)
        while (flowRespostas.length) {
          const item = flowRespostas.shift();
          for (const u of extrairUrlsFlowDaRede(item.body, promptFinal)) {
            if (!urlsColetadas.includes(u) && !antesSrcs.has(u) && !entregues.has(u)) {
              urlsColetadas.push(u);
              if (!primeiroAchadoEm) primeiroAchadoEm = Date.now();
            }
          }
        }

        // b) Elementos novos na tela (tenta o tipo pedido; se o site exibe prévia em <img>, aceita qualquer mídia nova).
        //    No Flow com o depurador, só vale a rede (a): pela tela, a imagem atrasada do prompt anterior contava como nova
        //    e cada pedido levava a imagem do anterior (teste de 24/11, extensão 0.5.2).
        if (!(adapter.id === "flow" && useDebugger) && !estaOcupado(adapter)) {
          let novos = elementosMidia(querVideo).filter(
            (el) => !antesMidia.has(el) && !antesSrcs.has(srcDe(el))
          );
          if (!novos.length && querVideo !== null) {
            novos = elementosMidia(null).filter(
              (el) => !antesMidia.has(el) && !antesSrcs.has(srcDe(el))
            );
          }
          for (const el of novos) {
            const s = srcDe(el);
            if (s && !urlsColetadas.includes(s) && !entregues.has(s)) {
              urlsColetadas.push(s);
              if (!primeiroAchadoEm) primeiroAchadoEm = Date.now();
            }
          }
        }

        // Se já bateu a quantidade pedida (1..4), ou se já chegou pelo menos 1 e passaram 4s sem mais nada
        if (urlsColetadas.length >= qtdEsperada) break;
        if (urlsColetadas.length > 0 && !estaOcupado(adapter) && Date.now() - primeiroAchadoEm > 4000) break;
      }

      if (!urlsColetadas.length) {
        return { ok: false, error: "nenhuma mídia nova apareceu no tempo limite", applied, missing: missingKeys };
      }

      await sleep(900);
      report("baixando");

      const outputs = [];
      let motivo = "";
      for (const src of urlsColetadas.slice(0, Math.max(qtdEsperada, 4))) {
        // pedido do PANDORA: os bytes vão junto (a entrega não depende de cookie nem do endereço continuar valendo)
        if (job.dados) {
          const conv = await baixarMidia(src, 40, querVideo !== true);
          if (conv && conv.dataUrl) {
            outputs.push({ kind: "url", value: conv.dataUrl, ext: conv.ext });
            entregues.add(src);
          } else motivo = (conv && conv.motivo) || "falha ao converter a mídia";
          continue;
        }
        if (src.startsWith("blob:") || /flow\.google\.com\/asb\//.test(src)) {
          const conv = await baixarMidia(src, 40, querVideo !== true);
          if (conv && conv.dataUrl) {
            outputs.push({ kind: "url", value: conv.dataUrl, ext: conv.ext });
            entregues.add(src);
            continue;
          }
          motivo = (conv && conv.motivo) || "falha ao converter a mídia";
        }
        outputs.push({ kind: "url", value: src });
        entregues.add(src);
      }

      return outputs.length
        ? { ok: true, outputs, applied, missing: missingKeys }
        : { ok: false, error: motivo || "mídia encontrada mas sem URL utilizável", applied, missing: missingKeys };
    }

    /* ---------- MODO TEXTO ---------- */
    report("aguardando resposta");
    await sleep(900);
    const antesArea = textoDaArea();

    let ultimo = "";
    let estavel = 0;
    const fim = Date.now() + timeout;

    while (Date.now() < fim) {
      await sleep(600);

      const bloq = checarBloqueio();
      if (bloq) return { ok: false, ...bloq };

      if (estaOcupado(adapter)) {
        estavel = 0;
        continue;
      }

      const novo = textoNovo(adapter, antesArea, antesTexto);
      if (!novo) continue;

      if (novo === ultimo) estavel += 1;
      else {
        estavel = 0;
        ultimo = novo;
      }

      if (estavel >= 2 && ultimo.length > 1) {
        return { ok: true, outputs: [{ kind: "text", value: ultimo }], applied, missing: missingKeys };
      }
    }

    if (ultimo) return { ok: true, outputs: [{ kind: "text", value: ultimo }], applied, missing: missingKeys };
    return { ok: false, error: "resposta não apareceu no tempo limite", applied, missing: missingKeys };
  }

  /* ------------------------------------------------------------------ *
   *  7. Dock flutuante na página (Shadow DOM com a paleta do PANDORA STUDIO)
   *     Mostra os botões do site atual (Saída, Qtd 1..4, Proporção, Resolução,
   *     Modelo) e permite aplicar na hora ou enfileirar direto da aba.
   * ------------------------------------------------------------------ */

  function montarDock() {
    if (document.getElementById(dockHostId)) return;
    if (typeof asSiteForHost !== "function") return;
    const site = asSiteForHost(location.hostname);
    if (!site || site.id === "generic") return;

    const host = document.createElement("div");
    host.id = dockHostId;
    document.documentElement.appendChild(host);
    const root = host.attachShadow({ mode: "open" });

    root.innerHTML = `
      <style>
        :host { all: initial; }
        .dock {
          position: fixed; right: 14px; bottom: 14px; z-index: 2147483646;
          width: 288px; color: #f6efe6;
          font: 12px/1.4 ui-sans-serif, -apple-system, "Segoe UI", Roboto, sans-serif;
          background: linear-gradient(180deg, #241a31, #1d1528);
          border: 1px solid #4c3b5f; border-radius: 14px;
          box-shadow: 0 12px 34px rgba(0,0,0,.65); overflow: hidden;
        }
        .dock.min { width: auto; border-radius: 999px; }
        .dock.min .corpo { display: none; }
        .cab {
          display: flex; align-items: center; gap: 8px;
          padding: 7px 10px;
          background: linear-gradient(90deg, #2b1c40, #1c1428 50%, #2a1c12);
          border-bottom: 1px solid #efaa4540;
          cursor: pointer; user-select: none;
        }
        .dock.min .cab { border-bottom: 0; padding: 6px 12px; }
        .pt { width: 7px; height: 7px; border-radius: 50%; background: #efaa45; box-shadow: 0 0 8px #efaa45; }
        .tit {
          flex: 1; font: 600 10.5px "Trajan Pro 3", Cinzel, Georgia, serif;
          letter-spacing: .14em; color: #f6efe6;
        }
        .minbt {
          all: unset; cursor: pointer; color: #a898b2; font-size: 12px;
          padding: 0 4px;
        }
        .minbt:hover { color: #efaa45; }
        .corpo { padding: 9px 10px 10px; display: flex; flex-direction: column; gap: 6px; }
        .ctrl { display: flex; align-items: center; gap: 6px; }
        .clabel {
          width: 62px; flex: none; font: 500 8.5px "Trajan Pro 3", Cinzel, Georgia, serif;
          letter-spacing: .12em; text-transform: uppercase; color: #a898b2;
        }
        .pills { display: flex; gap: 4px; flex-wrap: wrap; flex: 1; }
        .pill {
          all: unset; cursor: pointer;
          padding: 3px 8px; border-radius: 7px;
          border: 1px solid #3a2d49; background: #150f1d;
          color: #d6cad8; font-size: 10.5px;
        }
        .pill:hover { border-color: #a070e0; color: #f6efe6; }
        .pill.on {
          background: linear-gradient(180deg, #efaa4530, #efaa4518);
          border-color: #efaa45; color: #f7c56e; font-weight: 600;
        }
        select {
          flex: 1; background: #120c1a; color: #f6efe6;
          border: 1px solid #4c3b5f; border-radius: 7px;
          padding: 3px 6px; font: inherit; font-size: 10.5px;
        }
        .acoes { display: flex; gap: 6px; margin-top: 3px; }
        .bt {
          all: unset; cursor: pointer; flex: 1; text-align: center;
          padding: 5px 8px; border-radius: 8px;
          border: 1px solid #4c3b5f; background: #1f1729;
          color: #d6cad8; font-size: 10.5px; font-weight: 600;
        }
        .bt:hover { border-color: #a070e0; color: #f6efe6; }
        .bt.amb { background: #efaa45; border-color: #efaa45; color: #1a1206; }
        .bt.amb:hover { background: #f7c56e; }
        .st { font-size: 10px; color: #a898b2; min-height: 13px; }
        .st.ok { color: #f7c56e; }
        .st.err { color: #ff8f6b; }
      </style>
      <div class="dock min" id="dock">
        <div class="cab" id="cab" title="Abrir/recolher PANDORA Hub">
          <span class="pt"></span>
          <span class="tit">PANDORA · ${site.name.toUpperCase()}</span>
          <button class="minbt" id="toggle" type="button">▾</button>
        </div>
        <div class="corpo">
          <div id="ctrls"></div>
          <div class="acoes">
            <button class="bt amb" id="aplicar" type="button">Aplicar no site</button>
          </div>
          <div class="st" id="st"></div>
        </div>
      </div>
    `;

    const dock = root.getElementById("dock");
    const ctrlsEl = root.getElementById("ctrls");
    const stEl = root.getElementById("st");
    let opts = asDefaultSiteOptions(site);

    root.getElementById("cab").addEventListener("click", () => {
      dock.classList.toggle("min");
    });

    function desenharControles() {
      ctrlsEl.innerHTML = "";
      for (const c of site.controls || []) {
        const row = document.createElement("div");
        row.className = "ctrl";
        const lab = document.createElement("span");
        lab.className = "clabel";
        lab.textContent = c.label;
        row.appendChild(lab);

        if (c.type === "select") {
          const sel = document.createElement("select");
          for (const o of c.options || []) {
            const op = document.createElement("option");
            op.value = o.value;
            op.textContent = o.label;
            if (String(opts[c.key] ?? "") === String(o.value)) op.selected = true;
            sel.appendChild(op);
          }
          sel.addEventListener("change", async () => {
            opts[c.key] = sel.value;
            await askBg({ type: "as:setSiteOptions", siteId: site.id, options: { [c.key]: sel.value } });
          });
          row.appendChild(sel);
        } else {
          const box = document.createElement("div");
          box.className = "pills";
          for (const o of c.options || []) {
            const b = document.createElement("button");
            b.type = "button";
            b.className = "pill" + (String(opts[c.key] ?? "") === String(o.value) ? " on" : "");
            b.textContent = o.label;
            b.addEventListener("click", async () => {
              opts[c.key] = o.value;
              desenharControles();
              await askBg({ type: "as:setSiteOptions", siteId: site.id, options: { [c.key]: o.value } });
            });
            box.appendChild(b);
          }
          row.appendChild(box);
        }
        ctrlsEl.appendChild(row);
      }
    }

    root.getElementById("aplicar").addEventListener("click", async () => {
      stEl.className = "st";
      stEl.textContent = "aplicando no site…";
      const res = await aplicarControlesDoSite(site, opts, Boolean(site.useDebugger));
      if (res.missing && res.missing.length) {
        stEl.className = "st err";
        stEl.textContent = "não achei na tela: " + res.missing.join(", ");
      } else {
        stEl.className = "st ok";
        stEl.textContent = "✓ " + (res.applied.join(" · ") || "opções aplicadas");
      }
    });

    askBg({ type: "as:get" }).then((r) => {
      if (r && r.siteOptions && r.siteOptions[site.id]) {
        opts = { ...opts, ...r.siteOptions[site.id] };
      }
      desenharControles();
    });

    chrome.runtime.onMessage.addListener((msg) => {
      if (msg && msg.type === "as:stateChanged") {
        askBg({ type: "as:get" }).then((r) => {
          if (r && r.siteOptions && r.siteOptions[site.id]) {
            opts = { ...opts, ...r.siteOptions[site.id] };
            desenharControles();
          }
        });
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", montarDock);
  } else {
    montarDock();
  }

  /* ------------------------------------------------------------------ *
   *  8. Mensagens do background
   * ------------------------------------------------------------------ */

  chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
    if (!msg || typeof msg !== "object") return undefined;

    if (msg.type === "as:ping") {
      sendResponse({ ok: true, url: location.href });
      return true;
    }

    if (msg.type === "as:flowNet") {
      flowRespostas.push({ url: msg.url, body: msg.body, at: Date.now() });
      if (flowRespostas.length > 25) flowRespostas.shift();
      return undefined;
    }

    if (msg.type === "as:applyControls") {
      (async () => {
        try {
          const r = await aplicarControlesDoSite(msg.adapter, msg.options, Boolean(msg.useDebugger));
          sendResponse({ ok: true, ...r });
        } catch (e) {
          sendResponse({ ok: false, error: String((e && e.message) || e) });
        }
      })();
      return true;
    }

    if (msg.type === "as:run") {
      (async () => {
        try {
          const res = await executar(msg.job || {});
          sendResponse(res);
        } catch (e) {
          sendResponse({ ok: false, error: String(e && e.message ? e.message : e) });
        }
      })();
      return true;
    }

    return undefined;
  });
})();
