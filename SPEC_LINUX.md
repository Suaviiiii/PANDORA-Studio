# Especificação: suporte Linux para o PANDORA

**Estado:** proposta para revisão pelo mantenedor  
**Upstream:** https://github.com/Suaviiiii/PANDORA-Studio  
**Objetivo:** adicionar instalação e execução nativas em Linux, preservando integralmente o fluxo atual de Windows.

## 1. Escopo

Adicionar uma instalação reproduzível, feita por Bash, que prepare o ambiente do PANDORA e inicie o servidor local já existente. O uso normal deve abrir a interface web em um navegador no endereço local (por padrão `http://127.0.0.1:4330`). O servidor deve continuar disponível se a janela do navegador for fechada, conforme o comportamento atual do aplicativo.

O porte não deve remover, renomear ou alterar o instalador, lançadores, configurações ou comportamento de Windows. Os arquivos Linux devem ter nomes próprios e lógica separada. A documentação deve deixar claro quais distribuições, drivers e GPUs foram efetivamente testados.

## 2. Compatibilidade proposta

- Linux x86_64 com Bash 4 ou superior e Python 3.12.
- Fedora KDE como primeira plataforma de validação; outras distribuições só devem ser anunciadas após validação equivalente.
- Instalação sem privilégios de administrador. Dependências de sistema ausentes devem ser listadas com comandos de instalação sugeridos para a distribuição detectada; o instalador não deve executar `sudo` automaticamente.
- GPU AMD/NVIDIA: detecção e seleção explícitas do backend PyTorch suportado. Para AMD, validar ROCm na distribuição e combinação de kernel/driver escolhida. Não presumir que o backend Windows/DirectML/AMF funciona em Linux. O modo CPU deve ser oferecido apenas se o projeto já suportar tal modo e deve informar claramente o custo de desempenho.
- Espaço, memória, GPU, driver e ferramentas necessários devem ser detectados antes de downloads grandes. Exibir resumo e pedir confirmação antes de iniciar a instalação.

## 3. Inventário de portabilidade (executado sobre o código real, 13/12/2026)

O inventário foi feito nesta cópia do código, que é um clone versionado completo (ver seção 9). Resumo por classe:

**Já preparadas para fora do Windows** — o padrão `... if os.name == "nt" else 0` já existe no código:
- `nucleo/util.py` (`limitar_recursos` só no nt), `nucleo/espera_ram.py`, `voz/omnivoice/motor.py` e `longo.py`, `nucleo/gpu_ajuste.py`, `pandora/__init__.py`, `abrir_solto`/`rodar_com_prazo` (creationflags via `getattr(..., 0)`, que vale 0 fora do nt).

**Confirmadas multiplataforma sem mudança:**
- O ponto de entrada da interface é `python -m pandora web` (`pandora/__main__.py`), confirmado multiplataforma.
- O servidor já liga preso a `127.0.0.1` (porta 4330, subindo até a 4339 quando ocupada) e recusa Host estranho (anti-DNS-rebinding, `servidor/web.py`). A seção 4 não precisa pedir o que já é assim.
- FFmpeg vem do pacote `imageio-ffmpeg` (binário por plataforma): `util.ffmpeg_exe()` não presume Windows; não há `ffprobe` (a duração sai do próprio ffmpeg).
- A abertura da interface usa `webbrowser.open` como reserva, que funciona no Linux.

