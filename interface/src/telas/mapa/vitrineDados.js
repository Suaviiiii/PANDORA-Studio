// PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
// SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
// Vitrine das funções pagas na versão grátis (tela "/paga"): texto curto + demonstração real de cada função.
// As mídias moram em pandora/web/vitrine e o servidor as entrega em /vitrine/. Sem mídia = "Demonstração em breve" (nunca inventar).
import { PAGOS } from "./dados.js";

const BLOCOS = [
  { src: "/vitrine/blocos-1.jpg", alt: "Cena do Motor de Blocos 3D com bonecos de blocos", legenda: "Motor de Blocos 3D: história contada com bonecos de blocos" },
  { src: "/vitrine/blocos-2.jpg", alt: "Outra cena do Motor de Blocos 3D", legenda: "Motor de Blocos 3D: história contada com bonecos de blocos" },
];
const MASCOTE = { src: "/vitrine/mascote-poses.jpg", alt: "Poses da Pandorinha, a personagem que explica", legenda: "Personagem que explica: poses da Pandorinha" };
const RECONSTRUCAO = { src: "/vitrine/reconstrucao-3d.jpg", alt: "Vídeo inteiro animado em 3D pela reconstrução", legenda: "Reconstrução 3D: o vídeo inteiro animado" };
// um quadro nosso feito em cada motor, com o nome dele carimbado no canto (ferramentas/demos_vitrine.py); só o Blocos já roda na versão Pro.
// jaTem: true = já roda no Pro; texto = onde ele já roda (o História de palito vem na versão grátis, em "Vídeo 100% animado")
const MOTOR = (arquivo, nome, jaTem) => ({ src: `/vitrine/motores/${arquivo}.jpg`, alt: `Quadro feito no motor ${nome}`,
  legenda: `${nome}: quadro feito neste motor${jaTem === true ? "" : jaTem ? " · " + jaTem : " · em breve na versão Pro"}` });
const MOTORES_BLOCOS = [MOTOR("blocos", "Blocos", true), MOTOR("blocos-complexo", "Blocos Complexo")];
const MOTORES = [MOTOR("documentario-3d", "Documentário 3D"), ...MOTORES_BLOCOS, MOTOR("desenho-3d", "Desenho 3D"),
  MOTOR("animacao-3d", "Animação 3D"), MOTOR("toon", "Toon"), MOTOR("reconstrucao-3d", "Reconstrução 3D"),
  MOTOR("pixel", "Pixel art"), MOTOR("flat", "Explicativo flat"), MOTOR("palito", "Boneco palito"),
  MOTOR("palito-historia", "História de palito", "já vem nesta versão, em Vídeo 100% animado"), MOTOR("colagem", "Colagem"), MOTOR("editorial", "Editorial"),
  MOTOR("documentario-tecnico", "Documentário técnico")];

const longa = id => PAGOS.find(p => p.id === id);

export const VITRINE = [
  {
    id: "mimico", titulo: "Mímico", curta: "Copia o estilo de um vídeo.",
    texto: "O Mímico é uma ferramenta da versão Pro do PANDORA. A função dele é conseguir copiar estilo de motion, animação, ritmo de edição (pacing) e estilo de roteiro. Segue abaixo um exemplo de como o Mímico funciona:",
    video: { src: "/vitrine/copia-de-estilo.mp4", rotulo: "Vídeo original, Pandorinha mímica e vídeo feito pelo PANDORA copiando o estilo, lado a lado", legenda: "À esquerda, o vídeo original. No meio, a Pandorinha mímica. À direita, o vídeo que o PANDORA fez copiando o estilo." },
    imagens: [{ src: "/vitrine/copia-de-estilo-cenas.jpg", alt: "As 10 cenas do estilo criado pelo Mímico", legenda: "As 10 cenas do estilo que o Mímico criou." }],
  },
  {
    id: "shorts", titulo: "Estúdio de Shorts", curta: "Vídeos 9:16 feitos do zero.",
    // pedido de 04/12 (noite): a vitrine dos Shorts mostra para que ele serve e os quadros dos motores (vitrine_shorts_motores)
    texto: "O Estúdio de Shorts é uma ferramenta da versão Pro do PANDORA. Ele faz vídeos 9:16 do zero com motores de animação 3D (notícia, curiosidade, personagem que explica e história em blocos 3D), e estilos novos são integrados toda semana. Abaixo, um quadro feito em cada motor:",
    imagens: [...MOTORES, ...BLOCOS, MASCOTE, RECONSTRUCAO],
  },
  {
    id: "biblioteca", titulo: "Biblioteca de Shorts", curta: "Os motores e estilos dos Shorts.",
    texto: "A biblioteca dos Shorts guarda os motores e os estilos que geram os vídeos 9:16. Aqui você vê só as imagens dos motores.",
    imagens: [...MOTORES, ...BLOCOS, MASCOTE, RECONSTRUCAO],
  },
  {
    id: "cortes", titulo: "Cortes", curta: "Um vídeo seu vira vários Shorts.",
    texto: "Transforma um vídeo seu em vários Shorts, sempre com edição por cima: legendas, imagens de contexto e motion. Veja um corte feito no PANDORA:",
    video: { src: "/vitrine/exemplo-corte.mp4", rotulo: "Short de corte feito no PANDORA", legenda: "Corte feito no PANDORA a partir de uma fala do Richard Rasmussen: a pessoa recortada, imagens de contexto e legenda por cima." },
  },
  { id: "personagens", titulo: "Personagens", curta: "Personagem desenhada que explica.", texto: "Uma personagem desenhada explica o assunto olhando para a câmera, com expressão por cena.", imagens: [MASCOTE] },
  { id: "blocos3d", titulo: "Blocos 3D", curta: "História com bonecos de blocos.", texto: "História em 3D com elenco de bonecos de blocos, cenários e câmera viva. Faz o vídeo inteiro.", imagens: [...MOTORES_BLOCOS, ...BLOCOS] },
  { id: "documentario3d", titulo: "Documentário 3D", curta: "Papel rasgado num cenário 3D.", texto: "Motor de vídeo inteiro: fotos e documentos viram papel rasgado num cenário 3D iluminado, com pouca movimentação de câmera. Fica com cara de investigação.", imagens: [MOTOR("documentario-3d", "Documentário 3D")] },
  // os que já existiam (ainda sem demonstração): o texto vem de PAGOS
  { id: "rotinas", titulo: longa("rotinas").titulo, curta: longa("rotinas").curta, texto: longa("rotinas").longa, turbo: true },
  { id: "turbo", titulo: longa("turbo").titulo, curta: longa("turbo").curta, texto: longa("turbo").longa, turbo: true },
  // portas do Turbo que não são a produção (App.jsx): cada uma com o texto dela, não o do Turbo de produção
  { id: "estilo", titulo: "Criar estilo", curta: "Um estilo novo de animação.", texto: "Traz um estilo novo de animação para o PANDORA: você solta a pasta ou o .zip e ele confere se o estilo roda antes de usar.", turbo: true },
  { id: "analise", titulo: "Análise do canal", curta: "Números e ideias do seu canal.", texto: "Números e ideias do seu canal dentro do PANDORA.", turbo: true },
];
