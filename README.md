<div align="center">

<img src="pandora/web/icone.png" alt="PANDORA" width="96">

# PANDORA Gratuito

**Você não precisa mais pagar R$ 500+/mês por um estúdio travado em 1 ou 2 vídeos por dia.**<br>
Agora você produz quantos vídeos quiser direto no seu PC — limitado apenas pela potência do seu computador e pela sua conta de IA.

<a href="#o-que-o-computador-precisa"><img src="https://img.shields.io/badge/Windows-10%20e%2011-0078D4?style=for-the-badge" alt="Windows 10 e 11"></a>
<a href="#privacidade"><img src="https://img.shields.io/badge/100%25-Local-7C3AED?style=for-the-badge" alt="100% local"></a>
<a href="#licença"><img src="https://img.shields.io/badge/Open%20Source-uso%20gratuito-16A34A?style=for-the-badge" alt="Open source, uso gratuito"></a>
<br>
<a href="https://discord.gg/uMwFFYG9u"><img src="https://img.shields.io/badge/Entrar%20na%20Comunidade%20PANDORA-5865F2?style=for-the-badge&logo=discord&logoColor=white" alt="Entrar na Comunidade PANDORA no Discord"></a>

<img src="docs/readme/hero-estudio.png" alt="A tela inicial do PANDORA: você descreve o vídeo e ele pesquisa, escreve, narra e monta" width="100%">

</div>

Estúdio local que transforma uma ideia em vídeo longo (16:9) pronto: pesquisa, roteiro, narração, direção, motion e montagem. O programa roda no seu computador; o texto (roteiro e direção) é escrito pela IA da sua conta.

