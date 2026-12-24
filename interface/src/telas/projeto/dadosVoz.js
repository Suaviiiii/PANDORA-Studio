// PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
// SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
import { api, enviarArquivo } from "../../api.js";
import { U, configurar } from "../../projeto.js";
import { emPortugues, roteiroLiberado, vozGemini } from "./comum.js";
import { IDIOMAS } from "../vozes/comum.js";

// a voz escolhida: as escolhas da tela (voz_painel) valem antes da configuração da produção (voz_cfg)
export const vozAtual = e => (e.voz_painel && e.voz_painel.voz_id) || (e.voz_cfg && e.voz_cfg.voz_id) || null;
// quem narra: o projeto escolhe; sem escolha vale o padrão de Conexões (voz_motor)
export const motorDe = (e, padrao) => e.voz || padrao || "vozlab";
export const MOTORES = [["vozlab", "Local · placa de vídeo"], ["gemini_tts", "Gemini · grátis"], ["epidemic", "Epidemic · API"], ["fish", "Fish Audio · API"], ["elevenlabs", "ElevenLabs · API"], ["google_tts", "Google · API"]];
export const AVISO_MOTOR = { vozlab: "O OmniVoice da placa vai narrar.", fish: "A Fish Audio vai narrar.", elevenlabs: "A ElevenLabs vai narrar.", epidemic: "A Epidemic Sound vai narrar.", google_tts: "A voz do Google vai narrar.", gemini_tts: "A voz do Gemini vai narrar." };
export const notaMotor = m => m === "fish"
  ? "A Fish Audio narra na nuvem com a voz escolhida abaixo (a mesma amostra da biblioteca). Sem chave, sem crédito ou fora do prazo vira pendência; nunca troca de voz sozinho."
  : m === "elevenlabs" ? "A ElevenLabs narra com uma voz da sua conta. Sem chave ou sem crédito vira pendência; nunca troca de voz sozinho."
  : m === "epidemic" ? "A Epidemic Sound narra com a sua voz ou uma do catálogo. Sem chave ou no limite de uso vira pendência; nunca troca de voz sozinho."
  : m === "google_tts" ? "O Google narra com uma das vozes dele em português do Brasil. Sem chave, sem cobrança ativa ou no limite de uso vira pendência; nunca troca de voz sozinho."
  : m === "gemini_tts" ? "O Gemini narra com uma das vozes prontas do Google, pela chave grátis do Google AI Studio, sem a placa de vídeo. Sem chave ou com a cota do dia no fim vira pendência; nunca troca de voz sozinho."
  : "O OmniVoice narra na sua placa de vídeo, sem internet, com a voz escolhida abaixo. Se a sua placa não roda o motor de voz, escolha uma voz por API acima (a do Gemini é grátis).";
export const PROVEDOR = { vozlab_omnivoice: "OmniVoice na placa", fish_audio: "Fish Audio (API)", elevenlabs: "ElevenLabs (API)", google_tts: "Google (API)", epidemic_sound: "Epidemic Sound (API)", gemini_tts: "Gemini (API)", edge_tts: "Edge TTS", importado: "áudio importado" };
export const blocosDe = texto => String(texto || "").split(/\n\s*\n/).map(x => x.trim()).filter(Boolean);
export const inicial = n => ((String(n || "").match(/[\p{L}\p{N}]/u) || ["?"])[0]).toUpperCase();
export const amostraDe = id => `/api/vozlab/profiles/${U(id)}/sample-audio`;
// voz por API: para quem o texto vai e quem cobra (a confirmação de narrar diz isso, não "usa a placa de vídeo")
export const NUVEM = {
  fish: ["à Fish Audio", "o custo depende do modelo escolhido em Conexões; o modelo grátis não cobra"],
  elevenlabs: ["à ElevenLabs", "cobrança na sua conta"],
  epidemic: ["à Epidemic Sound", "usa a sua assinatura, com limite de locuções"],
  google_tts: ["ao Google", "cobrança na sua conta"],
  gemini_tts: ["ao Google (Gemini)", "grátis; no plano grátis o Google usa o texto"],
};
export const avisoNavegador = p => !p.usa_navegador ? "" : (p.entrada || {}).animado ? " O vídeo animado é desenhado e gravado pelo navegador, neste PC."
  : " O estilo de motion usa o navegador: a captura dos quadros usa um pouco do processador.";
const semAcento = t => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const minutos = (c, p) => Math.max(1, Math.round((c || 0) / ((p && p.cpm) || 900)));

