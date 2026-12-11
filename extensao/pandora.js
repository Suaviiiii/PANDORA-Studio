// PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
// SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
/* PANDORA Hub — ponte com o PANDORA (http://127.0.0.1, na porta que veio com o código; 4330 se não veio). É o ÚNICO arquivo que fala com ele; a página do site nunca fala.
   Mesmas rotas e mesmo código de instalação da extensão 0.5.2 (cabeçalho X-Pandora-Extensao, colado uma vez no painel):
   - lê a fila da produção (/api/navegador/fila) e as cenas do projeto escolhido (/api/navegador/pedidos) e põe cada pedido
     na fila da extensão, com Imagem/Vídeo e a proporção que o PANDORA pediu;
   - devolve o resultado (/api/receber-imagem?fila=<id> ou ?projeto=&nome=cena_N);
   - avisa quando o site pede verificação (/api/navegador/verificacao) e tira a pausa no Iniciar (/api/navegador/continuar);
   - conta o que a extensão vê (/api/navegador/painel) e grava a rede do Flow para o mapa (/api/navegador/rede).
   Pedido que sumiu da fila do PANDORA (a produção desistiu) sai da fila da extensão. Nada aqui lê senha ou cookie. */

const PORTA_PADRAO = 4330;
const PANDORA_SEM_CODIGO = { ok: false, sem_codigo: true,
  motivo: "Falta o código do PANDORA: no PANDORA, abra Geração no navegador › Conectar a extensão, copie o código e cole aqui." };
const ID_FILA = /^[0-9a-f]{16}$/, ID_PROJETO = /^[\w-]+$/, ID_CENA = /^cena_\d{1,4}$/;
const VERIFICACAO = { captcha: "robo", "atividade incomum": "suspeita", limite: "limite" };

async function pandoraChamar(caminho, op = {}) {
  const { pandora_codigo: codigo, pandora_porta: p } = await chrome.storage.local.get(["pandora_codigo", "pandora_porta"]);
  if (!codigo) return PANDORA_SEM_CODIGO;
  const porta = Number(p) || PORTA_PADRAO;
  const { tempo = 15_000, ...resto } = op;  // o envio do arquivo passa 120 s
  let r;
  try {
    r = await fetch(`http://127.0.0.1:${porta}${caminho}`, { ...resto, signal: AbortSignal.timeout(tempo),
      headers: { ...(resto.headers || {}), "X-Pandora-Extensao": codigo } });
  } catch (e) {
    throw new Error(e && e.name === "TimeoutError"
      ? `O PANDORA demorou demais para responder na porta ${porta}.`
      : `O PANDORA não respondeu na porta ${porta}. Ele está aberto?`);
  }
  if (r.status === 401) return PANDORA_SEM_CODIGO;
  try { return await r.json(); } catch { return { ok: false, erro: `resposta inesperada do PANDORA (HTTP ${r.status}, porta ${porta})` }; }
}
const pandoraJson = (caminho, corpo) =>
  pandoraChamar(caminho, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) });

async function pandoraGuardarCodigo(texto) {  // o código copiado da tela do PANDORA (ex.: 3f9a-0c21-77be-d410@4330)
  const m = String(texto || "").trim().toLowerCase().match(/^([0-9a-f]{4}(?:-[0-9a-f]{4}){3})(?:@(\d{1,5}))?$/);
  if (!m || (m[2] && (m[2] < 1024 || m[2] > 65535))) return { ok: false, error: "código inválido: copie de novo no PANDORA" };
  await chrome.storage.local.set({ pandora_codigo: m[1], ...(m[2] ? { pandora_porta: Number(m[2]) } : {}) });
  return { ok: true };
}

