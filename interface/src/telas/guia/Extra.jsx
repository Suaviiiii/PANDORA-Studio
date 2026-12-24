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
      <div className="gu-funcao" data-fn="pr_titulo_sem_marcador">
        <b>Título sem marcador vazio</b>
        <small>Título com marcador sem preencher, como [X], não vai para a pasta, a descrição nem a capa: a IA preenche com o dado da pesquisa ou o vídeo avisa. Renomear pelo lápis depois do roteiro troca só o nome.</small>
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
      <div className="gu-funcao" data-fn="mo_rodizio_camera">
        <b>Câmera que varia nas fotos</b>
        <small>No vídeo longo, a câmera se aproxima ou se afasta, atravessa de lado, vai ao ponto de interesse e sobe ou desce, em rodízio, trocando o sentido a cada volta. Estilo de motion com movimento próprio e estilo do Mímico ficam com a câmera deles.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="mo_cartao_ja_pousado">
        <b>Cartão de motion entra com o dado na tela</b>
        <small>O cartão de tela cheia do vídeo longo começa meio segundo adiante: a fala diz o número e ele já está lá. Se o texto do cartão mudou, ele é gravado de novo.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="md_video_de_varios_paises">
        <b>Notícia entre dois países</b>
        <small>Quando várias cenas falam de outro país, elas buscam a imagem do assunto de lá. As outras continuam presas ao país do vídeo.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="md_titulo_nao_aprova">
        <b>Título não aprova foto sozinho</b>
        <small>Sem nenhuma IA para olhar as imagens, a foto que só o título confirma espera na reserva: a cena usa a imagem gerada, com o aviso para conferir.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="mi_nota_por_texto">
        <b>Mídia escolhida pelo título e pela descrição</b>
        <small>Com o juiz de imagens desligado, a cena fica com a foto ou o vídeo cujo título e descrição na fonte batem com o que ela pede. Quando a IA não responde ou não enxerga imagens (e a placa de vídeo não confere), a foto escolhida pela aderência do título/descrição fica de reserva: ela só entra se a imagem gerada não sair, e o projeto avisa para conferir a cena.</small>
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
      <div className="gu-funcao" data-fn="pr_vigia_de_silencio">
        <b>Produção sem sinal aparece</b>
        <small>O topo do vídeo, a Produção e o Início mostram há quanto tempo a produção não dá sinal. A IA de linha de comando que fica muda por mais de 10 minutos é encerrada, e a próxima IA da lista assume.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_voz_e_placa_com_prazo">
        <b>Voz, FFmpeg e placa com prazo</b>
        <small>Pedido de voz pendurado, revisor da voz que não responde e FFmpeg que não anda são encerrados em vez de segurar o vídeo. O registro diz quem segura a placa de vídeo a cada 5 minutos.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="ce_cota_no_comeco_e_no_fim">
        <b>Falta de cota reconhecida</b>
        <small>A falta de cota da IA é lida no erro inteiro, nunca no texto da resposta: a próxima IA da lista assume em vez de repetir o pedido. A IA que não está no PC avisa uma vez por vídeo.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_ram_antes_da_trava">
        <b>Memória cheia não segura a placa</b>
        <small>Com a memória (RAM) cheia, a gravação solta a placa de vídeo e espera, no máximo 2 minutos, e então segue com ressalva no registro; só para, pedindo para fechar programas, se sobrar menos de 1 GB livre. Em PC com menos de 13 GB, também espera uns 2 minutos e grava com ressalva. O aviso aparece antes de produzir.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_gravacao_cai_no_processador">
        <b>Chip de vídeo falhou: grava no processador</b>
        <small>Se o codificador do chip de vídeo falhar (driver, limite de gravações ao mesmo tempo), o PANDORA repete esse trecho uma vez no processador, mais devagar, em vez de perder o vídeo. O registro da produção diz que isso aconteceu.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="tempos_whisper_sem_memoria">
        <b>Legenda sem memória na placa</b>
        <small>Se a memória da placa de vídeo não couber o modelo grande do Whisper, os tempos da legenda usam o modelo pequeno e, se nem esse couber, rodam no processador. O projeto avisa quando foi no processador.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="voz_edge_no_pc_fraco">
        <b>Modo PC fraco narra no Edge TTS</b>
        <small>No modo PC fraco, se você não escolheu uma voz que funcione sem a placa (ou escolheu a do Gemini sem chave), a narração sai no Edge TTS, grátis e sem chave, e o projeto avisa. O texto do roteiro vai pela internet para o serviço de voz da Microsoft. Você pode escolher outra voz na etapa Voz.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="modo_pc_fraco_audio_ffmpeg">
        <b>Modo PC fraco: narração normalizada pelo FFmpeg</b>
        <small>No modo PC fraco, o volume, o pico e as pausas longas da narração são acertados pelo FFmpeg, sem carregar o PyTorch, o que poupa memória e tempo. A pausa longa fica com 0,7 s (pelo caminho da placa fica com 0,35 s), então a narração sai um pouco mais comprida. Se o FFmpeg falhar, o registro avisa e a narração segue pelo caminho de sempre.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="voz_edge_pelo_idioma">
        <b>Edge TTS na voz do idioma do projeto</b>
        <small>Se o projeto está em outro idioma que não o da voz do Edge TTS escolhida, o PANDORA usa uma voz do idioma do projeto, do mesmo gênero, e avisa no projeto qual voz usou. A voz que você escolheu fica quando já é do idioma do projeto, quando é uma voz multilíngue e em todo projeto em português.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="revisor_da_voz_sem_memoria">
        <b>Revisor da voz sem memória na placa</b>
        <small>Na voz local, se a placa de vídeo não tem memória livre para o revisor da narração, ele fica desligado naquele texto e a narração sai sem a revisão, com aviso no registro.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="leitura_de_video_sem_a_placa">
        <b>Leitura de vídeo sem a placa</b>
        <small>Se o FFmpeg falhar ao ler um vídeo pela placa, o PANDORA tenta de novo uma vez lendo no processador e avisa no registro.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_busca_repetida_uma_vez">
        <b>Busca repetida feita uma vez só</b>
        <small>Durante a busca de mídia, a mesma busca em várias cenas é feita uma vez só em cada banco, o que poupa a cota grátis. Os pedidos ao Pixabay saem espaçados para não estourar o limite por minuto.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="atualizacao_zip_segura">
        <b>Atualização que desfaz se falhar</b>
        <small>Na atualização sem git (pelo ZIP), o PANDORA baixa e confere tudo antes de trocar. Se falhar no meio, desfaz e a pasta volta ao que era. A cópia dos arquivos trocados fica em cache\versao_anterior_zip até a próxima atualização. Seus projetos, vozes e configurações nunca são trocados.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="instalador_gravador_falho_pc_fraco">
        <b>Gravador da placa NVIDIA falhou: modo PC fraco</b>
        <small>Se o gravador de vídeo da placa NVIDIA não funcionar em nenhum ajuste, o instalador termina no modo PC fraco (grava sem a placa, mais devagar) e pede para atualizar o driver e rodar o instalador de novo.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="instalador_leve_baixa_legenda">
        <b>Modelo da legenda baixado na instalação</b>
        <small>No modo PC fraco, o instalador já baixa o modelo pequeno da legenda (cerca de 1 GB), usado quando não há chave do Gemini nem do Groq. Ele não é mais baixado no primeiro vídeo.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="instalador_aguenta_queda_de_internet">
        <b>Instalação que aguenta a queda da internet</b>
        <small>Se a internet cair no meio, o instalador tenta de novo e continua de onde parou. Ele confere cada arquivo dos modelos de IA, e, se não der, diz o motivo e o que fazer. Rodar o INSTALAR_PANDORA.bat de novo baixa só o que falta.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="instalador_python_de_fora">
        <b>Instalação separada dos seus outros programas</b>
        <small>Se você já tem Python ou outros programas de IA no Windows, o PANDORA ignora as peças deles ao instalar e ao abrir. Antes, uma peça de outro programa podia parar a instalação com um erro de conflito de versão.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="claude_do_terminal">
        <b>Claude instalado pelo terminal</b>
        <small>Se você instalou o Claude pelo terminal (npm), o PANDORA chama o programa direto, sem passar pelo atalho. Antes, o atalho cortava o pedido na primeira quebra de linha, e a IA respondia sem ler as regras.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="abre_sem_janela_preta">
        <b>Sem janelas pretas a mais</b>
        <small>A voz local, o motor Mundo de blocos e a sua IA, quando ela liga o PANDORA, não abrem mais uma segunda janela preta. A janela preta com o nome PANDORA, que abre pelo ícone, é o próprio programa: deixe aberta, porque fechar desliga o PANDORA.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="instalador_pasta_com_acento">
        <b>Instala em pasta com acento</b>
        <small>A pasta do PANDORA pode ter acento no nome (como “Vídeos do João”), também quando é a sua IA que instala. Antes a instalação baixava tudo e parava no passo 8.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="animado_conta_de_novo">
        <b>Vídeo animado conferido de novo antes de recusar</b>
        <small>No fim do vídeo 100% animado, se a placa contar menos quadros do que o vídeo deveria ter, o PANDORA conta de novo e confere no próprio arquivo. Antes, uma conta errada da placa podia recusar um vídeo inteiro.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="aprovar_nao_refaz_imagem">
        <b>Aprovar uma cena guarda a imagem dela</b>
        <small>“Marcar como aprovada” e “Marcar a revisar” não criam a imagem de novo. Se você mudar a descrição da cena, o PANDORA refaz só aquela.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="navegador_sem_pagar_duas_vezes">
        <b>Pausar e continuar sem gastar a imagem duas vezes</b>
        <small>A imagem que já chegou é aproveitada, e a que a extensão fazia na hora da pausa fica guardada por um dia para a mesma cena. A cena que ficou sem imagem por um erro na extensão é pedida de novo quando você continua o vídeo.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="abre_sem_fechar_sozinho">
        <b>Abre sem fechar sozinho</b>
        <small>Com o PC ocupado, uma consulta do Python ao Windows podia derrubar o PANDORA logo na abertura. Essa consulta foi desligada.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="mp_voz_para_motor">
        <b>Voz do PANDORA nos motores do Mini Painel</b>
        <small>A IA dos Shorts narra o roteiro com a voz que você escolheu no PANDORA (o comando mini-voz), a mesma dos vídeos longos.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="mp_tempo_das_palavras">
        <b>Tempo de cada palavra para a legenda</b>
        <small>A IA dos Shorts pede ao PANDORA o tempo de cada palavra da narração (o comando mini-palavras) para a legenda andar junto com a voz.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="mp_motores_fixos">
        <b>Só os 3 motores do Mini Painel</b>
        <small>Esta versão do PANDORA tem exatamente 3 motores de Shorts e o motor História de palito. A conferência do repositório e a montagem barram qualquer motor novo; o resto do código continua livre para adaptar.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="material_pais_reconhecido">
        <b>Fotos do país certo, escrito de qualquer jeito</b>
        <small>O PANDORA reconhece o país do vídeo em textos como “Índia contemporânea” ou “Brasil nos dias de hoje”. No vídeo sobre vários países, cada lugar vale com o país dele. Antes, as fotos desses lugares eram recusadas e o vídeo saía só com animação e mapa.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_bancos_com_prazo">
        <b>Bancos e YouTube com prazo</b>
        <small>Download de banco de imagens, trecho do YouTube e busca de endereço têm prazo: o que passa dele sai sem segurar a cena, e a busca segue nos outros bancos.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_bancos_tentam_de_novo">
        <b>Bancos tentam de novo</b>
        <small>Na falha passageira (rede, servidor fora do ar), o download tenta mais 2 vezes. O limite da chave tira o banco por 1 hora, com aviso; a verificação de robô do YouTube é dita como tal.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_render_cena_ruim_nao_derruba">
        <b>Cena com defeito não derruba a gravação</b>
        <small>As cenas boas ficam guardadas e Retomar refaz só as que faltaram; o aviso diz qual cena trocar quando ela falha de novo. O espaço em disco é conferido antes de gravar.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_flow_nao_some_por_uma_falha">
        <b>Flow não sai por uma falha só</b>
        <small>Nas cenas de lugar, uma falha do Flow não o tira do bloco, e prompt recusado pelo site não conta. A imagem que chega atrasada fica guardada e entra no próximo pedido igual, sem gastar outra geração.</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_geradores_tentam_de_novo">
        <b>Geradores de imagem tentam de novo</b>
        <small>Gemini e OpenAI tentam de novo quando o serviço está ocupado e têm o gerador grátis de reserva. O gerador deixado de lado aparece com o motivo.</small>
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
      <div className="gu-funcao" data-fn="pr_capa_insiste">
        <b>Capa insiste antes de faltar</b>
        <small>Até 4 fotos do próprio vídeo passam pela ficha da capa, e a capa tenta de novo 3 vezes depois da entrega (para na verificação de robô).</small>
        <Fixa />
      </div>
      <div className="gu-funcao" data-fn="pr_capa_conferida_na_entrega">
        <b>Capa sem conferência fica marcada</b>
        <small>A capa que saiu sem a conferência da ficha fica pendente na tela e com o arquivo CONFERIR A CAPA.txt na pasta. A capa ajustada depois da entrega chega à pasta.</small>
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