// biblioteca de vozes com amostra, em ordem alfabética; favoritas à parte. Nunca lança: o erro vem no campo erro
export async function carregarVozes() {
  const [v, f] = await Promise.allSettled([api("/api/vozlab/omnivoice/voices"), api("/api/voz/favoritos")]);
  return {
    vozes: v.status === "fulfilled" ? (v.value.voices || []).filter(x => x.id !== "ov_design" && x.has_reference_audio)
      .sort((a, b) => String(a.name || "").localeCompare(String(b.name || ""), "pt-BR")) : [],
    erro: v.status === "rejected" ? (v.reason && v.reason.message) || String(v.reason) : "",
    favs: f.status === "fulfilled" ? f.value.ids || [] : []
  };
}
export const carregarEleven = () => api("/api/voz/elevenlabs/vozes");
export const carregarEpidemic = (id) => api("/api/voz/epidemic/vozes?projeto=" + encodeURIComponent(id));
export const carregarGoogle = () => api("/api/voz/google/vozes");
export const carregarGemini = id => api("/api/voz/gemini/vozes?projeto=" + U(id));
// vozes da conta (ElevenLabs, Epidemic) ou do serviço (Google, Gemini): o projeto guarda {id, nome}
export const CONTA = { elevenlabs: ["voz_eleven", "ElevenLabs"], epidemic: ["voz_epidemic", "Epidemic"], google_tts: ["voz_google", "Google"], gemini_tts: ["voz_gemini", "Gemini"] };

// busca sem acento por nome, descrição, idioma e gênero; sem busca, a escolhida, as favoritas e o idioma do projeto vêm primeiro
export function ordenarVozes(e, vozes, favs, busca, todas) {
  const q = semAcento(busca), escolhida = e.voz === "edge" ? null : vozAtual(e);
  // o nome da lista do projeto ("Inglês") vira o código das vozes ("en"); idioma digitado: as duas primeiras letras
  const lingua = emPortugues(e) ? "pt" : (IDIOMAS.find(([, n]) => n === e.idioma) || [semAcento(e.idioma).slice(0, 2)])[0];
  const daLingua = v => semAcento(v.language).startsWith(lingua) || (/portugu/.test(semAcento(v.description)) && lingua === "pt");
  const palavras = q.split(/\s+/).filter(Boolean);
  const acha = v => { const t = semAcento(`${v.name} ${v.alias || ""} ${v.description || ""} ${v.language || ""}`); return palavras.every(w => t.includes(w)); };
  const ordem = q ? [...vozes.filter(v => acha(v) && daLingua(v)), ...vozes.filter(acha)]
    : [...vozes.filter(v => v.id === escolhida), ...vozes.filter(v => favs.includes(v.id)), ...vozes.filter(daLingua), ...vozes];
  const unicas = [...new Map(ordem.map(v => [v.id, v])).values()];
  const lista = todas && !q ? unicas : unicas.slice(0, q ? 20 : 6);
  return { lista, total: unicas.length, escolhida, fora: !!escolhida && !vozes.some(v => v.id === escolhida) };
}

// o que a tela mostra e deixa fazer, com o motivo quando não deixa
export function situacao(p, bib, padrao) {
  const e = p.entrada || {}, motor = motorDe(e, padrao), rt = (p.roteiro && p.roteiro.texto) || "";
  const aprov = roteiroLiberado(p), rodando = p.estado === "rodando", edge = e.voz === "edge", conta = CONTA[motor];
  const atual = vozAtual(e), v = ((bib && bib.vozes) || []).find(x => x.id === atual), vc = conta ? e[conta[0]] || {} : {};
  const nome = edge ? "a voz da nuvem (Edge TTS)" : conta ? (vc.id ? `${motor === "gemini_tts" ? vozGemini(e) : vc.nome || vc.id} (${conta[1]})` : motor === "epidemic" ? "a sua voz (Epidemic)" : "")
    : (v ? v.name : (e.voz_painel || {}).voz_nome || atual || "") + (motor === "fish" && atual ? " (Fish Audio)" : "");
  const escolhida = !!(edge || motor === "epidemic" || (conta ? vc.id : atual));
  const pode = escolhida && !!rt && aprov && !rodando, podeImportar = !!rt && aprov && !rodando;
  const motivo = rodando ? "Espere a etapa atual terminar" : !rt ? "Ainda não há roteiro" : !aprov ? "Aprove o roteiro primeiro" : !escolhida ? "Escolha uma voz acima" : "";
  const cfg = e.voz_cfg || {};
  const persona = motor === "vozlab" && !!cfg.idioma_voz && !!(cfg.revisao || {}).voz_com_sotaque;
  const resumo = rt ? ` · ${(p.entrada || {}).animado ? "" : blocosDe(rt).length + " blocos · "}~${minutos(rt.length, p)} min de áudio ${edge || motor !== "vozlab" ? "pela internet" : "na placa de vídeo"}` : "";
  return { e, motor, rt, aprov, rodando, edge, nome, pode, podeImportar, motivo, persona, resumo };
}