// o PANDORA manda as opções de cada site e o site dos pedidos: o PANDORA vence nas chaves presentes ("" = apaga a escolha guardada)
async function pandoraAplicarOpcoes(p) {
  const opcoes = p.opcoes && typeof p.opcoes === "object" ? p.opcoes : {};
  const sp = AS_SITES.find((s) => s.id === p.site_pedidos && s.mode === "media");
  await travar(async () => {
    const { [SITE_OPTS_KEY]: salvo } = await chrome.storage.local.get(SITE_OPTS_KEY);
    const todos = { ...(salvo || {}) };
    for (const site of AS_SITES) {
      const mandou = Object.entries(opcoes[site.id] || {}).filter(([, v]) => v != null && typeof v !== "object");
      const novo = Object.fromEntries(mandou.filter(([, v]) => v !== ""));
      const vazias = mandou.filter(([, v]) => v === "").map(([k]) => k);  // "" = como estiver no site: apaga a escolha guardada
      if (!Object.keys(novo).length && !vazias.some((k) => todos[site.id] && k in todos[site.id])) continue;
      const atual = { ...asDefaultSiteOptions(site), ...(todos[site.id] || {}) };
      todos[site.id] = { ...atual, ...novo };
      for (const k of vazias) delete todos[site.id][k];
    }
    if (JSON.stringify(todos) !== JSON.stringify(salvo || {})) await chrome.storage.local.set({ [SITE_OPTS_KEY]: todos });
    const st = await getSettings();
    if (sp && st.pandoraSite !== sp.id) await chrome.storage.local.set({ [SETTINGS_KEY]: { ...st, pandoraSite: sp.id } });
  });
}

// o que a tela da extensão mostra sobre o PANDORA (guardado a cada leitura)
async function pandoraGravarEstado(patch) {
  const { pandora_estado: e } = await chrome.storage.local.get("pandora_estado");
  await chrome.storage.local.set({ pandora_estado: { ...(e || {}), ...patch, quando: Date.now() } });
}

