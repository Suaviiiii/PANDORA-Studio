# Instalar e ajustar o PANDORA com a ajuda de uma IA

Este guia é para quem **não é programador**. Em vez de seguir um manual, você abre um assistente de IA (o Claude, por
exemplo) dentro da pasta do PANDORA e pede com as suas palavras. A IA mede o seu computador, avisa se ele não dá conta,
instala, ajusta os números do programa para a sua máquina e confere o resultado.

## 1. O mínimo que o computador precisa

| Peça | Mínimo | O que acontece abaixo disso |
|---|---|---|
| Placa de vídeo | NVIDIA GTX 1050 Ti com 4 GB ou melhor, ou AMD RX 7000 / 9000 | Placa integrada, Intel ou nenhuma: **a instalação para**. NVIDIA GTX 9 ou AMD RX 6000: a IA avisa do risco e só continua com o seu "sim". |
| Memória da placa | 4 GB | Menos de 4 GB: **não instala**. As imagens geradas vêm sempre de serviços de fora, em qualquer placa. Menos de 6 GB: a legenda passa para o modelo pequeno. De 6 a 7,5 GB: funciona; o programa só avisa para usar a legenda no modelo pequeno e preferir vídeos mais curtos. |
| Programa da placa NVIDIA (driver) | 551.76 ou mais novo | A IA pede para **você** atualizar e espera. Ela não instala driver sozinha. |
| Memória RAM | 16 GB (com 13 GB grava, mas no limite) | Menos de 13 GB: o vídeo não grava. A IA avisa e pergunta se você quer instalar mesmo assim. |
| Disco livre | 25 GB para instalar, mais 10 GB para os vídeos | Menos de 25 GB: **a instalação para** até você liberar espaço. |
| Windows | 10 ou 11, de 64 bits | Windows de 32 bits ou muito antigo: **não instala**. |
| Onde fica a pasta | Fora do OneDrive, com caminho curto (ex.: `C:\PANDORA`) | A IA pede para mover a pasta antes de instalar. |

Todo o trabalho pesado roda na **placa de vídeo**. O PANDORA nunca usa o processador como plano B: sem placa
compatível ele para e avisa.

### Três perfis de computador

Veja em qual coluna o seu computador cai. A IA mede isso sozinha no primeiro passo; sem IA, o botão **Pegar leve neste
PC** (Ajustes > Sistema) faz a mesma conta depois de instalado.

| | Mínimo | Recomendado | Folgado |
|---|---|---|---|
| Memória da placa de vídeo (VRAM) | 4 GB (por exemplo, NVIDIA GTX 1050 Ti ou GTX 1650) | 8 GB (por exemplo, AMD RX 7600: foi nela que o PANDORA foi medido) | 12 GB ou mais |
| Memória RAM | 16 GB (com 13 GB grava, mas no limite) | 16 a 32 GB | 32 GB ou mais |
| O que o ajuste muda | A legenda passa para o modelo pequeno, que cabe na placa junto com o resto | Nada | Nada |
| O que você faz | Feche navegador, jogos e outros programas enquanto o vídeo grava, e prefira vídeos mais curtos | Com 16 GB de RAM, feche o navegador enquanto o vídeo grava | Nada |

- **O ajuste não acontece sozinho na instalação:** ele só é gravado quando a IA aplica (com o seu "sim") ou quando você
  aperta **Pegar leve neste PC**.
- **Placa de 6 GB** fica entre o mínimo e o recomendado: funciona sem ajuste. O programa só avisa para usar a legenda no
  modelo pequeno e preferir vídeos mais curtos; a troca é sua, em Conexões > Motores no PC (campo Modelo do Whisper).
- **O perfil folgado não tem ajuste extra.** Nenhuma configuração deixa o programa mais rápido: sobra espaço, e só.
- **O tempo de cada etapa** aparece estimado na tela. No começo valem os tempos do computador de referência (a tela
  avisa que são iniciais); depois do primeiro vídeo feito no seu PC, a conta já é a da sua máquina.