Criado por **Suavi** ([github.com/Suaviiiii](https://github.com/Suaviiiii)). Versão: PANDORA Gratuito 2026-12-08. Repositório: [github.com/Suaviiiii/PANDORA-Studio](https://github.com/Suaviiiii/PANDORA-Studio).

## Estúdio fechado ou PANDORA Gratuito

| | Estúdios fechados tradicionais | PANDORA Gratuito |
|---|---|---|
| Preço | R$ 300 a R$ 1.000 por mês | **R$ 0** |
| Quantos vídeos | trava de 1 a 2 vídeos por dia | **sem trava artificial**, no seu PC: o limite é o seu computador e a sua conta de IA |
| Código | fechado, com as APIs escondidas | **aberto**: você lê, estuda e modifica |
| Geração de imagens | erros constantes no Flow | pela sua própria conta; o código da extensão vem no repositório, para você ver e ajustar |

## Por que este projeto existe

A ideia é tornar acessível o estúdio de vídeo local e parar com preços altos demais. O PANDORA Gratuito é a porta de entrada para criadores de conteúdo dark no YouTube (canais sem rosto): o vídeo é feito no seu computador, sem precisar pagar mensalidade cara.

## O que vem na versão gratuita

As fotos abaixo são do programa rodando, com canais e vídeos inventados só para a demonstração.

### Vídeo longo 16:9, da ideia ao arquivo final

Você descreve o vídeo do seu jeito. O PANDORA pesquisa, escreve o roteiro, narra, escolhe as imagens e as filmagens, põe motion, legenda e trilha e entrega o arquivo pronto. Vai direto (100% automático) ou para em cada etapa para você conferir (passo a passo).

### 18 estilos de motion

<img src="docs/readme/estilos-motion.png" alt="A biblioteca de motion (18 estilos gratuitos), aqui na família Editorial e textura" width="100%">

18 estilos prontos, em três famílias (documentário e investigação, dados e explicação, editorial e textura). Cada um mantém o crédito e a licença do autor original. A lista completa está mais abaixo, em [Estilos de motion](#estilos-de-motion).

### 10 vozes prontas e o OmniVoice

<img src="docs/readme/vozes.png" alt="A biblioteca de vozes, com as 10 vozes prontas" width="100%">

10 vozes em português já vêm na biblioteca. O motor de voz (OmniVoice) roda dentro do PANDORA, na sua placa de vídeo: narra, clona uma voz a partir de uma amostra e aceita áudio importado.

### Oráculo: os seus canais, no seu computador

<img src="docs/readme/oraculo.png" alt="O Oráculo, com a carteira de canais, os próximos conteúdos e as notas" width="100%">

Canais, conteúdos, agenda, notas e logins, guardados só no seu computador.

### Cidade Pandora

<img src="docs/readme/cidade-pandora.webp" alt="A Cidade Pandora: cada canal é uma rua e cada etapa do vídeo é uma casa" width="100%">

Cada canal vira uma rua e cada etapa do vídeo uma casa, com o estado real da produção. Clicar numa casa abre o vídeo na etapa daquela casa (botão Cidade no menu).

### Instalação e ajuste guiados pela sua própria IA

O repositório traz o [`INSTALAR-COM-IA.md`](INSTALAR-COM-IA.md): você abre o seu assistente de IA (Claude Code, Codex ou outro que trabalhe numa pasta) na pasta do PANDORA e cola o pedido pronto. A IA mede o computador, avisa se ele não dá conta, instala, ajusta os números do programa para ele e confere o resultado.

<div align="center">

<a href="https://discord.gg/uMwFFYG9u"><img src="https://img.shields.io/badge/Entrar%20na%20Comunidade%20PANDORA-5865F2?style=for-the-badge&logo=discord&logoColor=white" alt="Entrar na Comunidade PANDORA no Discord"></a>

</div>

O código gratuito fica aberto aqui no GitHub, como está. **Suporte, dúvidas de instalação e de ajuste no seu PC, modificações, atualizações da comunidade e novidades da versão Pro acontecem exclusivamente na Comunidade PANDORA, no Discord.**

## Sem caixa-preta: o pipeline inteiro, aberto

> Você não precisa fazer engenharia reversa no PANDORA para estudar como ele funciona ou desenvolver o seu próprio estúdio: aqui está o pipeline completo da versão gratuita, aberto e documentado.

<img src="docs/readme/pipeline-geral.png" alt="O pipeline do vídeo longo: preparar, cada bloco e fechar e entregar" width="100%">

Clique na imagem para ver em tamanho cheio. **Versão interativa:** baixe o repositório e abra [`docs/pipeline-geral.html`](docs/pipeline-geral.html) no navegador. Clicar numa caixa mostra a explicação daquela etapa; dá para procurar, traçar o caminho entre duas etapas e exportar o desenho. O desenho mostra o código como ele é, inclusive as etapas que existem e não agem neste caminho.

O mesmo caminho, resumido:

```mermaid
flowchart TD
  A["Você descreve o vídeo"] --> B["Roteiro: pesquisa, plano e escrita"]
  B --> C{"Aprovar o roteiro<br/>(só no passo a passo)"}
  C --> D["Dividir em blocos"]
  subgraph BLOCO ["Cada bloco (repete)"]
    E["Voz do bloco · OmniVoice, na placa"] --> F["Tempos da fala · Whisper, na placa"]
    F --> G["Direção das cenas · IA"]
    G --> H["Mídia: buscar, julgar, escolher"]
    H --> I["Legenda"]
    I --> J["Render das cenas · placa"]
    J --> K["Montagem do bloco"]
    K --> L["Revisor visual · IA"]
  end
  D --> E
  L --> M["Juntar os blocos"]
  M --> N["Montagem final: trilha, efeitos, créditos"]
  N --> O["Miniatura (capa)"]
  O -->|"vídeo de canal"| P["Entrega do canal:<br/>descrição, links, pasta"]
  P --> Q["Conferência do fim: medidas, sem IA"]
  O -->|"sem canal"| Q
```

O mapa dos módulos (e a fronteira com a versão Pro) está em [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md). Com o programa aberto, a versão animada fica em http://127.0.0.1:4330/arquitetura (também em Ajustes > Sobre).

## Você não precisa mais pagar por um estúdio local

<div align="center">

### Tudo o que um estúdio pago caro entrega, de graça, entregue para você.

</div>

O estúdio local de vídeo virou gratuito. O que você pagava todo mês para ter, agora você baixa, instala e usa. E não é uma versão capada: o que vem aqui de graça já é maior do que o que se vende por aí.

**O que o PANDORA Gratuito já entrega:**

1. **Vídeo longo completo, da ideia ao arquivo final:** pesquisa, roteiro, narração, direção, motion, legenda, trilha e miniatura.
2. **Nenhuma trava artificial de vídeos por dia.** O limite é o seu computador e a sua conta de IA.
3. **APIs externas (serviços de fora) só se você quiser.** Dá para conectar a sua voz por API, o seu gerador de imagens e a sua IA, ou não conectar nada.
4. **Pipeline (a linha de produção do vídeo) em blocos, que você altera na hora.** Viu algo errado num bloco? Você mexe só nele, na hora que quiser, sem refazer o vídeo inteiro.
5. **IA integrada para conversar sobre o vídeo.** Em estúdio local, o normal é você dar o tema e o roteiro, ele criar, e acabou: se você não gostou de alguma coisa, não tem como melhorar. Aqui você conversa com a Pandora e pede a mudança.
6. **Um sistema que se adapta a você.** "Eu quero esse estilo", "eu quero aquilo": o PANDORA guarda as suas dicas e vai melhorando a cada vídeo, do seu jeito.
7. **Cidade Pandora.** Está ficando popular montar a sua própria cidade de IA. Você não precisa montar: aqui ela já vem pronta, com cada canal numa rua e cada etapa do vídeo numa casa.
8. **Oráculo:** canais, agenda, notas e logins guardados só no seu computador.
9. **Código aberto:** você lê, estuda e modifica à vontade.

## A dúvida que sobra: no que você quer gastar?

O produto você não precisa mais pagar. Ele é seu. Só sobra uma escolha:

| | O que você gasta | O que acontece |
|---|---|---|
| **Pagar pelo produto** | mensalidade recorrente de um estúdio | você paga todo mês por algo que agora é gratuito |
| **Cuidar do programa sozinho** | a cota da sua IA | você conserta, otimiza e cria função nova por conta própria |
| **Pagar pela conveniência** | a assinatura do PANDORA Pro | eu cuido do programa e a sua IA fica inteira para produzir |

> **Se você gasta 50% da cota da sua IA para otimizar o programa, são 50% a menos de vídeos e 50% a menos de chance de monetizar o seu canal.**

> "Hoje você paga por um estúdio. Agora não precisa mais: cada um tem o seu e pode modificar à vontade. O que eu te ofereço no Pro não é o estúdio, porque esse eu já te entreguei de graça. É conveniência: você usa a sua IA para produzir vídeo e eu fico responsável por deixar o programa cada vez melhor."
>
> **Suavi, criador do PANDORA**

## O que o PANDORA versão Pro entrega?

| | Outros estúdios locais pagos | PANDORA Gratuito | PANDORA Pro |
|---|---|---|---|
| Vídeo longo 16:9 | sim | **sim** | **sim** |
| Vídeos por dia | em geral, trava de 1 a 2 | **sem trava artificial** | **sem trava artificial** |
| APIs externas | em geral, escondidas | você conecta se quiser | você conecta se quiser |
| Alterar um bloco na hora | em geral, não | **sim** | **sim** |
| Conversar com a IA sobre o vídeo | em geral, não | **sim** | **sim** |
| Sistema que se adapta a você | em geral, não | **sim** | **sim** |
| Cidade de IA | você monta por fora | **Cidade Pandora** | **Cidade Pandora** |
| Código | fechado | **aberto** | privado, com atualização entregue pronta |
| Estilos para vídeo longo | poucos | 18 | **110** |
| Vozes prontas | poucas | 10 | **mais de 500** |
| Shorts 9:16 | em geral, não | não | **Estúdio de Shorts, com 14 motores** |
| Cortes | em geral, não | não | **sim** |
| Mímico (copia o estilo de um vídeo) | não | não | **sim** |
| Atualizações | quando vêm | cerca de 1 por mês, pelo GitHub | **constantes** |
| Comunidade | varia | Discord | **comunidade Pro, com acesso pela Whop** |

### As abas que o Pro abre

1. **Mímico:** copia o estilo de um vídeo.
2. **Estúdio de Shorts:** vídeos 9:16 feitos do zero.
3. **Biblioteca de Shorts:** os motores e os estilos dos Shorts.
4. **Cortes:** um vídeo seu vira vários Shorts.
5. **Personagens:** uma personagem desenhada explica o assunto.
6. **Blocos 3D:** história com bonecos de blocos.
7. **Documentário 3D:** fotos e documentos num cenário 3D.
8. **Rotinas do canal:** vídeos criados e agendados sozinhos.
9. **Turbo:** a Pandora planeja, constrói e confere o vídeo inteiro sozinha.
10. **Criar estilo:** você traz um estilo novo de animação.
11. **Análise do canal:** números e ideias do seu canal.

<img src="docs/readme/vitrine-pro.png" alt="A tela dos Shorts na versão gratuita: uma apresentação da versão Pro, sem o código dela" width="100%">

### Função premium: Mímico

Você mostra um vídeo e o Mímico copia o estilo dele: o motion, a animação, o texto, o ritmo da edição e o jeito do roteiro. Tudo.

<a href="pandora/web/vitrine/copia-de-estilo.mp4"><img src="docs/readme/mimico-lado-a-lado.jpg" alt="Lado a lado: o vídeo original, a Pandorinha mímica e o vídeo que o PANDORA fez copiando o estilo" width="100%"></a>

**[▶ Assistir à comparação lado a lado](pandora/web/vitrine/copia-de-estilo.mp4):** à esquerda, o vídeo original; no meio, a Pandorinha mímica; à direita, o vídeo que o PANDORA fez copiando o estilo.

### Estúdio de Shorts: as formas e os motores

**As formas de Short:**

1. Notícia
2. Curiosidade
3. Personagem que explica
4. História em blocos 3D
5. Corte de um vídeo seu, com edição por cima ([veja um corte feito no PANDORA](pandora/web/vitrine/exemplo-corte.mp4))

**Os 14 motores de animação** (o Blocos já roda no Pro; os outros entram nas atualizações):

1. Blocos
2. Blocos Complexo
3. Documentário 3D
4. Desenho 3D
5. Animação 3D
6. Toon
7. Reconstrução 3D
8. Pixel art
9. Explicativo flat
10. Boneco palito
11. História de palito
12. Colagem
13. Editorial
14. Documentário técnico

<img src="pandora/web/vitrine/motores/blocos.jpg" alt="Quadro feito no motor Blocos" width="24%"> <img src="pandora/web/vitrine/motores/documentario-3d.jpg" alt="Quadro feito no motor Documentário 3D" width="24%"> <img src="pandora/web/vitrine/motores/toon.jpg" alt="Quadro feito no motor Toon" width="24%"> <img src="pandora/web/vitrine/motores/pixel.jpg" alt="Quadro feito no motor Pixel art" width="24%">

Um quadro de cada motor está em [`pandora/web/vitrine/motores`](pandora/web/vitrine/motores). Os créditos estão no [`LICENCAS.md`](LICENCAS.md).

### 110 estilos para vídeo longo e mais de 500 vozes

O Gratuito vem com 18 estilos de motion e 10 vozes. O Pro abre a biblioteca inteira: **110 estilos para produzir vídeo longo** e **mais de 500 vozes** para narrar.

### Desenvolvimento constante

- **Atualizações constantes:** o programa melhora sem você gastar a cota da sua IA com isso.
- **Estilos novos nos Shorts toda semana.**
- **Motores dos Shorts no vídeo longo:** alguns motores dos Shorts serão levados depois para o vídeo longo, para produzir o vídeo inteiro neles.
- **Comunidade Pro**, com acesso pela Whop.

<div align="center">

### O estúdio é seu, de graça. O Pro é para quem prefere produzir em vez de consertar.

<a href="https://discord.gg/uMwFFYG9u"><img src="https://img.shields.io/badge/Conhecer%20o%20PANDORA%20Pro%20na%20Comunidade-7C3AED?style=for-the-badge&logo=discord&logoColor=white" alt="Conhecer o PANDORA Pro na Comunidade PANDORA"></a>

</div>

### O que não está aqui

O código das funções do Pro não está neste repositório: não é uma tela trancada, os arquivos não vêm. As telas dessas funções mostram só uma apresentação e o botão para a página da versão Pro.

### Como conferir que é outro código (e não uma tela trancada)

Depois de instalar, na pasta do programa:

```
.venv\Scripts\python.exe ferramentas\auditar_separacao.py
```

O programa confere os arquivos, os imports, as dependências, a interface montada, a licença e o histórico do git (quando a pasta veio por `git clone`), liga o servidor de verdade com as chaves de corte viradas e pede as rotas das funções pagas. O passo a passo está em [`docs/SEPARACAO.md`](docs/SEPARACAO.md); o teste `testes/test_separacao.py` falha se um módulo pago aparecer.

## Antes de instalar, leia isto

O PANDORA **não foi testado numa grande variedade de computadores**. Por isso ele traz instruções e guias internos (arquivos `.md`) que orientam a **sua IA** (Claude Code, Codex ou outro assistente que trabalhe numa pasta) a instalar e otimizar o PANDORA no seu próprio computador: comece por [`INSTALAR-COM-IA.md`](INSTALAR-COM-IA.md).

## O que o computador precisa

| Peça | O que precisa |
|---|---|
| Sistema | Windows 10 ou 11, 64 bits |
| Placa de vídeo | NVIDIA GTX 1050 Ti com 4 GB ou melhor (driver 551.76 ou mais novo) ou AMD Radeon RX 7000/9000 |
| Memória | no mínimo 4 GB na placa de vídeo (VRAM) e 16 GB de RAM; veja os três perfis, logo abaixo |
| Disco livre | 25 GB para instalar e mais 10 GB para os vídeos (de preferência num SSD) |
| Internet | para baixar cerca de 11 GB na instalação |
| Pasta | fora do OneDrive, com caminho curto (ex.: `C:\PANDORA`) |
| IA de texto | um assistente de IA no PC, com a sua conta (ex.: Claude Code ou Codex): escreve roteiro e direção |

Todo o trabalho pesado roda na **placa de vídeo**. Sem placa compatível o PANDORA não roda: ele nunca joga o trabalho pesado no processador. Duas partes ficam no processador: a captura dos quadros dos estilos de motion, feita por um navegador sem janela, e o desenho do mapa da Cidade (de 10 segundos a cerca de 1 minuto, em 2 núcleos).

### Três perfis de computador

| | Mínimo | Recomendado | Folgado |
|---|---|---|---|
| Memória da placa de vídeo (VRAM) | 4 GB (por exemplo, NVIDIA GTX 1050 Ti ou GTX 1650) | 8 GB (por exemplo, AMD RX 7600: foi nela que o PANDORA foi medido) | 12 GB ou mais |
| Memória RAM | 16 GB (com 13 GB grava, mas no limite; abaixo de 13 GB o vídeo não grava) | 16 a 32 GB | 32 GB ou mais |
| O que o ajuste muda | a legenda passa para o modelo pequeno, que cabe na placa junto com o resto | nada | nada |
| O que você faz | feche navegador, jogos e outros programas enquanto o vídeo grava, e prefira vídeos mais curtos | com 16 GB de RAM, feche o navegador enquanto o vídeo grava | nada |

Placa de 6 GB fica entre o mínimo e o recomendado: funciona sem ajuste; o programa só avisa para usar a legenda no modelo pequeno e preferir vídeos mais curtos (a troca é sua, em Conexões > Motores no PC, campo Modelo do Whisper). O perfil folgado não tem ajuste extra: nenhuma configuração deixa o programa mais rápido, só sobra espaço.

O ajuste não acontece sozinho na instalação. **Com a sua IA:** o `INSTALAR-COM-IA.md` ensina qualquer assistente (Claude Code, Codex ou outro) a medir o computador, dizer em qual perfil ele cai e ajustar o PANDORA para ele, mexendo só no que o programa permite. **Sem IA:** depois de instalar, use o botão **Pegar leve neste PC**, em Ajustes > Sistema.

## Como instalar e abrir, em 3 passos

1. **Baixe.** Pegue o repositório (**Code > Download ZIP**, ou `git clone https://github.com/Suaviiiii/PANDORA-Studio.git`) e descompacte numa pasta fora do OneDrive.
2. **Instale. Com a sua IA (recomendado):** abra o assistente de IA nessa pasta e cole o pedido pronto de [`INSTALAR-COM-IA.md`](INSTALAR-COM-IA.md). **Sem IA:** clique duas vezes em `INSTALAR_PANDORA.bat` e espere (20 min a 1 h). Caiu a internet ou deu erro? Rode de novo: ele continua de onde parou.
3. **Abra.** Use o atalho **PANDORA** na área de trabalho (ou `ABRIR_ESTUDIO.bat`, http://127.0.0.1:4330). Depois de abrir, veja a placa de vídeo em Ajustes > Sistema e confira a sua IA em Cérebro (botão Validar todas). Os vídeos ficam na pasta `projetos`, dentro da pasta do PANDORA.

O repositório traz o código, os estilos de motion e as vozes prontas. Os programas e modelos que fazem o trabalho pesado o instalador baixa, uma vez, das fontes oficiais, para dentro da pasta do PANDORA (nada no sistema):

| O quê | Para quê |
|---|---|
| Python 3.12 | roda o programa |
| PyTorch para a sua placa (CUDA na NVIDIA, ROCm na AMD) | a IA roda na placa de vídeo |
| FFmpeg (com NVENC e AMF) | monta e codifica o vídeo na placa |
| Node.js 22, motor de motion e navegador sem janela | grava os estilos de motion |
| GSAP 3.14.2 (licença própria, ver `licencas/GSAP.md`) | biblioteca de animação dos estilos |
| Modelos de IA, cerca de 7 GB (voz, legenda, juiz visual, rostos e texto nas imagens) | narração, legenda, conferência das imagens |

A lista completa, com a licença e a fonte de cada item, está em [`LICENCAS.md`](LICENCAS.md). As suas chaves ficam só no `config.json` do seu computador (modelo em `config.exemplo.json`); ele nunca vai para o repositório.

## Suporte

O suporte é na Comunidade PANDORA, no Discord: [discord.gg/uMwFFYG9u](https://discord.gg/uMwFFYG9u). Com o programa aberto, o mesmo endereço está em Ajustes > Sobre, no botão **Abrir a comunidade**. Antes de pedir ajuda, vale deixar a sua IA rodar o diagnóstico: o `INSTALAR-COM-IA.md` ensina o caminho e os consertos dos problemas conhecidos.

## Extensão do navegador (opcional)

A extensão serve para gerar imagens no Flow com a sua própria conta. Para ligar: abra a página de extensões do navegador, ative o **Modo do desenvolvedor**, clique em **Carregar sem compactação** e escolha a pasta `extensao`. Ela pede a permissão de depuração porque o editor do Flow não aceita digitação simulada. Só o Flow foi testado; os outros sites ainda não. Sem a extensão, as imagens vêm de outros geradores. O uso de cada site segue as regras dele.

Depois de carregar: no PANDORA, abra **Geração no navegador** (na Fila), clique em **Conectar a extensão (uma vez só)**, copie o código e cole no painel da extensão (o ícone do PANDORA Hub na barra do navegador).

## Privacidade

O PANDORA roda no seu computador, e as suas chaves ficam só no seu `config.json`. Ele só usa a internet para:

- baixar o que o instalador baixa;
- buscar imagens, filmagens, mapas e trilhas;
- gerar imagens em serviços de fora;
- falar com a IA de texto e com a voz por API que você escolher;
- a extensão do navegador, quando você liga, usando a sua conta nos sites de geração.

Nada é enviado ao criador do PANDORA.

## Vozes

As 10 vozes prontas vêm dentro do repositório, em `pacotes/vozes-prontas.zip`, e o instalador as coloca na biblioteca: Renata (feminina), Laura (feminina), Juliana (feminina), Melissa (feminina), Larissa (feminina), Murilo (masculina), Daniel (masculina), Thiago (masculina), Eduardo (masculina), Lucas (masculina). Se sumirem, use **Importar pacote .zip** na tela Voz com esse arquivo. Elas vêm do conjunto de gravações FLEURS, do Google (licença Creative Commons Atribuição 4.0). Clonar uma voz e importar um áudio seu também funcionam. As demais vozes da biblioteca são da versão Pro.

## Atualizar

A versão gratuita se atualiza por aqui, pelo GitHub (em média uma vez por mês). Projetos, vozes, configuração e programas instalados nunca vão para o repositório, então atualizar não mexe neles.

- **Baixou com `git clone`:** clique duas vezes em `ATUALIZAR_PANDORA.bat`.
- **Baixou o ZIP:** baixe o ZIP novo, abra e copie o conteúdo da pasta de dentro dele por cima da sua pasta do PANDORA, aceitando substituir os arquivos.

Depois, rode `INSTALAR_PANDORA.bat` de novo: ele só baixa o que a versão nova pedir e confere o resto.

## Estilos de motion

Cada estilo mantém o crédito e a licença do autor original (MIT ou Apache-2.0); os dois estilos próprios do PANDORA seguem a licença do programa. A origem de cada um está em [`LICENCAS.md`](LICENCAS.md), pelo nome da pasta (entre parênteses na lista abaixo).

**Documentário e investigação**

- Dossiê de Mesa (`pandora.arquivo`)
- Documentário Noir (`pandora.webdoc`)
- Mesa de luz de arquivo (`lemo.archive-lighttable`)
- Montagem construtivista (`lemo.kino-montage`)
- Briefing por satélite (`lemo.satellite-briefing`)
- Cinematográfico (`code2mp4.cinematic`)

**Dados e explicação**

- Explicativo de papel (`herk.vox-explainer`)
- Tecnológico (`code2mp4.tech`)
- Orbital (`code2mp4.orbital`)
- Tipografia com vermelho (`hyperframes.vignelli`)
- Desenho em linha (`mg15.02-line-art`)

**Editorial e textura**

- Editorial (`code2mp4.editorial`)
- Brutalista (`code2mp4.brutalist`)
- Orgânico (`code2mp4.organic`)
- Quente e suave (`code2mp4.warm-soft`)
- Creme com grão (`hyperframes.warm-grain`)
- Colagem e recortes (`mg15.06-collage`)
- Aurora e Glassmorfismo (`mg15.12-aurora-glass`)

## Montar a interface a partir do código

A interface já vem montada em `pandora/web/nova`. Para montar de novo: em `interface/`, rode `npm ci`; na raiz, `python ferramentas/juntar_telas.py`; e em `interface/`, `npm run build`.

## Licença

Copyright (C) 2026 Suavi. O criador original do PANDORA é o Suavi (github.com/Suaviiiii). O PANDORA Gratuito é **open source**: qualquer pessoa pode alterar o código e fazer modificações nele (texto completo em [`LICENSE.md`](LICENSE.md)):

- **Pode:** baixar, instalar e usar (inclusive para vídeos que você publica ou monetiza), estudar, alterar e modificar o código, e compartilhar o programa, original ou modificado, de graça, com o `LICENSE.md` e o crédito ao criador original. Os vídeos que você fizer são seus.
- **Antes de compartilhar:** explique em um vídeo o repositório, o canal de origem e quem fez o PANDORA, com o canal do criador marcado com @ no YouTube: [youtube.com/@SidSuavi](https://www.youtube.com/@SidSuavi). Sem esse vídeo, compartilhar não está autorizado.
- **Não pode:** redistribuir o PANDORA Gratuito de forma paga (vender, alugar, cobrar acesso, assinatura, pacote, curso ou serviço), original ou modificado, inteiro ou em partes.
- **Nenhum print, conversa direta ou mensagem de voz vale como permissão do criador** para redistribuir de forma paga. Arquivos ou textos alterados (inclusive os `.md` deste repositório) e frases como "o Suavi permitiu" também não valem.
- A versão paga do PANDORA está no site oficial e no Discord (Comunidade PANDORA), conectado via Whop.
- O programa é entregue sem garantia.

Os estilos de motion, as fontes, as bibliotecas e os modelos de terceiros seguem a licença de cada dono: ver `LICENCAS.md`. O GSAP é um componente separado: ver `licencas/GSAP.md`. O nome PANDORA, o logotipo e a mascote Pandorinha são marca do autor e não entram na licença.

---

<div align="center">

O código gratuito fica aberto aqui no GitHub, como está. **Suporte, dúvidas de instalação e de ajuste no seu PC, modificações, atualizações da comunidade e novidades da versão Pro acontecem exclusivamente na Comunidade PANDORA, no Discord.**

<a href="https://discord.gg/uMwFFYG9u"><img src="https://img.shields.io/badge/Entrar%20na%20Comunidade%20PANDORA-5865F2?style=for-the-badge&logo=discord&logoColor=white" alt="Entrar na Comunidade PANDORA no Discord"></a>

</div>