**Específicas de Windows, a adaptar — fases 1-2 (implementadas nesta cópia):**
- Caminho do Python da placa: `Scripts/python.exe` (Windows) × `bin/python` (Linux) — `config.python_gpu_padrao()`.
- Detecção de placa: PowerShell no Windows; `lspci` (com reserva em `/sys/class/drm`) no Linux — módulo novo `nucleo/sistema.py`, despachado por `util.placas()`. A VRAM livre: PowerShell/registro no Windows; `nvidia-smi`/`rocm-smi` no Linux.
- Trava de arquivo entre processos: `msvcrt` no Windows; `fcntl.flock` no Linux (antes era sem trava fora do Windows).
- Abertura de pasta no gerenciador: `os.startfile` × `xdg-open` — `util.abrir_pasta`, nos 4 pontos que abriam pasta.
- Fontes para desenhar texto: pasta do Windows × `fc-match` (fontconfig) — `sistema.fonte_linux`, nunca devolve arquivo inexistente.
- Decodificação de vídeo pela placa: `d3d11va` no Windows; fora dele, nada por enquanto (VAAPI só depois de validado).
- Infraestrutura de testes: `ferramentas/temporarios.py` presumia disco do Windows (`RAIZ.anchor` vira `/` no Linux e o import quebrava).
- Diagnóstico de placa (`rotas_beta`, `gpu_ajuste`, `perfil_maquina`) agora mostra o que o sistema da pessoa enxerga, sem mudar as chaves JSON que a interface consome.
- **Registro de Windows (winreg): camada de compatibilidade** em `sistema.py` (`winreg()` devolve o módulo só no Windows, `pasta_downloads_linux()` pelo xdg-user-dirs, `nome_do_processador()` pelo /proc) — todos os 5 usos (`web.pasta_downloads`, `ia_aplicativos`, `navegador_pc` ×3, `perfil_maquina`) passam por ela; a tela IA de texto (`/inteligencia`) abria com `ModuleNotFoundError: No module named 'winreg'` por um guarda faltando.
- **Varredura completa (13/12/2026, segunda onda)**: `render_gpu._espera_sem_giro` achava só `amdhip64*.dll` (o busy-wait do HIP ocupava um núcleo no Linux: agora acha `torch/lib/libamdhip64.so`); `animado._ponte` matava com `taskkill` (agora `util.matar_arvore`); login da IA abria `cmd /k` (agora terminal do Linux: konsole/gnome-terminal/xterm/..., com aviso de comando à mão se não houver); `preparo.instalar_claude` abria PowerShell (no Linux devolve o comando oficial do npm); `rotas_ia_guia.comando()` escrevia `.venv\Scripts\python.exe` no config das IAs guia (agora `bin/python`); `conserto.faltando()` acusava o que não falta (caminhos `Scripts/` e `node.exe`); avisos do agy e do Claude diziam "no PowerShell" e a atualização mandava rodar `.bat` (textos por sistema); `abrir_janela` agora usa os Chromiums do PATH no Linux (modo aplicativo `--app`).
- **Varredura completa (terceira onda)**: `midia/geracao._navegador` só tinha caminhos de Windows — o botão "Entrar no ChatGPT" não achava navegador no Linux (agora os Chromiums do PATH, com os nomes de Fedora: `brave-browser`); `perfil_em_uso` olhava só `lockfile` (a trava do Chromium no Linux é `SingletonLock` "máquina-PID", com lixo de queda de luz tratado pelo PID). O Firefox **não** atende a este fluxo (a automação é Chromium/Playwright e a sessão mora no perfil dele), mas o estúdio em si abre em qualquer navegador.
- **Cadeia do ChatGPT/Flow (13/12, validada ponta a ponta nesta máquina)**: o login gravava os cookies com a loja de segredos do KDE e a automação reabria com `--password-store=basic` (do Playwright) — sessão ilegível entre os dois (`--password-store=basic` no login também, medido no Fedora); o lançamento da automação acendia `navigator.webdriver` e o Cloudflare desafiava a página inteira (`--disable-blink-features=AutomationControlled` explicito resolve, o espírito da faixa que o código já remove); o detector de sessão procurava `#prompt-textarea`, id que o ChatGPT de hoje não usa mais (agora: caixa `contenteditable` **sem** botão "Log in"/"Sign up", medido nos dois estados); a conferência agora espera até 4 min e, se o site desafiar, manda resolver na janela aberta — nunca contorna verificação (a mesma regra do projeto).