## 2. Como usar

1. Descompacte ou baixe o PANDORA numa pasta fora do OneDrive.
2. Abra o seu assistente de IA **nessa pasta**. No Claude Code: abra o programa, escolha a pasta do PANDORA e comece
   uma conversa.
3. Copie um dos pedidos abaixo e cole na conversa.
4. Responda "sim" ou "não" quando a IA perguntar. Ela pergunta antes de baixar, antes de mudar qualquer coisa e
   sempre que o seu computador ficar abaixo do mínimo.

### Pedidos prontos (copie e cole)

**Para instalar:**

> Instale o PANDORA neste computador. Leia `INSTALAR-COM-IA.md` e siga a parte "Para a IA". Antes de instalar, meça
> o meu PC e me diga em português simples se ele dá conta.

**Para ajustar depois de instalado ("como otimizar sozinho no meu PC?"):**

> O PANDORA já está instalado. Meça o meu computador e ajuste o programa para ele, seguindo `INSTALAR-COM-IA.md`.
> Me diga o que mudou e por quê.

**Quando algo deu errado:**

> O PANDORA deu erro (ou travou, ou ficou lento). Rode o diagnóstico, me explique o que achou e conserte só o que
> estiver no catálogo de problemas conhecidos, seguindo `INSTALAR-COM-IA.md`.

## 3. O que a IA faz, em ordem

| Passo | O que ela faz | Quanto leva |
|---|---|---|
| 1. Medir | Lê a placa, a memória, o disco e o Windows. Não muda nada. | Menos de 1 minuto |
| 2. Avisar | Compara com o mínimo da tabela acima e conta o que achou. Se algo bloqueia, para aqui. | Na hora |
| 3. Instalar | Baixa cerca de 11 GB das fontes oficiais e monta o programa. | De 20 minutos a 1 hora |
| 4. Ajustar | Calcula os limites certos para a sua máquina (quanta memória usar, qual modelo de legenda) e grava só o que muda. | Menos de 1 minuto |
| 5. Conferir | Testa a placa, a voz e a gravação do vídeo. Só diz que deu certo depois de ver o resultado. | 1 a 2 minutos |

## 4. O que a IA nunca faz

- Não desliga antivírus, firewall nem nenhuma proteção do Windows, e não roda nada como administrador.
- Não instala driver nem programa no sistema sem perguntar a você.
- Não digita senha, não faz login por você e não lê nem mostra as suas chaves.
- Não joga o trabalho pesado para o processador.
- Não apaga nada seu e não muda o código do PANDORA.
- Não inventa conserto: o que não está no catálogo de problemas ela só anota e explica.

---

## Para a IA

Você vai instalar ou ajustar o PANDORA no computador de uma pessoa que não é programadora. Fale em português do
Brasil, simples, explique as siglas e dê os tempos em minutos. Todo comando roda na pasta do PANDORA (a que tem este
arquivo), no PowerShell.

Leia, antes de qualquer comando:

1. `instalador/GUIA-DA-IA.md`: a medida da máquina e o ajuste dos limites para ela.
2. `instalador/problemas_conhecidos.json`: os únicos consertos permitidos.

Regras que não mudam:

1. **Trabalho pesado nunca no processador.** Sem placa compatível, pare. Nunca proponha `device="cpu"`, `libx264`,
   `-hwaccel none` nem "plano B no processador". O processador só faz o inevitável (baixar, descompactar, instalar
   pacotes): diga isso à pessoa antes de instalar.
2. **Nunca mexa na segurança do Windows**: antivírus, Windows Defender, SmartScreen, firewall, controle de conta
   (UAC), `Set-ExecutionPolicy`, `Unblock-File`, registro do sistema. O `-ExecutionPolicy Bypass` dos comandos abaixo
   vale só para aquele comando. Nada roda como administrador.
