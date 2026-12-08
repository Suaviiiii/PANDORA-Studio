// PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
// SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
import { useState } from "react";
import { ExternalLink } from "lucide-react";
import { abrirVendas } from "../../vendas.js";
import { fmt, nomeIdioma } from "./comum.js";

const PRIMEIRAS = 40;

// Vitrine: só nome e idioma, sem ouvir nem escolher (a amostra de uma voz paga poderia ser copiada na clonagem).
export default function VitrinePro({ vitrine }) {
  const [todas, setTodas] = useState(false);
  const itens = todas ? vitrine.vozes : vitrine.vozes.slice(0, PRIMEIRAS);
  const porIdioma = {};
  itens.forEach(v => { (porIdioma[v.idioma || ""] ||= []).push(v.nome); });
  return (
    <section className="cartao pilha" aria-label="Vozes da versão Pro" data-fn="vz_vitrine_pro">
      <h2 className="titulo-secao">Mais {fmt(vitrine.total)} vozes na versão Pro</h2>
      <p className="texto-p" data-fn="vz_pacote_dez">Estas vozes vêm prontas no PANDORA Pro. <span data-fn="vozes_prontas_instalador">As 10 vozes grátis (5 femininas e 5 masculinas) já entram na biblioteca na instalação; se sumirem, use Importar pacote .zip com o arquivo pacotes\vozes-prontas.zip da pasta do programa.</span> Você também pode clonar a sua voz ou importar um áudio seu.</p>
      {Object.entries(porIdioma).map(([cod, nomes]) => (
        <p key={cod} className="texto-p vb-vitrine-grupo"><strong>{nomeIdioma(cod) || "Outros"}</strong>{nomes.map((n, i) => <span key={i}>{n}</span>)}</p>
      ))}
      <div className="fila">
        {!todas && vitrine.vozes.length > PRIMEIRAS && <button type="button" className="bt" onClick={() => setTodas(true)}>Ver todas</button>}
        <button type="button" className="bt bt-principal" onClick={abrirVendas}><ExternalLink className="ico" aria-hidden="true" />Conhecer o PANDORA Pro</button>
      </div>
    </section>
  );
}