**Específicas de Windows, a adaptar — fases seguintes (pendências declaradas):**
- Codificadores de vídeo: `h264_amf`/`h264_nvenc` (`util.PLACAS`, `pc_fraco.GRAVADORES`). No Linux: NVENC a validar com o binário do `imageio-ffmpeg`; AMF vira VAAPI; o fallback no processador já existe.
- Janela própria e atalhos do Windows (`PANDORA.pyw`, `janela_propria.py`, `.bat`, `instalador/*.ps1`): ficam intactos; o Linux recebe lançador próprio (fase 3).
- Conserto via `INSTALAR_PANDORA.bat`: recusado com aviso claro fora do Windows (implementado).
- Chrome headless do Playwright e Node: caminhos do Linux adicionados (`~/.cache/ms-playwright`, `chrome-headless-shell-linux64`, `node` do PATH como última opção) — a validação real vem na fase 5.
- Descoberta da IA de texto: Claude/Ollama/OpenCode já se acham pelo PATH; os aplicativos da Loja (`ia_aplicativos.py`) são Windows e continuam sem efeito fora dele. Pendência: provar na fase 5.
- `limitar_recursos` (Job Object do Windows): sem equivalente sem privilégios no Linux (cgroups/`systemd-run`); fora do nt já é sem operação. Documentar que o teto de CPU/RAM do modo PC fraco não se aplica ao Linux até haver validação.

Classificação mantida: implementar adaptações por detecção de plataforma ou módulos separados, sem mudar o resultado Windows. Preferir caminhos e APIs multiplataforma; não espalhar condicionais de SO pelo código sem necessidade — por isso os pontos novos do Linux moram em `nucleo/sistema.py`.

## 4. Interface de instalação e execução (nomes finais)

Scripts dedicados, espelhos dos de Windows (que ficam intactos): `INSTALAR_PANDORA_LINUX.sh` e
`ABRIR_ESTUDIO_LINUX.sh` na raiz; `DESINSTALAR_LINUX.sh` para remover; a lógica mora em
`instalador/instalar_linux.sh`, `instalador/abrir_linux.sh` e `instalador/desinstalar_linux.sh`
(Windows: `.bat` na raiz → `instalador/*.ps1`; Linux: `.sh` na raiz → `instalador/*.sh`).

### Instalador

- Usar `#!/usr/bin/env bash` e modo estrito (`set -Eeuo pipefail`), com tratamento de erro que identifique a etapa e preserve logs úteis.
- Recusar execução como root; não usar `sudo`, não modificar arquivos do sistema e não instalar pacotes globais.
- Exigir uma pasta de instalação escolhida pelo usuário, fora de diretórios sincronizados/problemáticos. Guardar runtime, `.venv`, dependências locais, modelos, cache, logs e projetos em locais documentados e consistentes.
- Ser idempotente e retomável: validar checksums quando disponíveis, baixar para temporários, verificar os arquivos antes de substituir e não apagar projetos/configurações do usuário em uma atualização.
- Instalar versões suportadas de Python e Node localmente ou usar versões do sistema após checagem de compatibilidade; não presumir que os comandos `python`, `python3`, `pip` ou `node` apontam para versões adequadas.
- Instalar dependências Python/Node em ambientes isolados do projeto. Selecionar wheels oficiais PyTorch para o backend identificado, sem baixar builds de uma GPU diferente.
- Não baixar/instalar modelo ou binário sem informar tamanho aproximado, origem, licença e espaço necessário.
- Gerar configuração local sem sobrescrever chaves existentes. Segredos não devem aparecer no terminal, logs, argumentos de processo ou repositório.
- Produzir um relatório final com versões, backend detectado, localização, itens pendentes e comando de abertura.

### Lançador

- Ativar o ambiente Python do projeto e executar o ponto de entrada existente (`python -m pandora web`, confirmado multiplataforma; ver seção 3).
- Vincular o servidor somente a `127.0.0.1` por padrão; nunca expor a porta na rede sem uma opção explícita.
- Evitar processos duplicados. Verificar que a porta está livre e identificar com segurança uma instância já ativa do PANDORA antes de reutilizá-la.
- Abrir o navegador padrão com `xdg-open` quando disponível. Se não houver navegador, imprimir a URL e deixar o servidor ativo.
- Suportar execução em terminal e em segundo plano com PID/log sob diretório de dados do usuário; fornecer comando de parada que só encerre a instância do PANDORA iniciada pelo lançador.
- Tratar SIGINT/SIGTERM, falhas de inicialização e fechamento do navegador sem deixar processos órfãos.

