# Guia da IA: instalar e ajustar o PANDORA para este PC

Para qualquer IA que vá instalar o PANDORA no computador de uma pessoa. Fale em português simples, explique siglas,
tempos em minutos. Todo comando roda **na pasta onde o PANDORA está** (a que tem `INSTALAR_PANDORA.bat`), no
PowerShell. As regras de segurança, o jeito de instalar e de consertar estão na parte "Para a IA" de
`INSTALAR-COM-IA.md`: leia ela inteira antes. Este guia só acrescenta a medida da máquina e o ajuste para ela.

Por que ajustar: os limites do PANDORA (memória RAM, prazos de espera) foram medidos num PC de 32 GB de RAM, 6
núcleos e placa AMD RX 7600 de 8 GB. Num PC diferente, o mesmo número pode travar a máquina ou desistir cedo demais.

## Passos

1. **Medir a máquina antes de instalar** (só lê, menos de 1 minuto):
   ```
   powershell -NoProfile -ExecutionPolicy Bypass -File instalador\diagnosticar.ps1
   ```
   Conte à pessoa: placa de vídeo e memória dela, memória RAM, disco livre. Siga os Passos 1 a 3 do `INSTALAR-COM-IA.md`.
   Memória RAM abaixo de 13 GB: avise que o PANDORA não consegue gravar o vídeo nessa máquina e pergunte se ela quer
   instalar mesmo assim.

2. **Instalar e conferir** pelos Passos 4 e 5 do `INSTALAR-COM-IA.md`. O ajuste fino vem depois porque ele usa o Python que o
   instalador coloca.

3. **Ver a recomendação para este PC** (só lê, não grava nada):
   ```
   .venv\Scripts\python.exe -m pandora.nucleo.perfil_maquina
   ```
   Mostra a medida e, para cada valor, o número recomendado e o porquê. Leia as linhas `AVISO` para a pessoa com as
   suas palavras. `limite_ram_pct = None` quer dizer que a memória não dá: o vídeo não vai gravar.

4. **Aplicar** (grava no `config.json` só o que muda):
   ```
   .venv\Scripts\python.exe -c "from pandora.nucleo import perfil_maquina as p; print(p.aplicar(p.recomendar(p.medir())))"
   ```
   `mudou` = o que foi gravado (antes, depois). `nao_editavel` = o que o programa ainda não deixa gravar por aqui:
   **não edite o `config.json` à mão**; anote no registro (regra 5 do `INSTALAR-COM-IA.md`) para ir no diagnóstico.

5. **Conferir de novo** com o comando do Passo 5 do `INSTALAR-COM-IA.md` e fechar com o Passo 6 (o `.zip` de diagnóstico), sempre.

## Quando algo falha

| O que aconteceu | O que fazer |
|---|---|
| O instalador parou dizendo que a placa AMD não é RX 7000/9000 | É o aviso de placa fora do mínimo. Explique o risco (problema `placa_fora_do_minimo` do catálogo); só com o "sim" da pessoa rode `powershell -NoProfile -ExecutionPolicy Bypass -File instalador\instalar.ps1 -Placa amd`. Placa integrada (Radeon Graphics): pare. |
| `limite_ram_pct = None` ou aviso de memória | Não há ajuste que resolva: diga que precisa de 16 GB de RAM ou mais. Nunca proponha rodar no processador. |
| Aviso "feche o navegador" | Diga à pessoa para deixar o navegador e outros programas fechados enquanto o vídeo grava. |
| Placa de 4 a 8 GB, a voz local não liga ou a narração demora demais | Conte a alternativa da voz por API (Google Text-to-Speech, Fish Audio ou ElevenLabs), pelo quadro "Voz por API" do `INSTALAR-COM-IA.md`. A pessoa cria e cola a chave em Conexões; você não. Só a narração sai da placa: a voz por API não destrava placa com menos de 4 GB, memória RAM abaixo de 13 GB nem disco abaixo de 25 GB. |
| `python -m pandora.nucleo.perfil_maquina` dá erro | A instalação não terminou: volte ao Passo 2. |
| Qualquer outro erro | Procure em `instalador\problemas_conhecidos.json` (pelo `diagnosticar.ps1`) e siga o `INSTALAR-COM-IA.md`. O que não estiver lá: anote e mande no diagnóstico; não invente conserto. |
