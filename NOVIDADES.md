# Novidades do PANDORA Gratuito

O que mudou em cada versão, a mais nova primeiro. O número tem três partes: o último sobe com consertos, o do meio
com funções novas e o primeiro com mudanças grandes. O PANDORA mostra estas notas na janela "O que mudou", que abre
sozinha depois de cada atualização e quando você clica na versão (no rodapé ou em Ajustes › Sobre).

## 1.0.0
- Número de versão: o PANDORA mostra a versão em uso e confere sozinho, ao abrir e de tempos em tempos, se existe uma
  mais nova. A barra da esquerda diz "Atualizado", "Versão nova disponível" ou que não deu para conferir.
- Janela "O que mudou": esta janela, com as notas de cada atualização.
- Botão "Conserte o PANDORA", na barra da esquerda: confere o seu PC (placa, IA de texto, programas, disco, memória e
  versão) sem mudar nada e oferece consertos que só rodam quando você clica em Fazer. O chat de suporte vem junto e
  pode sugerir o conserto certo.
- Relatório do PC no fim da instalação (e do "Reparar a instalação"): mede processador, memória, placa de vídeo, disco
  e Windows, diz se o PC é recomendado, funciona com ressalvas ou não grava vídeo e mostra o passo a passo para
  configurar. Os ajustes que não pedem chave podem ser aplicados ali mesmo. Fica salvo em RELATORIO_DO_PC.txt, na
  pasta do PANDORA.
- O PANDORA reconhece o GPT (Codex) instalado pelo comando da tela Início. Antes, o comando o instalava num lugar onde o
  PANDORA não procurava; quem já tinha rodado o comando antigo também passa a ser reconhecido.
- Quem só tem o app do Claude (o de conversar) vê na tela Início que falta o Claude Code e como instalar.
- Quando a IA para a produção (sem cota, login vencido ou sem resposta), uma janela mostra o que aconteceu e deixa
  escolher outra IA como principal, testando antes.
- Na tela Projetos, o vídeo em produção aparece grande no topo, com o botão Cancelar.
- "Ouvir o link" ficou bem mais rápido, ouve um link por vez e mostra em que passo está.
- "Ouvir o link" usa primeiro a legenda que o vídeo do YouTube já tem, sem a placa de vídeo (funciona até em PC sem placa
  compatível). Sem legenda, a placa ouve como antes. A janela diz de onde veio o texto.
- Antigravity sem cota: o PANDORA percebe, diz quando a cota volta e passa para a IA reserva.
- Com o GPT (Codex), a produção não fica mais parada no começo: sem acesso à internet, a pesquisa segue com aviso.
- Motion: o Claude é a IA recomendada; as outras entram de reserva.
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
