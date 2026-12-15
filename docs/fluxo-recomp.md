# Fluxo de recompilação e testes

O alvo inicial é a edição europeia En/Fr `MS20902E` do Xbox original. A referência é a sequência inicial de Oakvale em inglês, já reproduzida no xemu 0.8.140 com a imagem limpa do Jogo 4.

Essa edição já tem um caminho de recompilação x86 com XRecomp e ports de Xbox original como referência para o Switch. O Anniversary é um remaster de Xbox 360 com renderização refeita em Unreal Engine 3. Usá-lo exigiria outra análise do executável e outro caminho para levar gráficos e áudio ao Switch. [Xbox Wire](https://news.xbox.com/en-us/2013/06/04/games-fable-anniversary-reveal/) · [Unreal Engine](https://www.unrealengine.com/blog/fable-legends?lang=en-US)

| Etapa | Ambiente | Critério de passagem |
| --- | --- | --- |
| Referência e teste de legenda | xemu no Windows, com a XISO original e uma cópia de teste | Abertura e fala do pai corretas. Acentos, quebras de linha e voz preservada na cópia em PT-BR. |
| Primeira execução do recomp | Executável nativo no PC, com XRecomp e logs do runtime | Um jogo novo passa pela intro, chega a Oakvale e responde aos controles. Conferir áudio, diálogo e arquivos de save. |
| Adaptação para Switch 1 | Homebrew `.nro`, usando devkitA64 e libnx | Conferir a abertura no Eden, depois repetir Oakvale no console. Medir memória e tempo de quadro em modo portátil com clocks padrão. |

O xemu executa o jogo original e permite validar a modificação de dados cedo. O executável recompilado usa um runtime no PC para as APIs do Xbox. Ao mover esse runtime para o Switch, gráficos NV2A, áudio, arquivos e controle precisam ser integrados à plataforma. Um emulador de Switch pode ajudar a conferir se o `.nro` abre. O teste de desempenho e compatibilidade gráfica precisa do console.

## O que reaproveitar dos outros projetos

- **XRecomp** já relata Oakvale no Android ARM64. O projeto associa a execução às bibliotecas de runtime e pode registrar endereços que a análise estática perdeu para ajudar numa nova geração. A rota de Windows é experimental. [XRecomp](https://github.com/MisterAlex95/Xrecomp)
- **Burnout 3 Switch** gera C a partir do XBE e valida a integração com NV2A, áudio e o build do `.nro`. **Manhunt NX** reaproveita seu backend OpenGL e documenta problemas que aparecem só no hardware, como acesso à memória e sincronização de vídeo e áudio. [Burnout 3 Switch](https://github.com/antoxa2584x/burnout3-sw) · [Manhunt NX](https://github.com/marmota94/manhunt1_nx)
- **Conker** usa uma revisão do executável fixada por hash e documenta builds para PC e Switch. É uma referência para separar problemas da revisão de entrada dos problemas do backend da plataforma. [Conker: Live & Reloaded](https://github.com/rashevskyv/conker-lr-recomp)

Os vídeos de Modern Vintage Gamer sobre [N64Recomp](https://www.youtube.com/watch?v=WK5VuOInqlg&t=285s) e [XenonRecomp](https://www.youtube.com/watch?v=hqpw-QPsdCg&t=236s) têm capítulos sobre a tradução do código de máquina. O vídeo da [Digital Foundry sobre Unleashed Recompiled](https://www.youtube.com/watch?v=vjgt7PlLtEo&t=171s) mostra a etapa seguinte, com o pacote nativo de PC e os dados do jogo fornecidos à parte. O caso do Sonic é de Xbox 360. A explicação sobre a carga de trabalho do runtime vem do programador do projeto. [Entrevista com Skyth](https://www.gamedeveloper.com/programming/how-a-sonic-unleashed-preservation-project-hopes-to-protect-obscure-ports)

## Repetir a geração inicial

O Python 3.12.10 e o Capstone 5.0.7 ficam sob `work/toolchain/python`. O código-fonte do XRecomp foi extraído ao lado do snapshot em `references/`. A primeira passagem usa a imagem limpa e para após gerar C, antes de compilar o executável do PC. Ela dispensa a extração completa dos dados do jogo.

```powershell
$root = (Resolve-Path .).Path
$python = Join-Path $root 'work/toolchain/python/tools/python.exe'
$image = Join-Path $root 'work/xemu/jogo4/Fable-Europe.xiso.iso'
$output = Join-Path $root 'work/recomp/fable-eu'
Push-Location (Join-Path $root 'references/Xrecomp-c34529a56a6ebc0fae2ab7c5d7122e1a30b77918')
try {
    & $python -u -m tools.prepare $image --work $output --no-build --no-data --no-mods
} finally {
    Pop-Location
}
```

Para compilar no Windows depois da geração de C, o XRecomp documenta o uso padrão do Visual Studio Build Tools e do Windows SDK. Também documenta uma rota experimental com MinGW-w64. Usei MinGW-w64, CMake e Ninja em versões portáteis, com instalação e build sob `work/`. [Guia do XRecomp para Windows](https://github.com/MisterAlex95/Xrecomp/blob/c34529a56a6ebc0fae2ab7c5d7122e1a30b77918/docs/desktop/windows.md)

Para recompilar no ambiente local preparado, use o Python portátil com o runtime já compilado, os arquivos de link e o diretório temporário em `work/recomp/windows-mingw/`. Os scripts versionados em `tools/windows/` apontam para essas pastas. Uma cópia nova do repositório exige preparar esses arquivos locais primeiro.

```powershell
$env:FABLE_TEST_MAP_SIZE = '768'
& '.\work\toolchain\python\tools\python.exe' '.\tools\windows\build-title.py'
```

O script experimental `tools/windows/build-probe.py` reutiliza `title-link.rsp` para gerar `nv2a-wait-01/probe.exe` com contadores de flush. A opção `FABLE_DIAG_D3D_WATCH=1` ativa o monitor experimental quando o serviço D3D está habilitado e o modo `mirror` está desativado. O teste de controle abaixo usa o executável original.

A primeira geração terminou com sucesso em `work/recomp/fable-eu/project`. O relatório registra 40.048 funções processadas, 396 fontes `.c` e dois cabeçalhos. A geração apontou três alvos de chamada sem resolução, 20 ocorrências de instruções sem implementação e um ponto de decodificação incorreta de E/S. O log está em `work/recomp/codegen-fable-eu.log`.

O primeiro executável de Windows, `work/recomp/fable-eu/project/build/title_4d5300d1.exe`, foi compilado com MinGW e entrou no código recompilado. A configuração padrão limitou a reserva de memória do jogo e o teste terminou com divisão por zero em `0x000AB99E`. Um mapeamento maior deixou o jogo carregar arquivos e enviar comandos à NV2A. Com o caminho DMA, a execução ficou esperando a GPU antes de abrir o menu. A leitura por segmentos também não abriu a janela. Os logs estão em `work/recomp/windows-mingw/fable-native-*-error.log`.

O ponto recorrente `0x008556FA` fica no laço em que o D3D aguarda a confirmação do flush da NV2A, no registrador `0xFD100410`. O [diagnóstico posterior](#diagnóstico-do-semáforo-no-windows) encontrou o bit zerado durante a espera persistente. O diagnóstico curto gravado em `work/recomp/windows-mingw/fable-nv2a-trace-error.log` capturou a inicialização, antes desse ponto.

## Legendas de bancada

[`Prepare-SubtitleTest.py`](../tools/Prepare-SubtitleTest.py) usa o parser XDVDFS do XRecomp e o editor de texto do FableDecomp. Ele valida os hashes da revisão europeia e cria um `text.biz` separado com duas traduções de teste, uma na narração inicial e outra na conversa com o pai. Mantém o ID, falante, banco de voz e os demais registros. A opção `--xiso-output` gera uma cópia local que o xemu pode abrir diretamente. Nas configurações do jogo, as legendas devem estar habilitadas.

As duas entradas sem marcas de diálogo servem para testar o caminho básico no emulador. A imagem local é `work/xemu/jogo4/Fable-Europe-ptbr-test.xiso.iso`, com perfil de xemu em `work/xemu/jogo4/ptbr-test.toml`.

A imagem de teste chegou ao tutorial de Oakvale no xemu 0.8.140. Em 13 de dezembro de 2026, o usuário confirmou que viu texto em português nessa imagem. A confirmação ainda não identifica qual das duas falas apareceu nem cobre o banco maior.

Também foi extraído o `text.big` da GameVicio com 7-Zip, sem executar o instalador. A primeira adaptação reutilizou 8.607 dos 9.377 textos alterados no banco de PC. O banco candidato está em `work/xemu/jogo4/ptbr-gamevicio-overlay/Data/lang/English/text.biz`. O script preservou os metadados do banco de Xbox e adiou 686 entradas com marcas posicionais, 69 com texto de origem diferente no Xbox e 15 com marcadores que mudam entre o original e a tradução. O banco candidato foi validado por releitura e testado no xemu. [Tradução da GameVicio](https://www.gamevicio.com/traducoes/) · [Plano de localização](pt-br.md)

A imagem remontada `work/xemu/jogo4/Fable-Europe-ptbr-gamevicio.xiso.iso` exibiu erro de leitura após os logotipos. A nova imagem `work/xemu/jogo4/Fable-Europe-ptbr-layout.xiso.iso` mantém a disposição original do disco e coloca o banco PT-BR em uma área de preenchimento verificada. A comparação byte a byte confirmou que apenas o registro do banco e essa área mudaram. A nova imagem foi aberta com o perfil `ptbr-layout.toml` e um HDD de teste separado, sem o cache da tentativa anterior. O teste em jogo deve conferir o menu, a narração, os acentos, as quebras de linha e o áudio dos primeiros diálogos de Oakvale.

Em 13 de dezembro de 2026, o xemu exibiu a narração inicial em PT-BR com o banco de 8.607 entradas. A legenda observada mostrou os acentos e coube em duas linhas completas. A cena inicial em Oakvale também exibiu a fala e o comando para pular a cena em português.

O teste em Oakvale mostrou uma lacuna concreta. O botão “Avançar” aparece em PT-BR, mas a fala sobre a Rosie (`TEXT_QST_048_TEDDYGIRL_LOST_TEDDY_10`) continua em inglês. A comparação local confirmou que o texto inglês coincide nas duas edições e que o banco da GameVicio tem a tradução. O registro do Xbox tem uma marca de diálogo, por isso o importador preservou a fala original. Essa entrada é um caso de teste para remapear as marcas de posição preservando o vínculo com o áudio. A captura fica em `work/evidencias/2026-12-13-xemu-oakvale-rosie.png`.

Para abrir a imagem de duas falas no xemu instalado na pasta vizinha, use o perfil de teste e inicie um jogo novo.

```powershell
& '..\Xemu\xemu.exe' -config_path (Resolve-Path 'work/xemu/jogo4/ptbr-test.toml').Path
```

Para regenerar o banco com os 8.607 textos com os arquivos locais, execute a partir da raiz do repositório.

```powershell
$python = '.\work\toolchain\python\tools\python.exe'
$image = 'work/xemu/jogo4/Fable-Europe.xiso.iso'
$output = 'work/xemu/jogo4/ptbr-gamevicio-overlay/Data/lang/English/text.biz'
$pcOriginal = 'work/pc-disc1/text.big'
$pcTranslation = 'work/ptbr/gamevicio/data/lang/English/text.big'
& $python tools/Prepare-SubtitleTest.py $image $output --pc-original $pcOriginal --pc-translation $pcTranslation
```

## Diagnóstico do semáforo no Windows

A série local em `work/recomp/windows-mingw/nv2a-wait-01/` usou o executável de 768 MiB, dados limpos extraídos, saves novos por execução, executor de pushbuffer ativo, percurso DMA e watchdog de 20 segundos. Cada pasta contém o ambiente e os logs. O código de saída 3 corresponde ao watchdog.

| Execução | Observação |
| --- | --- |
| `base` | O executor recebeu liberações 5 e 7 sem endereço de destino. GET e PUT estabilizaram em `0x009DBAB8`, com zero flips. A pilha inclui o retorno `0x008556BC` da rotina de espera de fence. |
| `peek` | Ao fim do teste, o flush estava zerado. O dispositivo em `0x0085FDE0` tinha contador 9 e apontava para o semáforo em `0x80006000`, que continha 3. |
| `transitions` | Ao adicionar apenas `RECOMP_WATCH=0xFD100410`, o observador registrou a subida de 0 para `0x10000`. A amostra final voltou a 0 e reproduziu o mesmo semáforo. O observador não identificou a instrução que limpou o bit. |

Os registradores da thread principal e a pilha correspondem ao laço em `0x00855390` de `sub_00855260`. Com o alvo 7 e o contador 9, a comparação continua enquanto 9 − 7 é menor que 9 − 3. O último ponto de espera registrado em `0x008556FA` antecede esse laço.

No snapshot local, `recomp_d3d_start` tem corpo vazio no Windows. No caminho POSIX, um monitor encontra o dispositivo e chama `recomp_d3d_watch_once`, que fornece o destino das liberações ao executor. O próximo experimento é verificar se a ativação desse serviço entrega a liberação 7 e permite sair do laço. A cópia experimental `probe.exe` compilou, mas o Controle de Aplicativos do Windows bloqueou sua execução. A variante experimental continua sem validação.

A XISO PT-BR validada manteve o SHA-256 `6ca46e9d68effb9b3c51de75974f7867d10d9f620aefee65fde715ddda399f03` antes e depois dos testes.

### Teste do semáforo com o executável original

No Windows, a execução `work/recomp/windows-mingw/nv2a-wait-01/fence-mirror/` usou `RECOMP_D3D_DEVICE_PTR=0x862288` e `RECOMP_D3D_FENCE=mirror`, mantendo o percurso DMA. O observador `RECOMP_WATCH=0x80006000` registrou a sequência 5 → 7 → 9. Aos 20 segundos, o semáforo e o contador do dispositivo valiam `0x291`. O jogo já tinha enviado quadros e aberto arquivos de vídeo e da interface.

O modo `mirror` copia o contador de submissão para o semáforo. Isso valida que a espera pode ser liberada e permite testar a etapa seguinte. A entrega da liberação pelo executor, usando o monitor de dispositivo da variante experimental, continua pendente de validação. A configuração completa e os logs estão na pasta de cada execução.

Na execução `titulo/`, a introdução terminou com 6.240 quadros e o framebuffer mostrou “Press START” no quadro 70 e seguintes. A captura preservada é `work/evidencias/2026-12-13-windows-press-start.png`. O processo continuou até a demonstração automática `Fable_attract_English.xmv`. Um START de 1.000 ms enfileirado por `RECOMP_PAD_LIVE` durante a tela de título não produziu registro de leitura do controle nem abriu as opções. O watchdog encerrou o teste aos 450 segundos. No diagnóstico curto `ohci/`, o driver acessou os registradores OHCI0 e leu `0x100` nas quatro portas na inicialização. A seção seguinte registra os testes com o cache preparado.

### Controle USB no Windows em 15 de dezembro

O teste `ohci` começou com cache vazio. O jogo configurou o controlador USB perto dos 10 segundos. Em `src/usb/ohci.c` do XRecomp, a thread desiste após 1.500 esperas de 4 ms enquanto o controlador está inativo. Isso dá cerca de 6 segundos nominais. A mensagem de conexão multiplica o número de esperas por 20 ms, por isso seu tempo impresso superestima a espera nominal.

O teste `usb-warm` reutilizou uma cópia de `ohci/saves/Cache` e chegou à inicialização USB em cerca de 2 segundos. A porta 3 do hub corresponde ao primeiro controle no jogo. Em `controle-fisico` houve apenas uma transferência, mesmo com o cache. Em `controle02`, com janela visível e rastreamento USB, o runtime registrou o botão A e o START físico antes do primeiro comando de `pad.txt`. A inicialização ainda varia entre execuções.

Para repetir o teste local na raiz do projeto, use o PowerShell em uma sessão nova. A execução dura até dez minutos e cria uma pasta própria com logs, quadros e saves de teste.

```powershell
$env:RECOMP_D3D_DEVICE_PTR = '0x862288'
$env:RECOMP_D3D_FENCE = 'mirror'
$env:RECOMP_USB_PADS = '1'
$env:RECOMP_USB_TRACE = '1'
$env:RECOMP_USB_STATS = '1'
$env:RECOMP_INPUT_DIAG = '1'
$env:RECOMP_PAD_LIVE = 'pad.txt'
$env:RECOMP_FB_WINDOW = '1'
$env:RECOMP_FB_DUMP = 'frame'
$env:RECOMP_PB_REPORT_MS = '2000'
$variante = 'controle-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
& '.\tools\windows\Run-NativeTest.ps1' -Variant $variante -WarmCache -Seconds 600 -Executable 'work/recomp/fable-eu/project/build/title_4d5300d1.exe'
```

## Carregamento de Oakvale

Em `controle02/err.log`, as linhas 3806 e 4353 mostram A e START antes da entrada virtual. O START virtual de 1.200 ms na tela de título abriu a criação de perfil. A confirmação com A de 250 ms gravou `saves/UDATA/4d5300d1/17BC17F1B373/Profile.bin` e iniciou o carregamento. Os quadros 163 e 192 estão em `work/evidencias/2026-12-15-controle02-00163.png` e `work/evidencias/2026-12-15-controle02-00192.png`.

O último grupo de arquivos solicitado inclui StartOakValeWest, StartOakvaleMemorialGarden e StartOakValeEast. Com a barra cheia, o contador permaneceu em 7.525 apresentações, GET e PUT em `0x009FE688`. A atividade USB continuou. Os ordinais 277 e 294 (entrada e saída de seção crítica) cresceram rapidamente, com retornos observados em `0x000487D0`, `0x00048849`, `0x00048913` e `0x005F3257`. A janela foi fechada antes do watchdog, com saída 0. Ainda falta identificar a condição de saída desse carregamento e confirmar Oakvale em jogo.