// uma leitura: fila da produção + cenas do projeto escolhido → fila da extensão. Chamada pelo alarme (30 s) e entre os pedidos;
// a fila continua sendo lida enquanto um pedido roda (o PANDORA desiste da fila sem leitor em 90 s).
let pandoraLendo = false;
async function pandoraLer() {
  let settings = await getSettings();
  if (!settings.atenderPandora || pandoraLendo) return;
  pandoraLendo = true;
  try {
    const { pandora_estado: antes } = await chrome.storage.local.get("pandora_estado");  // a leitura anterior
    let site = asSiteById(settings.pandoraSite || "flow");
    const aba = await acharAba(site);
    const host = aba && aba.url ? new URL(aba.url).host : "";
    const retomou = Boolean(aba && /\/project\//.test(aba.url || "")) && await retomarSemProjeto();
    // o site da aba e a versão vão junto: a tela Conexões diz "vista há X s, na aba Y" e acusa pasta velha
    const p = await pandoraChamar(`/api/navegador/pedidos?site=${encodeURIComponent(host)}&v=${chrome.runtime.getManifest().version}`);
    await pandoraAplicarOpcoes(p);
    settings = await getSettings();
    site = asSiteById(settings.pandoraSite || "flow");
    if (!p.ok) {
      await pandoraGravarEstado({ ok: false, erro: p.motivo || p.erro || "o PANDORA recusou", sem_codigo: !!p.sem_codigo, pausado: !!p.verificacao });
      return;
    }
    const f = await pandoraChamar("/api/navegador/fila");
    if (!Array.isArray(f.pedidos)) {  // sem resposta boa não se mexe na fila (senão os pendentes seriam apagados)
      await pandoraGravarEstado({ ok: false, erro: f.motivo || f.erro || "o PANDORA não mandou a fila", sem_codigo: !!f.sem_codigo });
      return;
    }
    const fila = f.pedidos.filter((x) => ID_FILA.test(String(x.id)));
    const projeto = (p.projetos || []).find((x) => x.nome === settings.pandoraProjeto);
    // cena cuja imagem já chegou não é gerada de novo
    const cenas = projeto ? (projeto.pedidos || []).filter((x) => ID_CENA.test(String(x.cena)) && !x.chegou && !x.na_cena) : [];
    const { pandora_porta: porta } = await chrome.storage.local.get("pandora_porta");
    await pandoraGravarEstado({ ok: true, erro: "", sem_codigo: false, pausado: !!f.pausado, na_fila: fila.length, porta: Number(porta) || PORTA_PADRAO,
      projetos: (p.projetos || []).map((x) => ({ nome: x.nome, titulo: x.titulo, cenas: (x.pedidos || []).length })) });
    if (f.pausado) return;  // fila vazia por pausa não é "a produção desistiu": não apaga os pendentes
    await pandoraSincronizar(settings, site, fila, projeto ? projeto.nome : "", cenas);
    // a leitura anterior viu o PANDORA pausado por um aviso e agora ele não está: a pessoa clicou em Continuar lá.
    // A fila volta depois da sincronia, que já tirou o pedido que a produção largou
    if ((antes && antes.pausado && await retomarParou()) || retomou) bombear();
  } catch (e) {
    await pandoraGravarEstado({ ok: false, erro: e.message });
  } finally {
    pandoraLendo = false;
  }
}

const pandoraSincronizar = (...a) => travar(() => pandoraSincronizarLivre(...a));
async function pandoraSincronizarLivre(settings, site, fila, projeto, cenas) {
  const s = await getState();
  const chave = (j) => j.pandora && (j.pandora.fila || `${j.pandora.projeto}/${j.pandora.cena}`);
  const vivos = new Set([...fila.map((x) => x.id), ...cenas.map((x) => `${projeto}/${x.cena}`)]);
  // pedido que a produção largou (ou que chegou por outro caminho): sai da fila, a não ser o que está rodando agora
  const antes = s.queue.length;
  s.queue = s.queue.filter((j) => !j.pandora || j.status !== "pending" || vivos.has(chave(j)));
  const ja = new Set(s.queue.filter((j) => j.pandora && j.status !== "done").map(chave));
  let novos = 0;
  // só mediaType, aspect e count vão no job; o resto das opções do site é juntado na hora, por rodarJob
  // a fila da produção vem na frente das cenas do projeto
  for (const x of fila) {
    if (ja.has(x.id)) continue;
    s.queue.push({ id: uid(), siteId: site.id, prompt: String(x.prompt || ""), status: "pending", folder: "",
      options: { mediaType: x.video ? "video" : "image", aspect: x.retrato ? "9:16" : "16:9", count: "1" },
      pandora: { fila: x.id, pasta: x.pasta || "" } });
    novos++;
  }
  for (const x of cenas) {
    if (ja.has(`${projeto}/${x.cena}`)) continue;
    s.queue.push({ id: uid(), siteId: site.id, prompt: String(x.prompt || ""), status: "pending", folder: "",
      options: { mediaType: "image", aspect: x.retrato ? "9:16" : "16:9", count: "1" }, pandora: { projeto, cena: x.cena } });
    novos++;
  }
  if (!novos && s.queue.length === antes) return;
  if (novos && !s.running && !s.pausedReason) s.running = true;  // atender o PANDORA = enviar sozinho, um por vez
  await setState(s);
  if (s.running) bombear();
}

// o resultado do pedido vai para o PANDORA: a 1.ª imagem ou vídeo (a página já mandou os bytes como data URL)
async function pandoraEntregar(job, res) {
  const o = (res.outputs || []).find((x) => x.kind === "url" && String(x.value).startsWith("data:"));
  if (!o) return { ok: false, error: "o resultado chegou sem os bytes da imagem" };
  const p = job.pandora;
  const extra = `&site=${encodeURIComponent(job.siteId)}&faltou=${encodeURIComponent((res.missing || []).join(",").replace(/[^\w,]/g, "").slice(0, 120))}`;
  try {
    const corpo = await (await fetch(o.value)).blob();
    let r;
    if (p.fila) {
      if (!ID_FILA.test(p.fila)) return { ok: false, error: "pedido inválido" };
      r = await pandoraChamar(`/api/receber-imagem?fila=${p.fila}${extra}`, { method: "POST", body: corpo, tempo: 120_000 });
    } else {
      if (!ID_PROJETO.test(p.projeto) || !ID_CENA.test(p.cena)) return { ok: false, error: "pedido inválido" };
      r = await pandoraChamar(`/api/receber-imagem?projeto=${encodeURIComponent(p.projeto)}&nome=${encodeURIComponent(p.cena)}${extra}`,
        { method: "POST", body: corpo, tempo: 120_000 });
    }
    if (r && r.ok) return { ok: true };
    const erro = (r && (r.erro || r.motivo)) || "o PANDORA recusou a imagem";
    // a produção já desistiu do pedido (o prazo dela passou) e o PANDORA o apagou: o site gerou, não é falha dele
    return { ok: false, error: erro, vencido: Boolean(p.fila) && erro === "pedido da fila inválido" };
  } catch (e) {  // a geração deu certo: quem chama salva o arquivo em Downloads em vez de gerar de novo
    return { ok: false, error: String((e && e.message) || e) };
  }
}

// a extensão parou sozinha (pausa de segurança ou 3 falhas seguidas; "sem_projeto": sem a aba do projeto do Flow ou com o
// login vencido): o PANDORA mostra o aviso e a produção não espera a imagem
async function pandoraParou(tipo = "parou") {
  if ((await getSettings()).atenderPandora) await pandoraJson("/api/navegador/verificacao", { tipo }).catch(() => {});
}

// o site recusou o prompt (política de conteúdo): a produção que espera este pedido segue na hora, sem os 5 min
async function pandoraRecusado(fila) {
  if (ID_FILA.test(fila) && (await getSettings()).atenderPandora) await pandoraJson("/api/navegador/recusado", { fila }).catch(() => {});
}

// o site pediu verificação de robô, acusou atividade incomum ou limite → o PANDORA pausa a fila e mostra o aviso
async function pandoraVerificacao(halt) {
  const aviso = VERIFICACAO[halt];
  if (!aviso || !(await getSettings()).atenderPandora) return;
  await pandoraJson("/api/navegador/verificacao", { tipo: aviso }).catch(() => {});
}

// o Iniciar da extensão tira a pausa que o aviso pôs (a pausa dada à mão no PANDORA continua)
async function pandoraContinuar() {
  if (!(await getSettings()).atenderPandora) return;
  await pandoraChamar("/api/navegador/continuar", { method: "POST" }).catch(() => {});
}

// o que a extensão vê, para a tela Geração no navegador, o diagnóstico e a produção (que não espera com a fase "parado"):
// no máximo a cada 15 s, mas na hora quando a fase muda
let pandoraContado = 0, pandoraFase = "";
async function pandoraContar(extra = {}) {
  const [settings, s] = await Promise.all([getSettings(), getState()]);
  if (!settings.atenderPandora) return;
  const atual = s.queue.find((j) => j.status === "running");
  const fase = s.pausedReason ? "parado" : atual ? "esperando" : s.queue.some((j) => j.status === "pending") ? "pronto" : "sem pedido";
  if (fase === pandoraFase && Date.now() - pandoraContado < 15_000) return;
  pandoraContado = Date.now();
  pandoraFase = fase;
  await pandoraJson("/api/navegador/painel", { versao: chrome.runtime.getManifest().version, site: settings.pandoraSite || "flow",
    lote: s.running, fase,
    erro: s.pausedReason || (atual && atual.error) || "", entregues: s.queue.filter((j) => j.pandora && j.status === "done").length,
    falhas: s.queue.filter((j) => j.pandora && j.status === "error").length, ...extra }).catch(() => {});
}

// gravador da rede do Flow (mapa em MAPA_FLOW.md): método, endereço, situação, tipo e o começo da resposta. Nunca cabeçalhos,
// cookies ou o corpo enviado. Vai para o PANDORA, que guarda em cache/rede_navegador (fora do git).
let pandoraLoteRede = [], pandoraEnvioRede = null;
function pandoraRede(r) {
  pandoraLoteRede.push({ quando: r.quando, metodo: r.metodo, url: r.url, situacao: r.status, mime: r.mime, bytes: r.bytes,
    resposta: r.resposta || "" });
  clearTimeout(pandoraEnvioRede);
  pandoraEnvioRede = setTimeout(async () => {
    const lote = pandoraLoteRede.splice(0);
    if ((await getSettings()).atenderPandora) pandoraJson("/api/navegador/rede", { eventos: lote }).catch(() => {});
  }, 3000);
}
