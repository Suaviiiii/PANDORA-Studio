// GERADO por ferramentas/juntar_telas.py a partir de interface/telas_partes: não edite à mão.
import T0 from "./Conexoes.jsx";
import T1 from "./Estilos.jsx";
import T2 from "./Inicio.jsx";
import T3 from "./Marlene.jsx";
import T4 from "./ajustes/Ajustes.jsx";
import T5 from "./aprendeu/Aprendeu.jsx";
import T6 from "./audio/Audio.jsx";
import T7 from "./bibliotecas/Motores.jsx";
import T8 from "./bibliotecas/Sons.jsx";
import T9 from "./cenas/Cenas.jsx";
import T10 from "./cerebro/Cerebro.jsx";
import T11 from "./cerebro/Configurar.jsx";
import T12 from "./cerebro/Inteligencia.jsx";
import T13 from "./cidade/Cidade.jsx";
import T14 from "./conexoes/Cerebros.jsx";
import T15 from "./conexoes/IaMini.jsx";
import T16 from "./conversa/ConversaProjeto.jsx";
import T17 from "./direcao/Direcao.jsx";
import T18 from "./estilos_extras/Importar.jsx";
import T19 from "./estilos_extras/KitEstilo.jsx";
import T20 from "./fila/Fila.jsx";
import T21 from "./fila/Historico.jsx";
import T22 from "./fila/Navegador.jsx";
import T23 from "./geracao_ia/GeracaoIA.jsx";
import T24 from "./guia/Guia.jsx";
import T25 from "./linha/Linha.jsx";
import T26 from "./mapa/EmBreve.jsx";
import T27 from "./mapa/Paga.jsx";
import T28 from "./mapa/PrimeiraAbertura.jsx";
import T29 from "./mapa/Turbo.jsx";
import T30 from "./mini_painel/MiniPainel.jsx";
import T31 from "./oraculo/Analise.jsx";
import T32 from "./oraculo/Calendario.jsx";
import T33 from "./oraculo/Ficha.jsx";
import T34 from "./oraculo/NotasCofre.jsx";
import T35 from "./oraculo/Producao.jsx";
import T36 from "./oraculo/Rotinas.jsx";
import T37 from "./projeto/Abrir.jsx";
import T38 from "./projeto/Entrega.jsx";
import T39 from "./projeto/Ideia.jsx";
import T40 from "./projeto/Material.jsx";
import T41 from "./projeto/Motion.jsx";
import T42 from "./projeto/NovoAnimado.jsx";
import T43 from "./projeto/NovoLongo.jsx";
import T44 from "./projeto/Previa.jsx";
import T45 from "./projeto/Producao.jsx";
import T46 from "./projeto/Referencia.jsx";
import T47 from "./projeto/Roteiro.jsx";
import T48 from "./projeto/Tamanho.jsx";
import T49 from "./projeto/Voz.jsx";
import T50 from "./projetos/Projetos.jsx";
import T51 from "./vozes/AjustesMotor.jsx";
import T52 from "./vozes/Biblioteca.jsx";
import T53 from "./vozes/Favoritas.jsx";
import T54 from "./vozes/Gerar.jsx";
import T55 from "./vozes/Guia.jsx";
import T56 from "./vozes/Historico.jsx";

// endereço, componente e a cerca do CSS dele (classes e-<arquivo>, postas no <main> pelo App)
export const ROTAS = [
  ["/", T2, ""],
  ["/ajustes", T4, "e-ajustes e-conversa-nova"],
  ["/aprendeu", T5, "e-aprendeu"],
  ["/bibliotecas", T7, "e-bibliotecas"],
  ["/bibliotecas/motion", T1, "e-estilos"],
  ["/bibliotecas/sons", T8, "e-bibliotecas"],
  ["/cerebro", T10, "e-cerebro"],
  ["/cerebro/configurar", T11, "e-cerebro"],
  ["/cidade", T13, "e-cidade"],
  ["/conexoes", T0, "e-conexoes"],
  ["/conexoes/cerebros", T14, "e-conexoes-cerebros"],
  ["/conexoes/shorts", T15, "e-conexoes-cerebros"],
  ["/em-breve", T26, "e-mapa"],
  ["/estilos", T1, "e-estilos"],
  ["/estilos/importar", T18, "e-estilos-extras"],
  ["/estilos/kit", T19, "e-estilos-extras"],
  ["/fila", T20, "e-fila"],
  ["/fila/historico", T21, "e-fila"],
  ["/geracao-ia", T23, "e-fila e-geracao_ia"],
  ["/guia", T24, "e-guia"],
  ["/inteligencia", T12, "e-cerebro"],
  ["/marlene", T3, "e-marlene"],
  ["/mini-painel", T30, "e-fila e-mini_painel"],
  ["/navegador", T22, "e-fila"],
  ["/novo/animado", T42, "e-projeto"],
  ["/novo/longo", T43, "e-projeto"],
  ["/oraculo", T35, "e-oraculo e-oraculo-canais"],
  ["/oraculo/analise", T31, "e-oraculo-b"],
  ["/oraculo/calendario", T32, "e-oraculo e-oraculo-canais"],
  ["/oraculo/ficha", T33, "e-oraculo e-oraculo-canais"],
  ["/oraculo/notas", T34, "e-oraculo e-oraculo-canais e-oraculo-notas"],
  ["/oraculo/rotinas", T36, "e-oraculo-b"],
  ["/p/:id", T37, ""],
  ["/p/:id/audio", T6, "e-audio e-projeto"],
  ["/p/:id/cenas", T9, "e-cenas e-projeto"],
  ["/p/:id/conversa", T16, "e-conversa-nova e-projeto"],
  ["/p/:id/direcao", T17, "e-direcao e-projeto"],
  ["/p/:id/entrega", T38, "e-projeto e-projeto-entrega"],
  ["/p/:id/ideia", T39, "e-projeto"],
  ["/p/:id/linha", T25, "e-conversa-nova e-linha e-projeto"],
  ["/p/:id/material", T40, "e-projeto e-projeto-plano"],
  ["/p/:id/motion", T41, "e-projeto e-projeto-plano"],
  ["/p/:id/previa", T44, "e-linha e-projeto e-projeto-producao"],
  ["/p/:id/producao", T45, "e-linha e-projeto e-projeto-producao"],
  ["/p/:id/referencia", T46, "e-projeto e-projeto-plano"],
  ["/p/:id/roteiro", T47, "e-projeto e-projeto-roteiro"],
  ["/p/:id/tamanho", T48, "e-projeto e-projeto-plano"],
  ["/p/:id/voz", T49, "e-projeto e-projeto-voz e-voz-gemini"],
  ["/paga", T27, "e-mapa e-vitrine"],
  ["/primeira-abertura", T28, "e-mapa"],
  ["/projetos", T50, "e-projetos"],
  ["/turbo", T29, "e-mapa"],
  ["/voz", T54, "e-voz-gemini e-vozes"],
  ["/voz/ajustes", T51, "e-vozes-biblioteca"],
  ["/voz/biblioteca", T52, "e-vozes-biblioteca"],
  ["/voz/favoritas", T53, "e-vozes-biblioteca"],
  ["/voz/guia", T55, "e-vozes"],
  ["/voz/historico", T56, "e-vozes"],
];