// decisão de 01/12: o idioma falado segue o roteiro, nunca a voz. A tela manda só o idioma DA VOZ; o servidor põe o do roteiro
export function usarVoz(id, e, v) {
  const cfg = { ...(e.voz_cfg || {}), modo: "clone", origem: "biblioteca", voz_id: v.id, idioma_voz: v.language || null,
    revisao: { ...((e.voz_cfg || {}).revisao || {}), voz_com_sotaque: false }, texto_referencia: v.reference_text || "", instrucao: null };
  const painel = { pausas: "padrao", ...(e.voz_painel || {}), modo: "clone", origem: "biblioteca", voz_id: v.id, voz_nome: v.name, idioma: cfg.idioma, texto_referencia: cfg.texto_referencia };
  return configurar(id, { voz: e.voz === "fish" ? "fish" : "vozlab", voz_cfg: cfg, voz_painel: painel, voz_perfil: v.id });
}
export const usarEleven = (id, vozId, nome) => configurar(id, { voz: "elevenlabs", voz_eleven: { id: vozId, nome } });
export const usarEpidemic = (id, vozId, nome) => configurar(id, { voz: "epidemic", voz_epidemic: { id: vozId, nome } });
export const usarGoogle = (id, vozId, nome) => configurar(id, { voz: "google_tts", voz_google: { id: vozId, nome } });
// voz: { id, sotaque, jeito }; o servidor confere e põe o nome
export const usarGemini = (id, voz) => configurar(id, { voz: "gemini_tts", voz_gemini: voz });
export const usarNuvem = id => configurar(id, { voz: "edge" });
// o servidor confere chave, crédito e prazo na escolha: o erro aparece aqui, nunca na produção calada
export const mudarMotor = (id, m) => configurar(id, { voz: m });

// antes de narrar grava a voz como a produção espera; zera o áudio importado
function configVoz(id, e, padrao) {
  const m = motorDe(e, padrao);
  if (["edge", "elevenlabs", "google_tts", "gemini_tts", "epidemic"].includes(m)) return configurar(id, { voz: m, audio_importado: null, cortar_silencios: e.cortar_silencios !== false, alinhamento: "roteiro" });
  return configurar(id, { voz: m === "fish" ? "fish" : "vozlab", voz_cfg: e.voz_cfg || { modo: "clone", origem: (e.voz_painel || {}).origem || "biblioteca", voz_id: vozAtual(e) },
    ...(e.voz_painel ? { voz_painel: e.voz_painel } : {}), audio_importado: null, cortar_silencios: e.cortar_silencios !== false,
    alinhamento: "roteiro", voz_fonte: "omni", voz_perfil: vozAtual(e) });
}

// 100% automático segue até o vídeo pronto; Passo a passo para depois da voz. Devolve se é automático
export async function narrar(id, p, padrao) {
  const auto = !!p.automatico;
  await configVoz(id, p.entrada || {}, padrao);
  await api(`/api/projetos/${U(id)}/etapa`, auto ? { ate: "miniatura", refazer: !!p.voz, forcar: "voz" } : { ate: "voz", refazer: !!p.voz });
  return auto;
}

// prévia de 10 s: produção em blocos em Passo a passo; confere os blocos antes de mexer em qualquer coisa
export async function previa(id, p, padrao) {
  const B = await api(`/api/blocos/${U(id)}`);
  if (!B.ligado) throw new Error("Este projeto produz inteiro (Shorts, narração importada ou já narrado inteiro): não dá prévia.");
  await configVoz(id, p.entrada || {}, padrao);
  await api(`/api/blocos/${U(id)}/automatico`, { ligado: false });
  await api(`/api/projetos/${U(id)}/etapa`, { ate: "montagem" });
}

// o servidor grava o áudio e roda a etapa voz com ele, sem motor de voz
export const importarAudio = (id, arquivo) => enviarArquivo(`/api/projetos/${U(id)}/importar-audio`, arquivo);
