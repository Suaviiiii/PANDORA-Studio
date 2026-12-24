// PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
// SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
import { useEffect, useId, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { AudioLines, Play, Search, Square } from "lucide-react";
import { api } from "../../api.js";
import { semAcento } from "../../casco/conversa/dados.js";
import { hrefDe } from "../../rota.js";
import { CASCATA, ITEM } from "../projeto/comum.js";
import "../../estilo/voz-gemini.css";

const GENEROS = [["", "Todas"], ["Feminina", "Femininas"], ["Masculina", "Masculinas"]];
const itensDe = dados => (dados.regioes || []).flatMap(r => r.itens);

// a escolha guardada (no projeto ou no navegador) pode ser de antes do sotaque existir: completa o que falta
export const arrumar = (dados, v) => ({
  id: (dados.vozes || []).some(x => x.id === (v || {}).id) ? v.id : "",
  sotaque: itensDe(dados).some(s => s.id === (v || {}).sotaque) ? v.sotaque : "",
  jeito: (v || {}).jeito || "",
});
const frase = t => t.charAt(0).toUpperCase() + t.slice(1);
const limpo = t => t.trim().replace(/\s+/g, " ");  // como o servidor grava
export const mesmaVoz = (a, b) => a.id === b.id && a.sotaque === b.sotaque && limpo(a.jeito) === limpo(b.jeito);
export const nomeGemini = (dados, v, portugues = true) => {
  const s = portugues && itensDe(dados).find(x => x.id === v.sotaque);
  return v.id + (s ? ` · ${s.nome}` : "");
};

// amostra da voz: o servidor guarda cada uma, então pedir a mesma de novo só toca o arquivo
function useAmostra(escolha) {
  const audio = useRef(null), agora = useRef(escolha), aberto = useRef(true);
  const [a, setA] = useState({ estado: "", nota: "", erro: "" });
  agora.current = escolha;
  const parar = () => { if (audio.current) audio.current.pause(); };
  useEffect(() => { parar(); setA(x => (x.estado === "fazendo" ? x : { estado: "", nota: "", erro: "" })); }, [escolha]);
  useEffect(() => { aberto.current = true; return () => { aberto.current = false; parar(); }; }, []);
  const ouvir = async corpo => {
    setA({ estado: "fazendo", nota: "", erro: "" });
    try {
      const r = await api("/api/voz/gemini/amostra", corpo);
      if (!aberto.current) return;  // saiu da tela no meio do pedido: a amostra fica guardada, sem tocar
      if (agora.current !== escolha) { setA({ estado: "", nota: "", erro: "" }); return; }
      const nota = r.nova ? "Amostra nova: usou 1 pedido da cota grátis." : "Amostra guardada: não gastou a cota.";
      const som = new Audio(`/api/voz/gemini/amostra/${encodeURIComponent(r.id)}`);
      parar();
      audio.current = som;
      som.onended = som.onpause = () => { if (audio.current === som) setA(x => ({ ...x, estado: "" })); };
      setA({ estado: "tocando", nota, erro: "" });
      await som.play();
    } catch (e) {
      if (!aberto.current || e.name === "AbortError") return;
      setA({ estado: "", nota: "", erro: agora.current === escolha ? e.message || String(e) : "" });  // o erro é da voz que foi pedida
    }
  };
  return { ...a, ouvir, parar };
}

function Orbe({ cores, tocando }) {
  return (
    <motion.span className="vg-orbe" aria-hidden="true" style={{ "--c1": cores[0], "--c2": cores[1] }}
      animate={tocando ? { scale: [1, 1.14, 1] } : { scale: 1 }} transition={tocando ? { duration: 0.9, repeat: Infinity, ease: "easeInOut" } : { duration: 0.2 }}>
      {tocando && <AudioLines className="ico ico-p" />}
    </motion.span>
  );
}

function Sotaques({ regioes, valor, aoEscolher, ocupado }) {
  const doValor = (regioes.find(r => r.itens.some(s => s.id === valor)) || {}).regiao || "";
  const [aberta, setAberta] = useState(doValor);
  const regiao = regioes.find(r => r.regiao === aberta);
  return (
    <fieldset className="vg-bloco" data-fn="vz_gemini_sotaque" disabled={ocupado}>
      <legend className="vg-nome">Sotaque</legend>
      <div className="vg-chips">
        <button type="button" className={"chip" + (valor ? "" : " ativo")} aria-pressed={!valor} onClick={() => { setAberta(""); aoEscolher(""); }}>Neutro</button>
        {regioes.map(r => (
          <button key={r.regiao} type="button" className={"chip vg-regiao" + (r.regiao === doValor ? " ativo" : r.regiao === aberta ? " aberta" : "")}
            aria-expanded={r.regiao === aberta} onClick={() => setAberta(r.regiao === aberta ? "" : r.regiao)}>{r.regiao}</button>
        ))}
      </div>
      <AnimatePresence initial={false} mode="wait">
        {regiao && (
          <motion.div key={aberta} className="vg-chips vg-sotaques" role="group" aria-label={`Sotaques: ${aberta}`} variants={CASCATA} initial="hidden" animate="show" exit={{ opacity: 0, transition: { duration: 0.12 } }}>
            {regiao.itens.map(s => (
              <motion.button key={s.id} variants={ITEM} type="button" className={"chip" + (s.id === valor ? " ativo" : "")} aria-pressed={s.id === valor}
                onClick={() => aoEscolher(s.id === valor ? "" : s.id)}>{s.nome}</motion.button>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
      <small className="vg-dica">O Gemini tenta imitar o sotaque, e o resultado muda de uma voz para outra: ouça a amostra antes.</small>
    </fieldset>
  );
}

// as 30 vozes do Gemini, o sotaque e o jeito de falar, usado na etapa Voz do projeto e na tela Vozes.
// alvo: { projeto } ou { idioma, texto }, para a amostra sair no idioma da narração. children: o botão de cada tela
export default function PainelGemini({ dados, valor, aoMudar, alvo, portugues, ocupado, children }) {
  const uid = useId();
  const [busca, setBusca] = useState("");
  const [genero, setGenero] = useState("");
  const amostra = useAmostra(JSON.stringify(valor));
  // atualizou e recarregou a página com o PANDORA antigo ainda aberto: ele não manda os sotaques nem as cores
  if (!dados.regioes) return <p className="vg-erro" role="alert">Feche o PANDORA e abra de novo para terminar a atualização.</p>;
  const mudar = campos => aoMudar({ ...valor, ...campos });
  const q = semAcento(busca.trim());
  const vozes = dados.vozes.filter(v => (!genero || v.genero === genero) && (!q || semAcento(`${v.nome} ${v.detalhes}`).includes(q)));
  const escolhida = dados.vozes.find(v => v.id === valor.id);
  const tocando = amostra.estado === "tocando", fazendo = amostra.estado === "fazendo";

  return (
    <div className="vg-painel">
      {dados.sem_chave && (
        <p className="vg-erro" role="alert">{frase(dados.sem_chave)} <a className="link-p" href={hrefDe("/conexoes")}>Abrir Conexões</a></p>
      )}
      <div className="vg-bloco" data-fn="vz_gemini_catalogo">
        <div className="vg-filtros">
          <div className="vg-busca">
            <Search className="ico ico-p" aria-hidden="true" />
            <input className="campo" type="search" value={busca} onChange={e => setBusca(e.target.value)} placeholder="nome ou estilo" aria-label="Procurar voz do Gemini" />
          </div>
          <div className="segmentos vg-generos" role="group" aria-label="Filtrar por gênero">
            {GENEROS.map(([k, n]) => <button key={k} type="button" className={k === genero ? "ativo" : ""} aria-pressed={k === genero} onClick={() => setGenero(k)}>{n}</button>)}
          </div>
        </div>
        <motion.div key={genero} className="vg-vozes" role="radiogroup" aria-label="Vozes do Gemini" layoutScroll variants={CASCATA} initial="hidden" animate="show">
          {GENEROS.slice(1).map(([g, titulo]) => [titulo, vozes.filter(v => v.genero === g)]).filter(([, l]) => l.length).map(([titulo, lista]) => (
            <div key={titulo} className="vg-grupo" role="group" aria-label={titulo}>
              <span className="vg-dica" aria-hidden="true">{titulo}</span>
              {lista.map(v => {
                const on = v.id === valor.id;
                return (
                  <motion.label key={v.id} variants={ITEM} className={"vg-voz" + (on ? " on" : "")}>
                    <input type="radio" className="vg-radio" name={uid + "voz"} value={v.id} checked={on} disabled={ocupado} onChange={() => mudar({ id: v.id })} />
                    {on && <motion.span className="vg-marca" layoutId={uid + "marca"} transition={{ type: "spring", stiffness: 420, damping: 36 }} aria-hidden="true" />}
                    <Orbe cores={v.cores} tocando={on && tocando} />
                    <span className="vg-texto"><b>{v.nome}</b><small>{v.estilo}</small></span>
                  </motion.label>
                );
              })}
            </div>
          ))}
        </motion.div>
        {!vozes.length && <p className="vg-dica" role="status">Nenhuma voz assim. Tente outra palavra.</p>}
      </div>

      {portugues ? <Sotaques regioes={dados.regioes} valor={valor.sotaque} aoEscolher={sotaque => mudar({ sotaque })} ocupado={ocupado} />
        : <p className="vg-dica">A voz fala o idioma do texto. Os sotaques são do português do Brasil e aparecem quando o idioma é Português.</p>}

      <div className="vg-bloco">
        <label className="vg-nome" htmlFor={uid + "jeito"}>Jeito de falar <small>opcional</small></label>
        <input className="campo" id={uid + "jeito"} type="text" value={valor.jeito} maxLength={dados.jeito_max} disabled={ocupado} onChange={e => mudar({ jeito: e.target.value })}
          placeholder="ex.: calmo, como quem conta uma história à noite" />
      </div>

      <div className="vg-pe">
        {escolhida && <Orbe cores={escolhida.cores} tocando={tocando} />}
        <p className="vg-resumo" role="status">
          <b>{escolhida ? nomeGemini(dados, valor, portugues) : "Escolha uma voz"}</b>
          <small className={amostra.erro ? "vg-erro" : ""}>{frase(amostra.erro) || amostra.nota || (fazendo ? "Fazendo a amostra: leva alguns segundos." : "Cada amostra nova usa 1 pedido da cota grátis. Ouvir de novo não gasta.")}</small>
        </p>
        <button type="button" className="bt bt-pequeno" data-fn="vz_gemini_amostra" disabled={!escolhida || fazendo || (ocupado && !tocando)}
          onClick={() => (tocando ? amostra.parar() : amostra.ouvir({ ...alvo, voz: valor }))}>
          {tocando ? <Square className="ico ico-p" /> : <Play className="ico ico-p" />}{fazendo ? "Fazendo…" : tocando ? "Parar" : "Ouvir amostra"}
        </button>
        {children}
      </div>
    </div>
  );
}