3. **Nunca instale driver nem programa no sistema sem perguntar.** Explique o porquê e deixe a pessoa decidir.
4. **Nunca digite senha** nem faça login por ela. Nunca leia, mostre ou envie chaves do `config.json`.
5. **Anote cada ação** antes de fazer:
   `powershell -NoProfile -ExecutionPolicy Bypass -File instalador\diagnosticar.ps1 -Registrar "o que vou fazer e por quê"`
6. **Nunca reescreva este guia, o catálogo nem o código do PANDORA.** Problema que o catálogo não conhece: anote,
   explique à pessoa e deixe no diagnóstico. Não invente conserto.
7. **Nunca diga que deu certo sem ver o resultado** (o ✓ do diagnóstico e do `gpu verificar`).
8. Não apague nada da pessoa. Mover pasta, apagar variável de ambiente, reinstalar programa: só com o "sim" dela.
9. Nunca abra um programa que o diagnóstico marcou como quebrado (`programas_invalidos`).
10. O instalador demora mais de 2 minutos: rode em segundo plano, acompanhe pelo `runtime\instalar.log` (são 9
    passos) e nunca rode dois ao mesmo tempo. Não rode o `.bat` (ele espera uma tecla no fim).

Os seis passos (o `instalador/GUIA-DA-IA.md` cita estes números):

**Passo 1 — Medir.** `powershell -NoProfile -ExecutionPolicy Bypass -File instalador\diagnosticar.ps1` (só lê, menos
de 1 minuto; grava `runtime\diagnostico_instalacao.json` com `fatos`, `problemas` e `caminho`). Conte à pessoa, em
poucas linhas: placa, memória da placa, memória RAM, disco livre e os problemas achados.

**Passo 2 — Resolver os problemas.** Para cada item de `problemas` (os `bloqueia` primeiro), explique `sintoma` e
`causa` e faça o que está em `acao_da_ia`; com `precisa_permissao: true`, pergunte antes. `bloqueia`: não instale
enquanto não resolver. `aviso`: só conte. Depois de cada conserto, rode o Passo 1 de novo.

**Passo 3 — Escolher o caminho** pelo `caminho` do JSON: `parar` (vá para o Passo 6), `instalar` (avise antes: baixa
uns 11 GB, leva de 20 min a 1 h, usa o processador só para baixar e instalar pacotes) ou `conferir` (já instalado:
use `-SoConferir`, que não baixa nada).

**Passo 4 — Instalar**, em segundo plano, com a placa que o diagnóstico indicou (o `caminho.comando` já vem pronto):
`powershell -NoProfile -ExecutionPolicy Bypass -File instalador\instalar.ps1 -Placa <amd ou nvidia>`. Depois ajuste
para a máquina pelo `instalador/GUIA-DA-IA.md` (ver a recomendação com
`.venv\Scripts\python.exe -m pandora.nucleo.perfil_maquina` e aplicar).

**Passo 5 — Conferir:** `.venv\Scripts\python.exe -m pandora gpu verificar` e o diagnóstico do Passo 1 de novo.

**Passo 6 — Diagnóstico, sempre (deu certo ou não):** o comando com `-Exportar`, no fim deste guia.

Quando o computador não bate o mínimo:

