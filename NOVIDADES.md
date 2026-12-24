# Novidades do PANDORA Gratuito

O que mudou em cada versão, a mais nova primeiro. O número tem três partes: o último sobe com consertos, o do meio
com funções novas e o primeiro com mudanças grandes. O PANDORA mostra estas notas na janela "O que mudou", que abre
sozinha depois de cada atualização e quando você clica na versão (no rodapé ou em Ajustes › Sobre).

## 1.6.1
Consertos para quem cria imagens pela extensão do navegador e para quem aprova as cenas uma a uma:
- **Aprovar uma cena não cria a imagem dela de novo:** clicar em "Marcar como aprovada" ou "Marcar a revisar" fazia o
  PANDORA jogar fora a imagem pronta e pedir outra na hora de continuar o vídeo. Agora a imagem fica. Mudou a descrição da
  cena? Aí sim, ele refaz só aquela.
- **Cena que ficou sem imagem por um erro na extensão:** ao continuar o vídeo, ela esperava até 5 minutos por uma imagem
  que ninguém tinha pedido. Agora ela é pedida de novo. A cena que já ganhou outra imagem no lugar continua com ela.
- **Pausar e continuar não gasta a imagem da cena duas vezes:** a que já tinha chegado é aproveitada, e a que a extensão
  estava fazendo na hora da pausa fica guardada por um dia para a mesma cena. Vale para as cenas; a capa ainda não.
- **Imagem que espera um vídeo:** se você ligou os vídeos do Flow, a imagem que está atrás de um vídeo na fila não perde
  mais a vez.
- **Esta janela, "O que mudou":** o título de cada item aparece em negrito, e não mais entre asteriscos.
- **A extensão do navegador não mudou:** não precisa instalar de novo.

## 1.6.0
A receita do vídeo documentário foi acertada, para o vídeo sair bom com o padrão, sem mexer em nada:
- **Ritmo automático pelo público:** o PANDORA lê o público do vídeo e escolhe o tempo das trocas. Público mais velho,
  cenas mais calmas; mais jovem, mais rápidas. A etapa Material mostra o recomendado, e você troca se quiser. Escreva o
  público na etapa Ideia para ele acertar.
- **Animações bem divididas:** cerca de metade aparece por cima da imagem e metade ocupa a tela inteira, espalhadas pelo
  vídeo. Vale para projeto novo de vídeo longo, e os controles continuam seus.
- **O cartão de motion já entra com o dado na tela:** antes a fala dizia "50%" sobre um fundo vazio. E um cartão com o
  texto trocado é sempre gravado de novo.
- **Câmera que varia:** nas fotos ela se aproxima, se afasta, atravessa de lado, sobe, desce e vai ao ponto de interesse,
  em rodízio. Os estilos de motion com movimento próprio e os do Mímico ficam com a câmera deles. Vídeo pronto não muda;
  se você montar de novo um vídeo longo antigo, as cenas podem ser gravadas outra vez, com a câmera nova.
- **Notícia entre dois países:** a fala sobre outro país busca a imagem do assunto de lá, sem ficar presa ao país do vídeo.
- **Foto aprovada só pelo título, não mais:** se nenhuma IA conseguir olhar as imagens, a cena vai para a imagem gerada, e
  a foto do banco fica de reserva para o caso de ela não sair.

A voz grátis do Gemini ficou bem mais fácil de escolher (sugestão de um usuário da comunidade):
- **Sotaque do Brasil:** 22 sotaques, por região, na etapa Voz do projeto e na tela Vozes. O Gemini tenta imitar, e o
  resultado muda de uma voz para outra. Sem escolher nada, a narração sai como sempre saiu.
- **Jeito de falar:** escreva como a voz deve narrar, por exemplo "calmo, como quem conta uma história à noite".
- **Ouvir antes de escolher:** cada voz toca uma amostra curta. A amostra nova usa 1 pedido da cota grátis e fica guardada:
  ouvir de novo não gasta.
- **As 30 vozes com gênero e estilo,** com busca e filtro. Os projetos que você já narrou não mudam.

Consertos:
- **Claude instalado pelo terminal (npm):** o teste de conexão dava certo, mas no vídeo de verdade o pedido chegava cortado
  (o roteiro era escrito sem os fatos da pesquisa) ou nem abria, sem dizer o motivo. Agora o PANDORA fala direto com o
  Claude, e o pedido chega inteiro. Não precisa reinstalar nada.
- **Sem janelas pretas a mais:** quando a voz local, o motor Mundo de blocos ou a sua IA ligavam uma parte do PANDORA, podia
  aparecer uma segunda janela preta do Windows, e fechar essa janela derrubava o que rodava nela. Ela não aparece mais. A
  janela preta com o nome PANDORA, que abre pelo ícone, continua: ela é o próprio programa, e fechar desliga o PANDORA.
- **PANDORA que fechava sozinho ao abrir:** com o PC ocupado, uma consulta ao Windows podia derrubar o programa, sem aviso.
  Essa consulta não é mais feita.
- **Instalação que parava por causa de outro programa:** quem já tinha Python no Windows, com bibliotecas de outros
  programas, podia ver o passo 8 parar com "conflito de versão", pedindo uma peça que nem era do PANDORA. Agora o PANDORA
  ignora o Python de fora, e os seus outros programas continuam intactos. Depois de atualizar, rode o
  `INSTALAR_PANDORA.bat` uma vez: ele só baixa o que faltar.
