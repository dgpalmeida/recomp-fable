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

### Repetição rápida no Windows, 15 de dezembro de 2026

Use as variáveis do [teste de controle](#controle-usb-no-windows-em-15-de-dezembro) até a definição de `$variante`. Substitua a chamada final por este trecho para pular os vídeos e evitar a descompressão dos dois maiores arquivos gráficos. Use uma variante nova por teste.

```powershell
$env:RECOMP_XMV = 'skip'
& '.\tools\windows\Run-NativeTest.ps1' -Variant $variante -CachedGraphics -PtBr -Seconds 240 -Executable 'work/recomp/fable-eu/project/build/title_4d5300d1.exe'
```

Em outro terminal, use o nome da pasta recém-criada em `work/recomp/windows-mingw/nv2a-wait-01/`. Acrescente `start:1200` em ASCII ao arquivo `pad.txt` dessa pasta na tela de título. Acrescente `a:250` em outra linha quando DONE estiver selecionado. Aguarde o watchdog (saída 3). Para examinar possíveis retornos da pilha, passe o caminho de `err.log` a `work/toolchain/python/tools/python.exe tools/windows/inspect-watchdog.py`. O script confere o SHA-256 do XBE e procura instruções CALL que terminam nos valores GS. A pilha também contém dados e retornos antigos. Confirme cada candidato no código gerado.

- `-CachedGraphics` inclui `-WarmCache` e copia apenas `graphics.big` e `xbox/textures.big` da subpasta de gráficos de `controle02/saves/Cache` sobre a cópia do cache de `ohci`. Preserve ambas as fontes. Com o cache de `ohci` sozinho, `oak05` ainda lia arquivos de som aos 245 s. Em `oak03`, com os vídeos completos, a leitura chegou a `dialogue.lut` aos 360 s. Nenhuma dessas amostras representa a parada final.
- `-PtBr` copia cerca de 3,5 GB de dados por execução e substitui somente `Data/lang/English/text.biz` na cópia. O script separa o `text.big` inglês do cache copiado para o jogo regenerá-lo. Sem `-PtBr`, a junção continua apontando para os dados originais. O executável é o mesmo nos dois idiomas. A comparação byte a byte confirmou o XBE original e o banco do overlay dentro da XISO validada.
- Em `oak06pt`, o perfil Padrão foi salvo em `saves/UDATA/4d5300d1/12E2173E177B/Profile.bin`. As capturas `work/evidencias/2026-12-15-oak06pt-{4,9,18,32}.png` mostram título, perfil e dicas com acentos. DONE, Select e Back ainda aparecem em inglês. Os vídeos pulados e a falta de partida jogável impedem avaliar vozes e diálogos nesta execução.

### Espera pela lista em 0x00269210

As duas execuções usaram o mesmo executável com `mirror`, `-CachedGraphics` e `RECOMP_XMV=skip`. O último caminho registrado foi `StartOakValeEast.tng`, depois de West e MemorialGarden. Os valores iniciais são as últimas amostras disponíveis antes desse caminho. Os finais são as últimas antes do watchdog. Os testes se sobrepuseram no tempo e não servem como comparação de desempenho.

| Execução | Watchdog | Apresentações finais | GET = PUT | Relatórios USB | Ordinal 277 | Ordinal 294 |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| oak06pt | 210 s | 344 | 00A09518 | 10.477 → 34.505 | 3.373.665 → 46.100.246 | 3.376.049 → 46.102.803 |
| oak07en | 170 s | 334 | 00A212FC | 12.215 → 26.912 | 3.329.466 → 32.549.103 | 3.332.000 → 32.550.498 |

Ambos terminaram com saída 3. Os ESP foram `0124ECC0` e `0124ECAC`. Nas duas pilhas, os slots GS `0124ED0C`, `0124ED04` e `0124ECF0` contêm `00269224`, `000738F6` e `0012C607`. O primeiro é o retorno da chamada a `sub_000738E0`, que percorre callbacks entre os ponteiros de `009A514C` e `009A5150`. O callback em `0012C5F0` chama `sub_0012C610`. Esta visita até três objetos, chama `sub_000487C0` e `sub_00048850` e depois chama `sub_000603F0`. Isso explica a frequência dos ordinais de seção crítica durante a espera.

O XBE e o C gerado em `src/recomp/gen/recomp_0101.c` e `recomp_0117.c` mostram a condição de saída. A chamada em `002691FB` insere um nó via `sub_002BE920`. No laço de `sub_002688E0` em `00269210`, considere `obj = MEM32(edi + 0xBC)` e `head = MEM32(obj + 0x14)`. A função `sub_002BE7D0` retorna verdadeiro enquanto `MEM32(head) != head`. Nesse caso o jogo executa os callbacks, chama o método virtual em `MEM32(MEM32(obj) + 4)` no endereço `0026922C` e volta ao teste. Com a lista vazia, segue para `00269231`.

### Troca de pilha do carregador no Windows

Em `oak08pt/err.log`, a linha 15270 registra `StartOakValeEast.tng`. A linha seguinte registra `[STACK] stack switch at 0x0004B44E to 0x000939E0: this host has no stack switch`. A mesma mensagem aparece em `controle02`, `oak06pt` e `oak07en`. Ela já estava nos logs anteriores e passou despercebida na primeira análise. O script `inspect-watchdog.py` agora inclui as linhas STACK e peek.

Na amostra do watchdog de 230 s, os slots de pilha `0124ED14` e `0124EDB4` apontavam para `1E3E5F58`. O campo +BC continha `0C4074E0`, com sentinela `0840D5D8` em +14. A tabela virtual instalada pelo construtor em `002BEFD4` é `0088E73C`. O valor de `0088E740` confirmou o método `000938B0` chamado em `0026922C`. Esses endereços de heap são específicos da execução.

1. O método `000938B0` passa pelo agendador `000939A0`, que chama `0004B490` para copiar a pilha da fibra e invocar `0004B440`.
2. Em `recomp_0014.c`, o código já reconhece a troca via `00990A8C` e chama `recomp_stack_switch_ret`. O snapshot do XRecomp seleciona uma implementação sem troca em Windows. O retorno C acaba voltando para o chamador anterior. O documento local `docs/technical/stack-switching.md` do XRecomp descreve esse caso específico de Fable.
3. Na pilha da fibra, `000939E0` deveria chamar o método virtual +10 em `00093A2F`. A tabela aponta para `002BF240`. Ambos os endereços estão no dispatcher gerado. Não forçar a saída do laço nem remover itens da fila.

`tools/windows/build-fibers.py` prepara uma cópia do módulo do runtime em `work/recomp/windows-mingw/nv2a-wait-01/win32_fibers.c`. A variante usa fibras Win32 e reaproveita o algoritmo de seleção por pilha salva, os quadros e o tratamento de exceções do snapshot. O destino é `fibers.exe`, separado do título de referência. O primeiro build foi bloqueado pelo Windows antes da compilação de C (evento 3077, `cc1.exe` ao carregar `libmpfr-6.dll`). A validação deve procurar a criação do contexto em `000939E0`, novos pedidos após East e a retomada de quadros. A ausência do aviso sozinha não comprova a correção.

### Teste de fibras Win32 e monitor D3D

O Clang portátil 22.1.8 compilou o módulo com `-femulated-tls` para acessar o mesmo `__emutls_v.g_cpu` dos objetos MinGW. A linkedição usa o driver GCC com a lista local `title-link.rsp`. As variantes preservam o título original e o código do snapshot. O build precisa dos objetos e das bibliotecas locais já compilados.

Em `oak09pt`, `fibers.exe` com `mirror` criou o primeiro contexto em `000939E0` logo após East. O log registrou pelo menos 64 contextos, leituras de áudio de Oakvale e `dream_sequence_comp.xmv`. A apresentação passou de 347 para 714 quadros. O watchdog de 210 segundos encontrou o retorno `000A207D` da chamada a `00855260`. O último quadro observado tinha fundo preto e o ícone de carregamento. No modo `mirror`, o runtime retorna antes de registrar o tratamento dos métodos por software em `recomp_d3d_service.c`.

Para repetir a variante com o monitor D3D em uma sessão PowerShell nova, use os comandos abaixo. A primeira linha recompila somente os dois módulos experimentais e refaz a linkedição. Para usar o binário pronto, comece na segunda linha.

```powershell
& .\work\toolchain\python\tools\python.exe .\tools\windows\build-fibers.py --d3d
$env:RECOMP_XMV = 'skip'
$env:RECOMP_D3D_DEVICE_PTR = '0x862288'
$env:RECOMP_D3D_FENCE = $null
$env:FABLE_DIAG_D3D_WATCH = '1'
$env:RECOMP_USB_PADS = '1'
$env:RECOMP_USB_TRACE = '1'
$env:RECOMP_USB_STATS = '1'
$env:RECOMP_INPUT_DIAG = '1'
$env:RECOMP_PAD_LIVE = 'pad.txt'
$env:RECOMP_FB_WINDOW = '1'
$env:RECOMP_FB_DUMP = 'frame'
$env:RECOMP_PB_REPORT_MS = '2000'
$variante = 'oak-pt-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
& .\tools\windows\Run-NativeTest.ps1 -Variant $variante -CachedGraphics -PtBr -Seconds 420 -Executable 'work/recomp/windows-mingw/nv2a-wait-01/fibers-d3d.exe'
```

Na pasta da execução, use `start:1200` e depois `a:450` conforme as telas. Em `oak10pt` o monitor confirmou o dispositivo `0085FDE0` e o semáforo `80006000`. Os primeiros relatórios mostram os métodos atendidos, incluindo callbacks do tipo 6. Para repetir o controle `oak09pt`, compile sem `--d3d`, selecione `fibers.exe`, defina `RECOMP_D3D_FENCE=mirror` e remova `FABLE_DIAG_D3D_WATCH`.

### Oakvale em jogo em oak10pt

O watchdog encerrou normalmente o teste de 285 s com saída 3. O último relatório contou 823 apresentações e 4.235 métodos por software atendidos, sem recusas nessa categoria. Ainda há métodos NV2A sem implementação. O rasterizador por CPU levou cerca de 250 a 290 ms por quadro em várias amostras na vila, com taxa total frequentemente entre 0,5 e 1 FPS. A execução coincidiu parcialmente com `oak09pt` durante o carregamento. Essas medições incluem o diagnóstico e não isolam o custo de cada componente.

As capturas estão em `work/evidencias/2026-12-15-oak10pt-N.png`. O quadro 62 mostra o salvamento automático. O arquivo `saves/UDATA/4d5300d1/12E2173E177B/AutoSave` tem 307.200 bytes. Os quadros 68 e 71 mostram a cena de abertura em 3D e a legenda PT-BR. Após `y:1800`, os quadros 78 e 81 mostram a rua e o tutorial. O primeiro `lup:5500` coincidiu com o tutorial. Após `a:1000` o HUD aparece no quadro 88. Com `lup:8000` o herói anda pela rua e chega à casa nos quadros 94 e 97. Com `rright:2800` a câmera gira no quadro 101. Não houve teste físico nessa partida.

Na limpeza das execuções `oak03` a `oak10pt`, foram removidas capturas intermediárias, prévias temporárias e saídas regeneráveis do compilador. Os quadros de referência, logs, saves, caches e executáveis foram preservados.

### Retomada do AutoSave e teste do driver

`oak11-resume` iniciou com uma cópia integral dos saves de `oak10pt`. Chegou ao título, mas o USB parou em um relatório. Em `oak12-resume`, mantive a configuração de entrada de `oak10pt`, desliguei o rastreamento NV2A e parti do cache de `ohci`. Copiei a pasta UDATA de `oak10pt` e os arquivos `graphics.big`, `xbox/textures.big` e `lang/English/text.big` para o cache da nova execução. O diretório `game` aponta para a cópia PT-BR de `oak10pt`.

O usuário deu START e comandou toda a partida com o controle físico, incluindo “Padrão - Continuar Jogo”, movimento e câmera. O teste também enviou comandos virtuais, o que impede isolar as duas fontes pelo log. O runtime abriu o AutoSave e voltou à cena inicial em 3D. A janela foi fechada com saída 0 e 716 apresentações. O WAV estéreo de 48 kHz gravado pelo runtime, `oakvale.wav`, tem sinal no menu, na cena e durante a exploração. A escuta das vozes e a sincronização ainda precisam ser verificadas.

Os quadros 68, 73, 77 e 81 estão reunidos em `work/evidencias/oak12-resume-cena-e-controle.png`. No quadro 73, triângulos claros cobrem parte da cena. No trecho com controle, os relatórios mostraram cerca de 0,4–1,2 FPS e 260–360 ms por quadro na rasterização por CPU. A captura de quadros e o rastreamento USB estavam ativos. Esses números servem como referência de diagnóstico.

O teste local `oak12-resume/probe-wgl.py` criou um contexto OpenGL 3.3 core na GeForce RTX 3060 Ti, driver 621.47. No snapshot, o backend OpenGL do executor NV2A não está vinculado ao build Windows. O apresentador D3D11 recebe apenas o quadro já rasterizado. O protótipo pode usar WGL para criar o contexto e reaproveitar o executor OpenGL, inicialmente com leitura do quadro para o apresentador existente. Compare a mesma área, os tempos de quadro e o artefato do quadro 73. [Especificação WGL](https://registry.khronos.org/OpenGL/extensions/ARB/WGL_ARB_create_context.txt)

### Protótipo WGL no Windows

`tools/windows/build-fibers.py --wgl` gera `fibers-wgl.exe` com o monitor D3D, o contexto Win32 de `nv2a_wgl.c` e o backend OpenGL do snapshot. O lançador força a leitura síncrona do framebuffer. Em oak14gl e oak16padC o driver compilou shaders em paralelo via KHR_parallel_shader_compile. Para testar em ambiente autorizado, use as variáveis do teste com fibras e D3D e os parâmetros `-Gpu -ResumeOakvale` com o executável WGL. A retomada copia a UDATA e o cache de texto e aponta para o diretório de dados PT-BR de `oak10pt`.

Em `oak13gl`, o Windows bloqueou a inicialização do executável (Integridade de Código, evento 3077, política `VerifiedAndReputableDesktop`). A sonda independente identificou as 101 funções OpenGL solicitadas na RTX 3060 Ti. Em `oak14gl`, uma nova tentativa com o Smart App Control ativo iniciou o mesmo binário. O SHA-256 `C18C1FF77C5488653324D5584A9058BD4FE3D3B15150F743F0386C38C60E669C` corresponde ao campo `SHA256 Flat Hash` do evento. A causa da mudança de decisão é desconhecida.

O script verifica instâncias ativas e encerra o processo do próprio teste em caso de erro. Com estatísticas USB e uma porta habilitadas, ele verifica após 40 segundos se as quatro amostras mais recentes ficaram em até um relatório.

O teste `oak14gl` usou as variáveis de ambiente do teste de fibras Win32 e monitor D3D. Para repeti-lo com o binário pronto, substitua a chamada final por

```powershell
& .\tools\windows\Run-NativeTest.ps1 -Variant $variante -ResumeOakvale -Gpu -Seconds 265 -Executable 'work/recomp/windows-mingw/nv2a-wait-01/fibers-wgl.exe'
```

Na RTX 3060 Ti com OpenGL 3.3, a entrada virtual autorizada selecionou Continuar Jogo e AutoSave. O jogo mostrou a cena legendada e o tutorial. Os quadros `work/evidencias/oak14gl-66.png`, `oak14gl-71.png` e `oak14gl-76.png` mostram o início do controle, a corrida e a mudança de câmera. Após `lup:4200`, os 13 relatórios até o fechamento registraram de 1,91 a 5,00 FPS, mediana de 3,42 FPS. A mediana do tempo de renderização informado foi 10,39 ms por quadro. A captura de quadros e o rastreamento USB estavam ativos. O teste terminou com saída 0. A execução seguinte, `oak15gl`, confirmou a segunda inicialização com GPU.

### Referência anterior

Em `controle02/err.log`, as linhas 3806 e 4353 mostram A e START antes da entrada virtual. O START virtual de 1.200 ms na tela de título abriu a criação de perfil. A confirmação com A de 250 ms gravou `saves/UDATA/4d5300d1/17BC17F1B373/Profile.bin` e iniciou o carregamento. Os quadros 163 e 192 estão em `work/evidencias/2026-12-15-controle02-00163.png` e `work/evidencias/2026-12-15-controle02-00192.png`.

O último grupo de arquivos solicitado inclui StartOakValeWest, StartOakvaleMemorialGarden e StartOakValeEast. Com a barra cheia, o contador permaneceu em 7.525 apresentações, GET e PUT em `0x009FE688`. A atividade USB continuou. Os ordinais 277 e 294 (entrada e saída de seção crítica) cresceram rapidamente, com retornos observados em `0x000487D0`, `0x00048849`, `0x00048913` e `0x005F3257`. A janela foi fechada antes do watchdog, com saída 0. Ainda falta identificar a condição de saída desse carregamento e confirmar Oakvale em jogo.
