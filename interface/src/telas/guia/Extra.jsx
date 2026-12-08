// PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
// SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
import { ArrowRight } from "lucide-react";
import { hrefDe } from "../../rota.js";
import { TELA } from "./dados.js";

// funções do catálogo dentro dos capítulos: o Guia só leva até a tela que faz (ponte) ou mostra o que ainda vem (em breve)
function Ir({ para, children }) {
  return <a className="gu-ir" href={hrefDe(para)}>{children}<ArrowRight className="ico ico-p" /></a>;
}

const Breve = () => <span className="selo selo-breve">em breve</span>;
const Fixa = () => <span className="selo selo-ok">regra fixa</span>;

export default function Extra({ qual }) {
  if (qual === "roteiro") return (
    <>
      <div className="gu-funcao" data-fn="ro_configurar_skills">
        <b>Configurar skills</b>
        <small>Planejar a história, Pesquisar fatos e fontes, Conferir nomes, datas e números, Revisar clareza e ritmo. Mostra o texto real enviado à IA, a origem e a versão.</small>
        <Ir para={TELA.inicio}>Abrir um vídeo no Início</Ir>
      </div>
      <div className="gu-funcao" data-fn="ro_instrucoes_roteirista">
        <b>Instruções para o roteirista</b>
        <small>O que incluir, evitar ou enfatizar (até 1.000 caracteres), ou “Adicionar guia .md”.</small>
        <Ir para={TELA.inicio}>Abrir um vídeo no Início</Ir>
      </div>
      <div className="gu-funcao" data-fn="pr_pedido_de_inscricao_do_roteiro">
        <b>Pedido de inscrição do roteiro</b>
        <small>O convite para curtir, se inscrever e comentar que o seu pedido ou o guia do canal trazem não é mais proibido nem apagado nas revisões do vídeo longo. Se o seu pedido manda pedir e o roteiro termina sem o convite, aparece um aviso.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_blocos_cortados_na_ideia">
        <b>Blocos cortados na ideia</b>
        <small>Quando a IA marca onde cada ideia começa, os blocos do vídeo são cortados ali, mesmo se uma revisão reescrever a abertura. Se a IA não marcar as ideias no roteiro que ela escreve, sai um aviso e o corte é por parágrafos.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_memoria_do_canal_sem_blocos">
        <b>Memória do canal sem blocos</b>
        <small>A memória do canal guarda um item por vídeo: os blocos de um vídeo não contam como vídeos na hora de evitar repetição. Em vídeo de lista, os lugares citados em várias cenas também ficam guardados.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_dado_nao_achado_vira_aviso">
        <b>Dado não achado vira aviso</b>
        <small>Quando a pesquisa não acha um dado que o seu pedido exige (um preço com anúncio, uma fonte), o roteiro sai sem inventar e o projeto ganha um aviso dizendo o que faltou. A produção não para por isso.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_lista_do_titulo_pesquisa_de_novo">
        <b>Lista do título: pesquisa de novo o que falta</b>
        <small>Quando o título traz o tamanho de uma lista, a pesquisa já sai sabendo, busca os dados de cada item e diz quantos itens ainda faltam. Enquanto faltar item, o PANDORA pesquisa de novo só o que falta, até 3 rodadas a mais (cada uma leva alguns minutos); para antes se uma rodada não trouxer nenhum fato novo. Se mesmo assim o título promete 12 itens e o plano sai com 5 (logo de início ou depois que o diretor devolve o plano), faz mais uma pesquisa e planeja de novo, uma vez por roteiro. Se ainda faltar, a pendência do roteiro mostra os dois números e o título que o plano sugere. Nenhum item é inventado para completar a lista.</small>
        <Fixa />
      </div>
    </>
  );
  if (qual === "producao") return (
    <>
      <div className="gu-funcao" data-fn="conferencia_antes_produzir">
        <b>Antes de produzir, confira:</b>
        <small>O que vai faltar no vídeo (guias, música, chaves dos bancos, login das imagens), na pergunta de produzir.</small>
        <Ir para={TELA.inicio}>Abrir um vídeo no Início</Ir>
      </div>
      <div className="gu-funcao" data-fn="pr_guias_direcao">
        <b>Configurar guias de direção</b>
        <small>Ou “Usar guia .md” próprio, e remover quando quiser.</small>
        <Ir para={TELA.inicio}>Abrir um vídeo no Início</Ir>
      </div>
      <div className="gu-funcao" data-fn="pr_criterios_cena">
        <b>Critérios de busca</b>
        <small>O que precisa aparecer: objeto, época, lugar e fontes. “Editar instruções”.</small>
        <Ir para={TELA.inicio}>Abrir um vídeo no Início</Ir>
      </div>
      {/* regras que o programa segue sozinho em toda produção (sem botão): ficam no capítulo da etapa a que pertencem */}
      <div className="gu-funcao" data-fn="pr_midia_sem_outro_pais">
        <b>Mídia de outro país não entra</b>
        <small>Em vídeo de lugar, foto ou vídeo que o banco etiqueta como de outro país fica de fora. Vale o que a etiqueta do banco diz: sem país na etiqueta, quem decide é o juiz das imagens.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_quadro_reservado_nao_repete">
        <b>Quadro de vídeo não repete</b>
        <small>O quadro guardado para uma cena não é dado a outra, e um quadro já mostrado não é usado de novo. Quadros parecidos do mesmo vídeo de banco ainda podem aparecer em cenas diferentes.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_imagem_pequena_e_trocada">
        <b>Foto grande vence no empate</b>
        <small>Entre fotos aprovadas e empatadas, perde a pequena (menos de 1600 px no lado maior, quando o banco informa o tamanho); ela só fica, com aviso, quando não há outra igual ou melhor.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_render_pelo_conteudo">
        <b>Render pelo conteúdo</b>
        <small>A gravação de uma cena só é reaproveitada quando o arquivo do material é o mesmo (tamanho e data, não só o nome); material trocado é regravado.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_producao_roda_o_codigo_novo">
        <b>Produção com o programa atual</b>
        <small>Todo vídeo disparado pelo estúdio roda o programa da pasta do programa, nunca uma cópia antiga guardada junto dos projetos.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_placar_do_video">
        <b>Placar do vídeo pronto</b>
        <small>No fim de todo vídeo, os números somados do que a produção gravou: tempo de cada cena, quanto foi foto, filmagem e motion, imagens repetidas e os vereditos do revisor. Fica em conferencia/avaliador.md, na pasta do projeto.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_regua_da_esteira">
        <b>Régua da esteira</b>
        <small>No fim do vídeo longo, o tempo de cada estação (roteiro, voz, blocos, fim) e as voltas do revisor, em conferencia/regua.md. A versão de distribuição ainda não leva essa medição.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_foto_parada_ganha_deriva">
        <b>Foto nunca fica parada</b>
        <small>Foto com o movimento “parado” leva uma aproximação bem calma, para não parecer imagem congelada. Filmagem e movimento desligado continuam quietos.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_revisor_cena_marcada_refaz">
        <b>Cena recusada pelo revisor não volta igual</b>
        <small>Cena que o revisor visual mandou refazer sempre busca outra mídia: a recusada não volta, mesmo quando mais da metade do bloco foi marcada.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_midia_marcada_como_ia_nao_entra">
        <b>Mídia de banco marcada como IA não entra</b>
        <small>Foto ou vídeo que o banco etiqueta como gerado por IA não entra como material real. Em canal de tema, a cena sem lugar próprio também recusa a etiqueta que diz Europa, Ásia ou África, quando o vídeo é de um país das Américas.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_mistura_diz_a_meta_que_valeu">
        <b>Mistura: a meta que valeu</b>
        <small>Em vídeo que imita um canal, vale a proporção de material real e gerado do canal imitado. A meta e o aviso mostram essa proporção e dizem o que o painel pedia.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_bloco_falhou_aparece_e_tenta_de_novo">
        <b>Bloco com erro: aparece e tenta de novo</b>
        <small>Quando um bloco falha, o vídeo mostra “falhou” com o motivo e o número do bloco. No 100% automático, o bloco ganha uma nova tentativa sozinho, uma vez.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_registro_diz_o_processador">
        <b>Registro diz o limite do processador</b>
        <small>O registro de cada produção (execucao.log, na pasta do projeto) diz com quantos processadores lógicos ela rodou.</small>
        <Fixa />
      </div>
      <div className="gu-funcao em-breve" data-fn="prod_conferencia_automatica" aria-disabled="true">
        <b>Conferência da produção</b>
        <small>O programa confere sozinho a imagem do lugar e do assunto certos, o ritmo com a narração, a continuidade e os tempos.</small>
        <Breve />
      </div>
      <div className="gu-funcao em-breve" data-fn="auto_licoes_da_producao" aria-disabled="true">
        <b>Lições deste vídeo</b>
        <small>No fim de cada vídeo, o que foi trocado ou refeito vira proposta de regra nova (Aprendi e já vale / Desfazer).</small>
        <Breve />
      </div>
      <div className="gu-funcao em-breve" data-fn="auto_importar_ensinado" aria-disabled="true">
        <b>Regras do produto</b>
        <small>As regras já ensinadas viram guias das etapas e conferências do programa.</small>
        <Breve />
      </div>
    </>
  );
  if (qual === "entrega") return (
    <>
      <div className="gu-funcao" data-fn="pr_link_de_anuncio_nao_cai">
        <b>Link de anúncio não cai à toa</b>
        <small>Link da descrição só sai quando a página comprovadamente não existe; sem prova, fica com aviso para você conferir.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_capa_sem_espera_repetida">
        <b>Capa sem espera repetida</b>
        <small>Se o gerador de imagens do navegador lê o pedido e não entrega, só a primeira imagem espera; as seguintes seguem para o ChatGPT e, depois, para o Pollinations. Uma entrega, ou 30 minutos, desfazem isso. O pedido da imagem da capa é curto e descreve só o que aparece.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_capa_que_falha_nao_segura_a_entrega">
        <b>Capa que falha não segura a entrega</b>
        <small>Se a capa não sair, o vídeo vai para a pasta do canal assim mesmo, com o arquivo “FALTA A CAPA.txt” dentro e a pendência na tela. Quando a capa sair (Tentar de novo, ou pela tela Miniatura), ela entra na mesma pasta e o aviso some.</small>
        <Fixa />
      </div>
      <div className="gu-funcao em-breve" data-fn="en_guia_de_miniatura" aria-disabled="true">
        <b>Guia de miniatura</b>
        <small>Imagem de base, texto, composição e lista de conferência.</small>
        <Breve />
      </div>
    </>
  );
  if (qual === "estilos") return (
    <div className="gu-funcao" data-fn="es_guia">
      <b>Ler o guia</b>
      <small>Cada estilo pode trazer um guia escrito: como usar e para que serve.</small>
      <Ir para={TELA.estilos}>Abrir Estilos</Ir>
    </div>
  );
  if (qual === "vozes") return (
    <div className="gu-funcao" data-fn="vz_guia">
      <b>Guia das vozes</b>
      <small>Cartões que explicam cada ajuste. Ex.: Passos (mais = mais limpo e mais lento).</small>
      <Ir para={TELA.vozes}>Abrir Vozes</Ir>
    </div>
  );
  if (qual === "cerebro") return (
    <div className="gu-funcao em-breve" data-fn="ce_cerebro_de_quem_pediu" aria-disabled="true">
      <b>IA guia escreve</b>
      <small>Produção pedida por outra IA usa a cota dela.</small>
      <Breve />
    </div>
  );
  if (qual === "ajustes") return (
    <div className="gu-funcao" data-fn="aj_instrucoes">
      <b>Instruções salvas</b>
      <small>“Salvar a instrução” e usar de novo, ou remover.</small>
      <Ir para={TELA.ajustes}>Abrir Ajustes</Ir>
    </div>
  );
  return null;
}