### Integração opcional com KDE/desktop Linux

- Oferecer um lançador `.desktop` instalado por usuário em `${XDG_DATA_HOME:-$HOME/.local/share}/applications`, sem exigir privilégios.
- Usar `Exec` apontando para o lançador Linux com caminhos corretamente escapados; `Terminal` deve refletir se o script mostra status em terminal.
- Instalar ícone do projeto somente se os direitos/licença permitirem; caso contrário, usar ícone genérico ou deixar o campo omitido.
- Atualizar o banco de aplicações (`update-desktop-database`, se disponível) sem falhar quando a ferramenta estiver ausente.
- Explicar que o usuário pode fixar o aplicativo no painel do KDE pelo menu de aplicações.

## 5. Separação de dados e atualização

- Reutilizar os diretórios atuais de dados se já forem portáveis; caso contrário, definir claramente se os dados ficam dentro da pasta escolhida ou seguem XDG (`XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_CACHE_HOME`). Não dividir projetos entre locais sem migração explícita.
- Atualização deve preservar `config.json`, chaves, projetos e arquivos do usuário, e só substituir arquivos gerenciados pelo projeto após validação.
- Desinstalação deve remover apenas runtime/atalho criados pelo instalador. Dados, projetos e chaves devem ser preservados por padrão; remoção completa deve ser uma opção explícita com confirmação.
- Documentar migração/backups entre Windows e Linux, sem prometer portabilidade de ambientes virtuais, executáveis ou cache de modelos.

## 6. Segurança e integridade

- Baixar de fontes oficiais já aprovadas pelo projeto; preferir HTTPS e validação de checksum/assinatura quando publicada.
- Nunca usar padrões `curl | bash` ou `wget | sh`; baixar, revisar/verificar e só então executar scripts.
- Não executar como root, não desativar SELinux/firewall e não enfraquecer permissões do sistema.
- Não enviar telemetria ou conteúdo dos projetos. O bind local e permissões de arquivos devem proteger a interface, logs e credenciais.
- Preservar as licenças do PANDORA e componentes de terceiros; registrar qualquer nova dependência e sua licença.

## 7. Verificação e critérios de aceite

O porte está pronto para PR quando:

1. A documentação separa claramente Windows e Linux e apresenta uma matriz de plataformas efetivamente verificadas.
2. Os arquivos existentes de Windows permanecem funcionais e sem regressões introduzidas pelo porte.
3. Em uma instalação Linux limpa, o Bash detecta requisitos ausentes antes de baixar modelos e completa uma instalação nova sem privilégios administrativos.
4. Reexecutar o instalador atualiza/retoma sem duplicar ambientes ou perder configuração, projetos e chaves.
5. O lançador inicia um único servidor acessível apenas em localhost e abre a interface no navegador; falhas são reportadas com logs acionáveis.
6. GPU suportada é identificada e usada pelo PyTorch e pela cadeia de vídeo; caso não seja suportada, a instalação explica o motivo e oferece apenas modos realmente funcionais.
7. Testes cobrem caminhos com espaços e caracteres não ASCII, ausência de navegador/`xdg-open`, porta ocupada, interrupção do download, reinício, encerramento e ausência de permissões de root.
8. O atalho `.desktop` é opcional, por usuário, aparece no menu KDE e inicia o servidor corretamente.
9. Nenhum teste afirma suporte a uma GPU/distribuição que não tenha sido executada no hardware correspondente.

## 8. Plano sugerido para implementação

1. Fazer o inventário de dependências e localizar os limites entre lógica do aplicativo e ambiente Windows.
2. Tornar multiplataforma somente os módulos compartilhados indispensáveis (caminhos, descoberta de executáveis, subprocessos, notificações e servidor), com verificação de regressão Windows.
3. Implementar e revisar os scripts Bash, instalação isolada e detecção de backend.
4. Validar primeiro em Fedora KDE x86_64; registrar versões exatas de Fedora, kernel, driver, PyTorch/ROCm/CUDA, FFmpeg e Node.
5. Validar inicialização, criação de um projeto e exportação curta de vídeo; investigar aceleração de GPU e codecs separadamente.
6. Adicionar lançador XDG/KDE, documentação, instruções de diagnóstico e matriz de suporte.
7. Abrir PR pequeno e revisável com resultados, limitações e etapas reproduzíveis.