| O diagnóstico diz | O que você faz |
|---|---|
| `bloqueia` (sem placa compatível, placa com menos de 4 GB, disco com menos de 25 GB, Windows de 32 bits) | Não instale. Explique o motivo em uma ou duas frases e diga o que a pessoa precisa trocar ou liberar. |
| `aviso` de placa fora do mínimo | Explique o risco e só continue com o "sim" da pessoa. |
| Memória RAM abaixo de 13 GB (`limite_ram_pct = None`) | Diga que o vídeo não vai gravar nesta máquina e que o recomendado é 16 GB. Não existe ajuste que resolva e não proponha rodar no processador. |
| Memória RAM de 13 a 16 GB | Avise para fechar o navegador e outros programas enquanto o vídeo grava. Para a memória RAM a recomendação não grava nada (veja a tabela de adaptação, logo abaixo). |
| Placa com menos de 6 GB | Aplique a recomendação (ela grava o modelo de legenda pequeno) e avise que vídeos longos demoram mais. |
| Placa de 6 a 7,5 GB | A recomendação não grava nada, só avisa: conte o aviso (usar a legenda no modelo pequeno e preferir vídeos mais curtos). |
| `atrapalha` (pasta no OneDrive, caminho comprido, variável de ambiente no lugar errado) | Faça o que o catálogo manda em `acao_da_ia`, pedindo o "sim" quando `precisa_permissao` for verdadeiro. |

**Como adaptar o PANDORA a este computador (vale para qualquer IA).** O ajuste é pequeno de propósito. Tudo o que
existe está nesta tabela; os comandos estão em `instalador/GUIA-DA-IA.md`.

| O que a máquina tem | O que o programa faz | O que você, IA, faz |
|---|---|---|
| Placa com menos de 6 GB | `perfil_maquina` recomenda `whisper_modelo = openai/whisper-small` | Aplique e conte que a legenda usa o modelo pequeno. |
| Placa de 6 a 7,5 GB | Só avisa (legenda no modelo pequeno e vídeos curtos) | Conte o aviso. Não grave nada por conta própria: se a pessoa quiser a legenda pequena, ela troca em Conexões > Motores no PC (campo Modelo do Whisper). |
| Placa de 8 GB ou mais | Nada a ajustar | Diga que não havia o que mudar. |
| RAM de 16 GB ou mais | O limite de memória já é o padrão (80%, sempre deixando 3 GB para o Windows) | Com 16 GB, repasse o aviso de fechar o navegador. |
| RAM de 13 a 15 GB | Pode calcular um limite menor que o padrão; se calcular, ele volta em `nao_editavel` (a tela ainda não grava esse número) | Não edite o `config.json` à mão: anote no registro (regra 5) e conte à pessoa para fechar os outros programas. |
| Placa AMD que não é a RX 7600 | A voz local na AMD só foi medida na RX 7600 | Conte que a placa dela não foi testada. Se a voz não ligar, é caso para o diagnóstico: não invente valor. |
| Placa NVIDIA | O instalador mede o codificador de vídeo sozinho (`gpu otimizar`) | Nada: confira no Passo 5. |

O que **não existe**, então não proponha: rodar qualquer etapa no processador; trocar o motor de voz, de legenda ou de
vídeo por outro programa; baixar modelo que o instalador não baixa; mexer em `nucleos_cpu`, `limite_cpu_pct` ou
`max_paralelo_midia`; prometer tempo por vídeo. Se a pessoa pedir algo assim, explique que o PANDORA não tem esse
ajuste e deixe anotado no diagnóstico. No fim, conte em poucas linhas: em qual dos três perfis o computador caiu, o
que foi gravado (antes e depois) e o que ela precisa fazer (fechar programas, preferir vídeos curtos).

Pronto é: `gpu verificar` com ✓ em `placa`, `pytorch_placa`, `pytorch_voz` e `codificador`, e o diagnóstico sem
`bloqueia` nem `atrapalha`. No máximo três tentativas; na terceira falha, pare e gere o diagnóstico:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File instalador\diagnosticar.ps1 -Exportar
```

Sai um `.zip` na área de trabalho (relatório e registros, sem chaves nem senhas). Mostre o caminho: é ele que a
pessoa usa para pedir ajuda. Instalou? Diga para abrir pelo atalho **PANDORA** na área de trabalho: depois de abrir,
a pessoa vê a placa em Ajustes > Sistema e confere a IA em Cérebro (botão Validar todas); os vídeos ficam na pasta
`projetos` do PANDORA.