- **Documentário que saía sem nenhuma foto de verdade:** quando o país do vídeo vinha escrito junto com a época ("Índia
  contemporânea", "Brasil nos dias de hoje"), o PANDORA não o reconhecia e recusava as fotos dos lugares: o vídeo saía só
  com animação e mapa. Agora ele reconhece. No vídeo sobre vários países, cada lugar vale com o país dele. Vale para
  os próximos vídeos: se um seu saiu assim, crie de novo com o mesmo roteiro (refazer só a Mídia aproveita as cenas prontas).
- **Vídeo 100% animado em PC fraco:** ele parava no último passo, com o erro SEM_CODIFICADOR_DA_PLACA, depois de a IA
  escrever todas as cenas. Agora, no modo PC fraco, o processador grava se a placa não conseguir. Demora bem mais: comece
  por um roteiro curto. As cenas já escritas são aproveitadas: é só produzir de novo. O PC precisa de um chip de vídeo, mesmo
  simples, com o driver instalado.
- **Vídeo animado pronto que era recusado no fim:** de vez em quando a placa contava menos quadros do que o vídeo tinha, e o
  PANDORA apagava um vídeo inteiro achando que faltava um pedaço. Agora ele conta de novo e confere no próprio arquivo antes
  de recusar. Se faltar quadro de verdade, continua recusando.
- **Instalação em pasta com acento:** quando era a IA que instalava, numa pasta como "Vídeos do João", o passo 8 parava
  depois de baixar tudo. Não para mais.
- **Internet que cai no meio da instalação:** o instalador tenta de novo e continua de onde parou, em vez de desistir na
  primeira queda. Modelo de IA que veio pela metade não passa mais por pronto, e, se não der, ele diz o motivo e o que fazer.
- **O número da sua versão fica sempre à vista:** embaixo de **Buscar atualização**, na barra da esquerda. Antes o aviso
  dizia só que você estava na versão mais nova, sem dizer qual. Se você atualizou e ainda não fechou o PANDORA, ele avisa.

## 1.5.2
- **Conferir login (ChatGPT e Flow):** se a janela de login do PANDORA continuasse aberta (você fechou só a aba, ficou
  outra janela dela, ou o navegador seguiu rodando escondido depois de fechar), o botão ficava sempre em "Feche a janela
  de login primeiro". Agora o próprio PANDORA fecha essa janela, como se você clicasse no X, e confere o login. O seu
  navegador de sempre não é tocado.
- **Placa AMD com nome de usuário do Windows com acento** (como "João"): o teste da placa e o trabalho na placa caíam em
  "LLVM ERROR: Can't get available size". Agora funcionam. Se a sua instalação parou nesse erro, atualize, rode o
  INSTALAR_PANDORA.bat de novo e reinicie o PC.

## 1.5.1
- **ChatGPT:** o **Conferir login** dizia "sem login" mesmo com a conta entrada, porque o ChatGPT mudou a página e a
  caixa de texto que o PANDORA procurava sumiu. Agora ele confere a sessão do próprio site, e o ChatGPT volta a entrar
  na geração das imagens. A extensão também acha a caixa nova.
- Se a página do ChatGPT ou do Flow mudar de novo e o PANDORA não achar onde gerar, esse gerador fica de lado no resto
  do vídeo, com um aviso, em vez de cada cena esperar um minuto à toa.
- Se o ChatGPT pedir a verificação de robô ("Um momento…"), o aviso diz isso, em vez de mandar você entrar de novo.

## 1.5.0
- Botão **Pegar minha API** em Conexões, em cada serviço que usa chave (Pexels, Pixabay, Unsplash, Europeana,
  Mapillary, Epidemic Sound, Fish Audio, ElevenLabs, Google Text-to-Speech, OpenAI, Gemini, OpenRouter e Groq): abre o
  site oficial onde você entra na sua conta e cria a chave. Depois é só colar em **Colar chave**. Wikimedia, NASA,
  Internet Archive, Pollinations, Edge TTS e YouTube não precisam de chave.
- O link da Europeana foi atualizado: a chave agora sai da sua conta no site da Europeana (menu ao lado do seu nome,
  Manage API key). O do Unsplash abre direto a página dos seus aplicativos, onde sai a Access Key.

## 1.4.0
- Nada mais fica preso ao Claude. O Codex, o Antigravity e o OpenCode agora também gravam os arquivos das cenas do
  Vídeo 100% animado e das cenas novas de motion, e abrem arquivos quando a etapa pede. Se o Claude não estiver no PC
  ou sem login, a etapa vai sozinha para a outra IA que você tem, e a janela "a IA parou" oferece trocar de IA também
  no vídeo animado. A cota é a da sua conta em cada IA. O OpenCode não enxerga imagens: com ele, o vídeo animado sai
  sem a conferência dos quadros pela IA (as cenas são conferidas só pelo código).
- Conserto para placas NVIDIA GTX 16xx (1630, 1650, 1660), MX450/MX550 e Quadro T400 a T2000: nelas a conta em meia
  precisão saía errada. Em Voz › Clonar, o Transcrever escrevia "!!!!!!!!" e a voz clonada ficava parada em 100%. Agora
  o PANDORA reconhece essas placas e faz a conta de outro jeito, ainda na placa de vídeo. As outras placas não mudam.
- A transcrição que não ouviu fala (só pontuação, ou menos de uma letra por segundo de áudio) não é mais aceita nem
  guardada: aparece um aviso para conferir o áudio ou escrever o texto você mesmo. Uma voz que ficou guardada com esse texto vazio é preparada de novo sozinha.
- Áudio de referência com mais de 12 segundos: a cópia curta que vai para o motor de voz agora leva o texto das
  palavras que cabem nela, quando você já usou o Transcrever. Isso evita carregar outro Whisper na placa (pesava em
  placas de 6 GB).
- Quando o programa da placa cai sem dizer nada, o aviso explica: a placa ficou sem memória ou o driver de vídeo caiu,
  e o que fazer.

## 1.3.3
- Conserto: a tela Voz dizia "Mais 627 vozes na versão Pro", mas o Pro traz 422 vozes: as 10 que você já tem e mais
  412, em 10 idiomas. A lista agora mostra só essas 412, e o README diz 422.

## 1.3.2
- Avisos mais claros quando o vídeo para por causa de uma IA. Antes aparecia o erro técnico, às vezes em inglês ("Not
  logged in · Please run /login"). Agora o aviso começa dizendo, em português, qual IA parou, por quê (sem login, a cota
  do plano acabou, não está instalada, demorou demais) e onde resolver no PANDORA, por exemplo "Ajustes › IA de texto ›
  Suas contas". O texto técnico continua na janela ("O que a IA disse") e no Registro, para quem precisar mandar ao
  suporte.
- Conserto: com "A IA conectada escreve" ligado, se a sua IA parasse de pegar as tarefas (a janela dela encerrou a vez),
  o vídeo ficava esperando até 2 horas. Agora, se ninguém pegar a tarefa em 10 minutos, o PANDORA passa a tarefa para
  outra IA do seu PC, quando houver, ou para com um aviso dizendo o que fazer. Se ela já estava calada quando a tarefa
  nasceu e há outra IA pronta na lista, a outra assume na hora.
- Conserto: no vídeo 100% animado, um Claude Code sem login ficava com as cenas, e o vídeo fazia o roteiro e a voz para
  parar só no fim. Agora o PANDORA pula a IA que recusou o login nas últimas 24 horas (a IA ligada pelo plugue assume, se
  estiver ligada) e, se não sobrar quem grave as cenas, avisa já ao criar o projeto, dizendo que é o login e onde entrar
  de novo.

## 1.3.1
- Conserto: em Conexões, o teste da Wikimedia Commons às vezes dava "falhou" com "Wikimedia não respondeu à busca
  (HTTP 200)". Não era defeito do PANDORA nem limite de uso: os servidores da Wikimedia estavam atrasados e ela pedia
  para esperar uns segundos. Agora o PANDORA espera o tempo que ela pede (até 15 segundos) antes de tentar de novo e,
  se ela continuar ocupada, a linha mostra "ocupado agora" em vez de "falhou". Passa sozinho: teste de novo em alguns minutos. Durante
  um vídeo, o aviso também diz que ela está ocupada, e a busca segue nos outros bancos.

## 1.3.0
- O PANDORA procura sozinho as IAs instaladas no seu PC (Claude Code, Codex, Antigravity e OpenCode) e mostra em
  todos os painéis de conexão o que achou. Ele só procura os programas: não abre o seu login e não gasta cota.
- O plano de cada uma aparece junto. O Antigravity e o OpenCode mostram os modelos liberados na sua conta. O Claude
  Code e o Codex não listam os modelos (o PANDORA não abre o seu login): vale o modelo escolhido no PANDORA ou, sem
  escolha, o padrão da sua conta.
- Automático com todas as suas IAs: antes ele usava o Claude e o Codex. Agora todas as IAs achadas no PC entram na fila
  de cada função, e a que já respondeu neste PC vai na frente. Se uma parar (limite do plano, login), a próxima assume.
  A que não faz a etapa passa a vez sozinha: o OpenCode, por exemplo, não olha imagens.
- O OpenCode não fica mais preso ao DeepSeek grátis. Sem escolha, vale o modelo padrão do seu OpenCode. Em Conexões, na
  linha do OpenCode, você escolhe qualquer modelo do seu plano, pago ou grátis. Os grátis, que dão tokens de graça, aparecem com
  a etiqueta (FREE): servem para quem tem o plano grátis do OpenCode e também para quem paga o plano.
- Mini Painel de Shorts: o OpenCode agora pode ser a sua IA dos Shorts. Ele edita os arquivos do motor e roda os
  comandos sozinho, com o seu plano.
- Nas listas de escolha da IA de cada função (Inteligência), o programa que não está no seu PC aparece
  marcado com "não está no PC" e não dá para escolher. Em Conexões › Programas de IA no PC, o Codex ganhou a linha dele.
- Conserto: em Conexões › Quem atende cada área, a opção do Juiz visual dizia "Claude olha as imagens", e quem usa o
  Codex achava que não podia ligar. O juiz sempre usou a IA escolhida em "Avaliar materiais", a linha de cima da mesma
  tabela: o Claude Code, o Codex, o Antigravity ou a IA guia. Agora a opção diz "Ligado: a IA de Avaliar materiais
  olha as imagens". Desligou o juiz por causa disso? Ligue de novo: ele confere se cada imagem combina com a fala.

## 1.2.2
- Ajustes › Configure para mim: um chat com a Pandora que deixa o PANDORA pronto com você. Primeiro ela mostra as IAs
  que achou no seu PC (Claude Code, Codex, Antigravity e OpenCode), cada uma com o Verificar login. Depois pede as
  chaves de API uma por uma: diz para que serve cada uma, manda o site e o link de criar a chave, e você cola a chave
  no chat. Ela guarda, testa e diz se funcionou. Não quer alguma? Clique em "Pular chave API".
- As chaves grátis vêm primeiro (Gemini, Groq, Pixabay, Unsplash, Europeana e Mapillary). As pagas ou por assinatura
  só entram se você quiser, e cada uma cobra na sua conta do próprio site.
- A chave fica só no seu PC, no arquivo de configuração do PANDORA, e só vai para o próprio site dela. No chat ela
  aparece só com os 4 últimos caracteres. Pulou alguma? Volte em Ajustes › Configure para mim quando quiser.
- Conserto: em Conexões e APIs, o teste da chave do OpenRouter dizia que funcionou com qualquer texto colado. Agora ele
  confere a chave de verdade, e quando o site está fora do ar ele pede para tentar de novo em vez de recusar a chave.

## 1.2.1
- Mini Painel de Shorts › Estilos: use a skill que você já tem. Zipe a pasta inteira dela (com o SKILL.md na raiz do
  ZIP ou numa pasta), clique em "Importar estilo" e a sua IA dos Shorts segue o SKILL.md e faz 1 quadro de teste. Com o
  quadro pronto, o estilo aparece com a miniatura e você conversa com ele como com os 3 motores. Se o teste não passar,
  o motivo aparece na tela, com "Testar de novo" e "Tirar o estilo".
- O estilo importado fica só na sua pasta de dados, fora do código: continua no seu PC quando o PANDORA se atualiza, e
  a conferência do repositório segue barrando motor novo. Vale só para o Mini Painel; o vídeo longo não usa.
- A IA segue o que o SKILL.md mandar, inclusive rodar programas no seu PC: importe só skill de quem você confia. O ZIP
  tem até 80 MB e 600 arquivos, e ao abrir o ZIP nenhum arquivo é gravado fora da pasta do estilo.
- Uma IA do Mini Painel por vez: enquanto ela trabalha numa conversa ou no teste de um estilo, o PANDORA não começa
  outra. Espere ela terminar (ou pare ela) e importe, teste ou converse de novo.

## 1.2.0
- Mini Painel de Shorts (na barra lateral e no Início): três motores de vídeo vertical 9:16, Apresentador no mundo
  real, História chibi e Mundo de cubos. Você escolhe o motor, conta a ideia e conversa com a sua IA dos Shorts: ela
  trabalha escondida no seu PC, pergunta o que precisa e o vídeo aparece na conversa, para assistir e baixar.
- IA dos Shorts (Conexões › IA dos Shorts): escolha o Claude Code, o Codex ou o Antigravity instalado no seu PC. Ela
  usa o seu próprio plano (cada vídeo gasta um pedaço da cota). Ela roda comandos sozinha, sem pedir licença a cada
  passo, e o manual do motor manda ela trabalhar só na pasta dele. "Parar a IA" fecha também o que ela deixou aberto.
- A narração dos motores sai com a voz que você escolheu no PANDORA, e a legenda anda junto com cada palavra.
- Mundo de cubos: grava dentro do próprio Minecraft Java. É preciso ter o jogo comprado e instalado; ele abre pelo
  lançador oficial, com a sua conta.
- Os motores nunca gastam créditos de vídeo de nenhum site: as imagens que eles pedem ao Google Flow são só imagens.
- Os motores desta versão são fixos (os três do Mini Painel e o História de palito): a conferência do repositório
  barra motor novo. O resto do código continua livre para adaptar.
- Google Flow na tela nova (dezembro): o "Conferir login" volta a reconhecer a conta entrada, o pedido é enviado pelo
  botão de gerar e o aviso de "verificação de robô" só aparece quando há mesmo um desafio na tela.
- IA guia: o OpenCode não para mais no meio do vídeo esperando você digitar. Se a sua IA parar de pegar as tarefas,
  o registro diz isso e o que escrever para ela voltar, em vez de pedir para "se conectar".
- Banco de vídeos que cai por alguns segundos (por exemplo, o Internet Archive sem responder) não vira mais "1 pendência"
  no Arquivo final, nem pausa a produção antes da montagem: ele fica de fora uns minutos, a busca segue nos outros e o
  aviso diz isso em português, sem o erro técnico.

## 1.1.2
- Produção em blocos: a porcentagem e a etapa andam com os blocos. Antes a lista ficava parada em 10% e a tela em
  "produzindo" durante horas, enquanto cada bloco narrava e fazia as cenas na pasta dele.
- Etapa Voz com a produção rodando: a escolha da voz trava e um aviso diz que não precisa escolher nada. Antes parecia
  que o PANDORA estava esperando uma voz.
- Motor de voz: quando ele não carrega, a narração para na hora com o motivo na tela (antes falhava bloco a bloco), e
  "Carregar agora" e "Liberar a placa" mostram o erro em vez de ficarem calados. Os avisos que mandavam "escolher
  outra voz" sem dizer qual agora apontam a voz do Gemini, que é grátis e fala o idioma do roteiro.

## 1.1.1
- Idioma do vídeo: o campo agora é uma lista de verdade, com 25 opções e "Outro idioma (digitar)". Antes era uma
  caixa de texto que já vinha com "Português (Brasil)" e por isso só mostrava essa sugestão: parecia que o PANDORA só
  fazia vídeo em português. O roteiro, a voz e a legenda saem no idioma escolhido.
- A voz fala o idioma escolhido em toda a lista. Antes, fora de 8 idiomas (português, inglês, espanhol, francês,
  polonês, japonês, chinês e coreano), a voz local, a do Edge TTS e a do Gemini liam o texto como português quando o
  projeto ia direto para a produção, sem passar pela etapa Voz. No Edge TTS a voz escolhida é a do país do idioma
  (alemão da Alemanha, holandês da Holanda), e o norueguês passou a ter voz. A transcrição que marca os tempos da
  legenda também ouve no idioma escolhido.
- Roteiro em outra língua com o projeto em Português (Brasil): o PANDORA para antes de narrar e manda escolher o
  idioma na etapa Ideia. Antes ele narrava o vídeo inteiro lendo como português e só então dizia que 98% das palavras
  do roteiro não foram ouvidas.
- Narração pronta em outra língua: se você envia o seu áudio, o roteiro não está em português e o projeto ficou em
  Português (Brasil), a transcrição descobre o idioma do áudio sozinha e o projeto avisa para escolher o idioma.
- Idioma que o PANDORA não reconhece não é mais aceito calado: em "Outro idioma" vale o código de duas letras (por
  exemplo, "ca" para catalão), e a tela avisa quando o que foi digitado não serve.
- Etapa Voz: as vozes do idioma do projeto voltam a aparecer primeiro na lista, e a lista do Epidemic mostra as vozes
  do idioma escolhido (fora daqueles 8 idiomas, mostrava as de português).
- O que ainda não tem: árabe, hebraico, hindi, persa, tailandês e vietnamita ficaram fora da lista, porque a legenda
  ainda não escreve as letras deles. Os textos fixos da tela (como "Número 7" nas listas) só existem em alguns
  idiomas; nos outros, saem em inglês.

## 1.1.0
- O fechamento em 3 dias voltou, agora explicado na tela (isto desfaz a nota da 1.0.11). Um vídeo pronto há 3 dias sem
  o seu OK fecha sozinho: tudo o que está na pasta do projeto fora da pasta saida é apagado de vez, sem Lixeira (a
  voz, inclusive o áudio que você enviou, a mídia baixada ou trocada por você, os blocos, o render e as versões
  anteriores do vídeo). Fica só a pasta saida (vídeo final, capa, legendas e roteiro). Para quem já tinha vídeos prontos, os 3 dias começam a contar
  na primeira vez que esta versão abrir. Projeto arquivado, projeto sem vídeo pronto e projeto com etapa que falhou
  nunca fecham, e mexer no projeto (trocar uma mídia, editar a linha do tempo, refazer uma etapa) recomeça os 3 dias.
  O aviso aparece na Entrega, em Ajustes › Projetos e pastas e no Guia.
- PC com gráfico integrado ou pouca memória não fica mais parado no meio do vídeo (os dois primeiros itens valem em
  qualquer PC, também com placa de vídeo boa: o processador só entra para repetir o que a placa não conseguiu):
  - se o chip de vídeo falhar ao gravar um trecho, o PANDORA repete esse trecho uma vez no processador, mais devagar,
    e escreve isso no registro da produção (vale para os trechos que o FFmpeg junta; a gravação das cenas continua
    escolhendo o gravador no começo);
  - legenda: se a memória da placa não der para o Whisper, ele usa o modelo pequeno e, se nem esse couber, roda no
    processador. O projeto avisa quando isso acontece;
  - memória RAM: o render espera a memória baixar por no máximo 2 minutos e segue, com o aviso no registro de que
    o PC pode ficar lento. Em PC com 13 GB de RAM ou mais, só para quando sobra menos de 1 GB livre (nos menores
    ele já seguia sempre);
  - modo PC fraco: se a voz escolhida precisa da placa (ou é a do Gemini sem chave), a narração sai no Edge TTS,
    grátis e sem chave, e o projeto avisa. O texto do roteiro vai pela internet para o serviço de voz da Microsoft.
    Você pode escolher outra voz na etapa Voz.
- Modo PC fraco mais rápido: o FFmpeg faz o movimento da câmera, a cor, a vinheta e o grão. As cenas de foto saem
  cerca de duas vezes mais rápido; as de filmagem e de animação, de 3 a 4 vezes (medido com o processador limitado a
  4 threads). Cena com avatar, cartão ou efeito que o FFmpeg não faz segue pelo caminho de antes.
- Modo PC fraco: a narração é acertada (volume, pico e pausas longas) pelo FFmpeg, sem carregar o PyTorch. Numa
  narração de 6 minutos: 1 segundo e 54 MB de memória, contra 26 segundos e 1,1 GB. A pausa longa fica com 0,7 s
  (pelo caminho da placa fica com 0,35 s), então a narração sai um pouco mais comprida.
- Modo PC fraco: o teste que escolhe o gravador do vídeo passou a usar o tamanho do vídeo (1920x1080). Um chip que só
  aceitava quadro pequeno passava no teste e falhava no meio da montagem.
- Conexões: o botão Testar do Edge TTS consulta o serviço de verdade (antes só via se o pacote estava instalado); o
  Openverse pode ser testado sem chave; Unsplash, Europeana e Mapillary também ganharam o teste da chave; a NASA e o Internet Archive (sem chave) ganharam
  o cartão com o botão Testar.
- Voz: quando a rede cai, as vozes por API e a transcrição tentam mais uma vez; o Edge TTS ganhou prazo e, quando
  o projeto está em outro idioma, usa uma voz desse idioma (do mesmo gênero) e avisa qual foi (projeto em português
  fica sempre com a voz que você escolheu); a lista de vozes do Epidemic mostra as do idioma do projeto; no Google, textos em japonês, chinês e coreano não passam mais do limite por
  pedido; os arquivos temporários da voz são apagados no fim; o áudio estéreo é lido certo na legenda.
- Nova opção "Legenda pela internet" (Ajustes › Sistema, desligada por padrão): os tempos da legenda podem vir do
  Gemini ou do Groq, com chave grátis, também em PC com placa pequena. Com ela ligada, todo áudio que o PANDORA
  transforma em texto (a narração, o vídeo de um link que você manda ouvir e o áudio de referência de uma voz) sai
  do PC, por isso só liga quem quiser.
- Mídia: a mesma busca em várias cenas é feita uma vez só em cada banco (poupa a cota grátis) e os pedidos ao Pixabay
  saem espaçados; um banco que bateu no limite fica de fora inteiro (foto e vídeo); NASA e Unsplash voltaram a baixar; quando o
  FFmpeg reclama ao ler um vídeo, sai um aviso no projeto (os outros arquivos ficam no registro) em vez de nada; sem a placa, o juiz visual confere em folhas
  de 4 cenas (menos perguntas à IA) e, com o juiz desligado, o material ganha nota pelo texto.
- Imagens por IA: o pedido não repete mais "vertical 9:16" ou "horizontal 16:9"; a espera do Pollinations não segura
  as outras gerações; o pedido ao navegador não some antes de a imagem atrasada chegar.
- IA de texto por API (com chave): erro passageiro do serviço (5xx) tenta de novo com espera; chave recusada vira
  aviso claro.
- Instalador: o download dos modelos retoma de onde parou; os pacotes da placa têm versão fixa; instalar em pasta de
  rede para no começo com a explicação; se o teste do gravador da placa falhar, o instalador avisa e diz o que fazer
  (atualizar o driver ou mandar o diagnóstico); numa placa NVIDIA cujo gravador não funciona em nenhum ajuste, a
  instalação termina no modo PC fraco em vez de parar, e o estúdio pede para atualizar o driver e instalar de novo;
  com duas placas NVIDIA, o instalador lê as duas (antes, só a primeira); no modo PC fraco, o modelo pequeno da legenda
  (cerca de 1 GB) é baixado na instalação, não mais no primeiro vídeo.
- Atualização sem git (pelo ZIP): o PANDORA baixa e confere tudo antes de trocar; se falhar no meio, desfaz e a pasta
  volta ao que era; a cópia dos arquivos trocados fica em cache\versao_anterior_zip até a próxima atualização; o
  arquivo que saiu da versão nova é retirado (a partir da segunda atualização pelo ZIP); um ZIP mais velho que a versão publicada é recusado; arquivo do programa
  marcado como só leitura não trava mais a troca. Projetos, vozes e configurações nunca são trocados.
- Placa de vídeo: se o FFmpeg falhar com a leitura do vídeo pela placa ligada, ele repete uma vez sem ela, com aviso
  no registro; na voz local, sem memória livre na placa para o revisor da narração, ele fica desligado naquele texto
  (com aviso) em vez de derrubar a voz.
- Porta: o atalho, o plugue do PANDORA e o atualizador acham a porta que o servidor abriu (antes só a 4330); o Codex e
  o Antigravity são achados mesmo quando instalados com o estúdio aberto.

## 1.0.11
- Nada mais é apagado sozinho: a limpeza automática que entrou na 1.0.7 não apagava só o render. Ela fechava todo
  projeto pronto havia mais de 3 dias e apagava de vez a voz, a mídia baixada e os blocos, deixando só a pasta saida
  (vídeo final, capa, legendas e roteiro). A limpeza saiu da versão gratuita: um projeto só é fechado quando você clica
  em "Aprovado e fechar projeto". O que já foi apagado não volta; o vídeo final desses projetos continua na pasta saida.
- Motion dos estilos: o PANDORA volta a gravar no máximo duas cenas ao mesmo tempo, o que o gravador aguenta. Com mais,
  as gravações a mais ficavam paradas esperando a vez e, em vídeos longos, podiam ser derrubadas como travadas.

## 1.0.10
- Atualizador do Git no Windows: corrigido o erro de permissão da pasta quando o PANDORA foi clonado pelo Codex ou por
  outro usuário do Windows, sem precisar mexer na configuração global do Git.
- Dois temas na interface: agora você pode alternar com 1 clique no rodapé da barra lateral entre o Tema Clássico
  (roxo original) e o novo Tema BlackSMK (preto neutro minimalista), mantendo sua escolha salva.
- Epidemic Sound oficial (opcional): quem tem assinatura da Epidemic Sound pode colar a chave oficial da conta em
  Conexões para usar voz, músicas e efeitos sonoros da Epidemic direto nos vídeos. Sem chave, tudo continua como antes.

## 1.0.9
- Etapa Voz e normalização de áudio: a reamostragem e o ajuste de volume em vídeos longos (10+ minutos) agora rodam em
  blocos leves de precisão simples em vez de uma única operação gigante em precisão dupla, eliminando travamentos e
  estouros de memória mesmo usando voz na nuvem (Gemini ou Edge TTS).
- Voz Edge TTS em roteiros longos: agora narra em partes com retomada automática, evitando quedas em textos grandes.
- Juiz de mídia na placa de vídeo: eliminado vazamento de memória ao preparar os rótulos de texto antes da conferência.

## 1.0.8
- Atualização automática para quem baixou por ZIP: o botão Buscar atualização e o arquivo ATUALIZAR_PANDORA.bat agora
  funcionam sozinhos mesmo sem git na pasta, baixando a versão nova do GitHub e preservando projetos, vozes e
  configuração.

## 1.0.7
- Render das cenas: corrigido o erro que interrompia a gravação logo na cena 1 após a atualização 1.0.6.
- Fila e barra de progresso: enquanto o roteiro ou outra etapa está rodando, a barra não fica mais parada em
  0% feito — ela acompanha o andamento e mostra ao lado o que está sendo feito no momento (como escrevendo
  cada parte ou revisando o roteiro).
- Extensão do navegador: corrigido o falso aviso de verificação de robô no Google Flow causado pelo rodapé do
  próprio site, e o aviso agora mostra qual trecho ou desafio disparou a pausa.
- Memória RAM em PCs de 16 GB: o render não fica mais travado esperando memória quando já há cerca de 7 GB
  livres, não aponta mais a memória comprimida do Windows como programa para fechar e informa exatamente quantos
  GB faltam liberar.
- Conferência de mídia: quando a busca nova sofre limite dos bancos de imagem, a cena mantém o material real
  anterior em vez de cair para tela de texto.
- Instalador no Windows: a conferência de arquivos não depende mais do comando externo de hash do PowerShell,
  evitando falhas de instalação em PCs com módulos do PowerShell bloqueados.
- Voz gratuita na nuvem (Edge TTS): agora liberada na versão gratuita, sem precisar de placa de vídeo nem chave
  de API. Aparece em Conexões (para escolher a voz e o padrão) e na tela Voz do projeto. Depois de atualizar,
  rode INSTALAR_PANDORA.bat uma vez para instalar o pacote leve da voz.
- Espaço em disco: projetos prontos há mais de 3 dias passaram a ser fechados sozinhos, ficando só a pasta saida
  (vídeo final, capa, legendas e roteiro); a voz, a mídia e os blocos eram apagados. Retirado na 1.0.11.

## 1.0.6
- Sem depender do Claude: quem usa só o Codex, o Antigravity ou o OpenCode produz no Automático, com a IA que
  tem no PC. O Codex e o Antigravity também conferem os quadros do vídeo e seguem a imagem de referência da
  miniatura.
- Motion e vídeo 100% animado: sem o Claude Code, vão para a sua IA ligada pelo plugue do PANDORA (Conexões ›
  Outras IAs no PANDORA; o Codex também pode ser ligado assim). Sem nenhum dos dois, o vídeo animado avisa logo
  ao criar, antes de gastar roteiro e voz.
- Início: o cartão "Problemas com o PANDORA? Ele se conserta." tem um campo: escreva o bug que está tendo e
  clique em Conserte o PANDORA. Ele confere o seu PC e manda o seu texto para o chat de suporte, que propõe o
  conserto (nada muda sem o seu clique).
- Cenas: o Internet Archive (sem chave) volta a entregar fotos e filmes. Antes a busca achava os arquivos e
  descartava quase todos: só olhava os 3 primeiros e não sabia o tamanho das fotos. O mínimo de qualidade continua.
- Roteiro: dá para mudar um bloco de um vídeo que já foi feito sem refazer tudo. Edite o bloco, salve e clique
  em Salvar e refazer só o que mudou: os blocos iguais guardam a voz, as cenas e a mídia, e só a parte com o
  que mudou é refeita (mais a junção, a montagem e a capa). Com o vídeo produzindo, a tela diz por que o texto
  está travado e pausa dali mesmo.
- Projetos: o menu ⋯ da pasta não fica mais cortado atrás do painel lateral.
- Chat do vídeo: não pede mais fonte para o que você mesmo escreveu no roteiro, e mostra onde trocar um bloco
  (na tela Roteiro, editando o texto e aprovando).
- IA de texto: o OpenCode não abre e fecha mais a janela gráfica por engano no Windows (usa só o comando de texto e
  avisa quando falta escolher um modelo), e o Claude Code instalado pelo npm ou em pasta nova agora é reconhecido
  sem precisar reiniciar o PANDORA.
- Modo PC fraco: agora aproveita os núcleos reais do processador (em vez de ficar preso em 2), evita refazer as
  cenas de motion já prontas quando você cancela e retoma, reduz o peso de cada quadro na CPU e grava imagens de
  diagnóstico quando o modo rápido do Chrome reprova.

## 1.0.5
- IA de texto: o Codex agora pesquisa na internet. A pesquisa e a checagem do roteiro usam a busca ao vivo
  dele, e o aviso "Codex não pesquisa na internet" deixa de aparecer.
- Toda IA recebe a data de hoje no começo do pedido. A revisão do roteiro não trata mais como futuro um fato
  que já aconteceu.

## 1.0.4
- IA de texto: o Codex instalado como aplicativo (pela Loja da Microsoft) agora é achado. O PANDORA usa o Codex
  que vem dentro do aplicativo, com o mesmo login, e você não precisa instalar mais nada.
- Antigravity: com só o aplicativo instalado, a tela da IA de texto avisa que falta o agy, a linha de comando
  dele, que é instalada à parte, e mostra o comando oficial para instalar.

## 1.0.3
- Voz criada por descrição: palavras que o motor de voz não entende na Descrição extra (como epic, solemn ou
  calm) não derrubam mais a geração inteira. Elas ficam de fora e um aviso embaixo do campo mostra quais são; o
  motor só entende as opções dos atributos (gênero, idade, tom, estilo e sotaque). Vale também para a narração
  dos vídeos e para os projetos que já tinham essa descrição guardada.
- Instalação com IA: o diagnóstico da instalação (Passo 5 do INSTALAR-COM-IA.md) não para mais por falta de memória
  no PowerShell que já vem no Windows. Ele grava o relatório e a conferência fecha.

## 1.0.2
- Cancelar a produção também pela barra da esquerda: cada vídeo da lista "Em produção" tem o botão Cancelar (dois
  toques), além do que já existia em Projetos.
- Vídeo 100% animado: um desenho de diagrama escrito com o tamanho errado não some mais da cena (antes virava dois
  pontinhos e a cena saía quase vazia). A IA também é avisada para corrigir.
- O aviso "RAM perto do limite" aparece uma vez quando a memória aperta, e não mais a cada etapa da placa de vídeo.
- Instalação com IA e chat de suporte: os guias que a IA lê dizem o certo sobre o modo PC fraco. Numa placa fora dos
  requisitos, a IA não diz mais que o vídeo não grava: explica o modo PC fraco e deixa o instalador ligá-lo.
- A conferência da placa (gpu verificar) e o relatório da instalação dizem que o modo PC fraco grava sem a placa.

## 1.0.1
- O PANDORA reconhece o GPT (Codex) instalado pelo comando da tela Início. Antes, o comando o instalava num lugar onde o
  PANDORA não procurava; quem já tinha rodado o comando antigo também passa a ser reconhecido.
- Antigravity sem cota: o PANDORA percebe, diz quando a cota volta e passa para a IA reserva.
- Com o GPT (Codex), a produção não fica mais parada no começo: sem acesso à internet, a pesquisa segue com aviso.
- Computador com menos de 13 GB de memória: o vídeo é gravado com um aviso, em vez de parar.
- Figura em foco: a tela mostra só os cartões que esta versão traz (na gratuita, o Cinematográfico).
- Tela IA de texto: as funções principais dizem o que acontece sem o Claude.
- O processador não fica mais preso a poucos núcleos: o PANDORA usa no máximo 80% dele, com prioridade baixa.
- O roteiro segue a IA escolhida na tela IA de texto.
- Etapa Tempos: quando a narração não bate com o roteiro, o aviso diz o que aconteceu (voz muda, transcrição que não
  ouviu nada ou voz falando outra coisa), mostra onde clicar e não sai mais cortado.
- Tela Produção: o rótulo "Capricho" não fica mais grudado no "tempo estimado".
- A produção não fica mais parada em silêncio: se a IA, o FFmpeg ou a voz travarem, o PANDORA percebe em minutos,
  encerra e mostra "sem sinal há N min" no vídeo e no Início.
- A falta de cota da IA é reconhecida certo, mesmo no meio de um erro longo; um roteiro que fala em "cota" não é mais
  confundido com falta de cota.
- Com a memória (RAM) cheia, a gravação espera sem segurar a placa de vídeo, no máximo 45 min, e o aviso diz quantos
  GB faltam liberar.
- O título nunca vai para a pasta, a descrição ou a capa com um marcador vazio como [X]: o PANDORA preenche com o dado
  da pesquisa ou avisa.
- A capa insiste antes de faltar (fotos do próprio vídeo e novas tentativas); a capa que saiu sem conferência fica
  marcada para você conferir, e a capa ajustada depois chega à pasta pronta para postar.
- O lápis do vídeo, com o roteiro pronto, troca só o nome, sem refazer roteiro, voz e gravação.
- Bancos de imagem e YouTube com prazo e nova tentativa na falha passageira; o limite da chave e a verificação de robô
  do YouTube aparecem com o motivo certo, e a foto reserva da cena não se perde quando o download falha.
- Na gravação, uma cena com defeito não derruba as outras: as boas ficam guardadas, Retomar refaz só as que faltaram e
  a mensagem diz qual cena trocar; o espaço em disco é conferido antes.
- Flow: uma falha só não tira o Flow do vídeo, a cena que fica no mapa diz o motivo e a imagem que chega atrasada é
  aproveitada sem gastar outra geração. A extensão vai para a 0.7.4 (recarregue-a): o prompt recusado pelo site não
  faz mais a cena esperar, e ela só para depois de 8 recusas seguidas.
- Gemini e OpenAI tentam de novo quando o serviço está ocupado e têm o gerador grátis de reserva; a OpenAI sem saldo
  avisa isso; o Chrome instalado só para o seu usuário é encontrado; o gerador deixado de lado aparece com o motivo.
- A mistura de material real e motion segue o que você escolher na tela Direção (o padrão continua 40% de material
  real e 20% de motion); a IA só avisa quando o resultado fica longe da sua escolha.
- Modo PC fraco: a transcrição pela internet (Gemini ou Groq) que volta sem nenhuma palavra não conta mais como
  pronta; o PANDORA tenta a próxima e, depois, o Whisper pequeno. O aviso "não reconheceu nenhuma palavra" não diz
  mais que a culpa foi da placa de vídeo nesse modo.
- Modo PC fraco: a janela do "Ouvir o link" não diz mais que ouviu "na placa de vídeo"; diz que ouve sem a placa e
  que leva uns minutos.
- Gemini e Groq: a chave recusada e o projeto sem crédito pré-pago viram um aviso claro, com o que fazer.
- Refazer um vídeo: a conferência do espaço em disco conta as cenas antigas que serão gravadas de novo. Antes podia
  recusar um refazer que cabia no disco.
- Instalador: aberto sem a janela preta (console), não mostra mais "A instalação parou" no fim, com tudo já instalado.
- Por dentro: partes do código foram arrumadas para os próximos consertos saírem mais rápido. Nada muda no uso.

## 1.0.0
- Número de versão: o PANDORA mostra a versão em uso e confere sozinho, ao abrir e de tempos em tempos, se existe uma
  mais nova. A barra da esquerda diz "Atualizado", "Versão nova disponível" ou que não deu para conferir.
- Janela "O que mudou": esta janela, com as notas de cada atualização.
- Cartão "IMPORTANTE: leia as configurações" na tela Início, com atalhos para o passo a passo, Ajustes, IA de texto,
  Vozes e Conexões. Some quando você clica em "Já li".
- Guia renovado: capítulos novos (Antes de começar, Vídeo 100% animado, Cidade Pandora, Geração de IA e Manter o
  PANDORA em dia) e os antigos atualizados com a voz por API, o modo PC fraco e o que fazer quando a produção para.
  O botão "Ver no guia" das telas agora abre o capítulo certo.
- Botão "Conserte o PANDORA", na barra da esquerda: confere o seu PC (placa, IA de texto, programas, disco, memória e
  versão) sem mudar nada e oferece consertos que só rodam quando você clica em Fazer. O chat de suporte vem junto e
  pode sugerir o conserto certo.
- Relatório do PC no fim da instalação (e do "Reparar a instalação"): mede processador, memória, placa de vídeo, disco
  e Windows, diz se o PC é recomendado, funciona com ressalvas ou grava devagar (modo PC fraco) e mostra o passo a passo para
  configurar. Os ajustes que não pedem chave podem ser aplicados ali mesmo. Fica salvo em RELATORIO_DO_PC.txt, na
  pasta do PANDORA.
- Modo PC fraco: o PANDORA grava vídeo em PC sem placa de vídeo compatível. O instalador liga o modo sozinho e avisa.
  O vídeo sai com a mesma qualidade (1080p, 30 quadros por segundo), só que bem mais devagar: a montagem roda no
  processador, sempre preso a 2 núcleos para o PC não travar, e o arquivo é gravado no chip de vídeo do PC (AMD,
  NVIDIA, Intel ou o do Windows) ou, sem nenhum, no processador. A voz grátis do Google (Gemini, chave em
  aistudio.google.com/apikey) narra e marca os tempos da legenda; outra voz por chave ou um áudio seu também servem.
  Sem a chave do Gemini, os tempos saem do Groq (outra chave grátis), do Whisper pequeno no processador ou, por
  último, das pausas da narração (com aviso).
  Ficam de fora no modo, com aviso: a voz local, o juiz que confere as imagens, a sugestão de estilos de motion e o
  mapa da obra de arte.
- Tela Vozes: escolha entre "Voz local" e "Voz por API" (cole o texto do roteiro e ouça a voz por chave).
- Quem só tem o app do Claude (o de conversar) vê na tela Início que falta o Claude Code e como instalar.
- Quando a IA para a produção (sem cota, login vencido ou sem resposta), uma janela mostra o que aconteceu e deixa
  escolher outra IA como principal, testando antes.
- Na tela Projetos, o vídeo em produção aparece grande no topo, com o botão Cancelar.
- Produção em blocos: a tela Produção diz o que está sendo feito agora ("Bloco 1 de 10 · Mídia: 12 de 18 cenas
  prontas"), em vez de ficar em "0 de 10" até o primeiro bloco inteiro terminar.
- "Ouvir o link" ficou bem mais rápido, ouve um link por vez e mostra em que passo está.
- "Ouvir o link" usa primeiro a legenda que o vídeo do YouTube já tem, sem a placa de vídeo (funciona até em PC sem placa
  compatível). Sem legenda, a placa ouve como antes. A janela diz de onde veio o texto.
- Motion: o Claude é a IA recomendada; as outras entram de reserva.
