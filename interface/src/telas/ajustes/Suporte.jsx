// PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
// SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
import { LifeBuoy } from "lucide-react";
import { Cab, Entra, Opcao } from "./pecas.jsx";

// espaço reservado: o canal de suporte ainda não existe
export default function Suporte() {
  return (
    <>
      <Cab id="aj-t-suporte" titulo="Suporte" />
      <Entra i={0} className="cartao">
        <Opcao ico={LifeBuoy} titulo="Canal de suporte" breve data-fn="aj_suporte"
          desc="Aqui vai ficar o canal para tirar dúvidas e pedir ajuda com o PANDORA. Ainda não existe: o endereço entra quando o canal for criado.">
          <button type="button" className="bt bt-pequeno" disabled>Pedir ajuda</button>
        </Opcao>
      </Entra>
    </>
  );
}