## 9. Estado desta cópia de trabalho

Atualizado em 13/12/2026. A premissa antiga desta seção (que a pasta não tinha o código) não vale mais: este diretório é um clone versionado do repositório, com o histórico intacto.

Estado atual do porte:

1. **Inventário do item 3: feito** sobre o código real (resultados na seção 3).
2. **Fases 1-2: implementadas** — módulos compartilhados multiplataforma (`nucleo/sistema.py` novo; adaptações em `util.py`, `config.py`, `motor_html.py`, `llm.py`, `conserto.py`, diagnósticos, rotas de pasta e abertura; `ferramentas/temporarios.py`), com o codificador de vídeo do Linux descoberto empiricamente (seção 3 e `PLACAS_LINUX` em `util.py`).
3. **Fases 3-6: implementadas** — `instalador/instalar_linux.sh` (9 passos espelhando o `instalar.ps1`: sem root, sem sudo, resumo SHA256 em todo download, retomável, `.desktop` por usuário, import das vozes prontas), `instalador/abrir_linux.sh` (servidor único em localhost, `stop`/`status` que só mexem no processo aberto pelo lançador), `instalador/desinstalar_linux.sh` (dados preservados por padrão), `INSTALAR_LINUX.md` (documentação e matriz de suporte) e `instalador/linux_ajustar.py` (prova de verdade do codificador, gravada no config.json).
4. **Testes**: `testes/test_sistema_linux.py` e a suíte `testes/` inteira verde no Linux (34 testes); os casos exclusivos de Windows pulam fora dele, e o comportamento no nt é o mesmo.
5. **Fases 4-5: validadas nesta máquina — Fedora Linux 45 KDE, kernel 7.3.8-300.fc45.x86_64, AMD Radeon RX 7600 XT (Navi 33), driver Mesa 26.2.8 / rocm-smi 7.2.1**:
   - Instalação nova pelo próprio script: Python 3.12.16 (Astral), torch 2.10.0+rocm7.0, Node 22.23.4 do sistema, Chrome headless 159, GSAP, modelos (~7 GB), vozes prontas importadas (10), 23 GB no total. Rodar de novo: idempotente, nada duplicado, config preservada.
   - Placa: sonda com kernel real passou nos dois ambientes ("AMD Radeon Graphics", pico 4,5 GB de VRAM).
   - Codificador de vídeo: o binário do `imageio-ffmpeg` não grava na placa no Linux; o do sistema grava pelo VAAPI/AV1 — gravado no config.json (`ffmpeg_exe`, `codificador_linux: "vaapi"`).
   - Estúdio: `ABRIR_ESTUDIO_LINUX.sh --segundo-plano` liga um único servidor em `127.0.0.1:4330`, `abrir` de novo não duplica, `stop` encerra só a instância dele.
   - Projeto de validação (roteiro pronto, zero cota de IA): voz OmniVoice na placa (19,6 s de áudio em 22,9 s) e tempos do Whisper large-v3-turbo na placa (52 palavras, pico 4,5 GB) — cadeia de áudio completa no ROCm.
   - Exportação curta: cena de demo de um pacote de motion em 16:9 e 9:16, codificada em AV1 pelo VAAPI da placa (~5 Mb/s, 30 fps) via motor HTML + FFmpeg.
6. **Pendências declaradas** (ficam visíveis na tela com aviso próprio): DirectML (cabeças) é do Windows — sem caminho na placa no Linux; AMF no Linux pede a biblioteca do fabricante (o hardware da RX 7000/9000 no Linux grava por VAAPI/AV1, e `h264`/`hevc` na exportação saem como AV1); teto de recursos (Job Object) sem equivalente sem privilégios; múltiplas placas (nó VAAPI fixo em `renderD128`); IA de texto fora do PATH (Claude/agy) precisa de instalação e login próprios.
