# Retomada do Recomp Fable

**01/01/2027 — oak34guild encerrada, oak35items preparada**. Na oak34, Doug capturou a vareta visível, o painel de missão recomposto com ícones ainda fora da borda e o coração deslocado no refeitório. A borda avermelhada continua. Para 144 triângulos a oak32 teve 0/16 consultas visíveis. A oak34 teve uma inicial sem amostras e 19/19 positivas com a passagem de profundidade. A sessão durou 166,134 s a 27,00 FPS com 62 intervalos acima de 100 ms, 55 deles nos primeiros 600 flips. Entre flips 2806 e 3849 foram 30,01 FPS e máximo de 47,902 ms. Houve teste paralelo do Eden, portanto esta sessão não é referência isolada de desempenho.

O script local `tools/windows/audit-meshes.py` recebe o diretório de sessão e grava apenas metadados em mesh-audit.csv. Conferiu 2.583 entradas do tipo 1 no banco principal. O padrão parcial de primitivas produziu candidatos em 1.628 delas. Há 16 candidatos com 144 triângulos e 17 com 188. A caixa de chocolates contém um registro compatível com 188, sem prova de que o desenho da oak31 seja dela. Uma contagem não identifica um modelo.

Na oak35 o modo 4 preserva a passagem para os casos conhecidos. O modo 5 exige consulta assíncrona com zero amostras e repetição da geometria opaca antes do painel, com a mesma textura e estado compatível. A técnica não cobre todos os materiais, peças múltiplas ou painéis de um único quadro. Comparar os CSV de visibilidade e painel e verificar oclusão do mundo. A área esquerda inferior passou a incluir o saldo até x=260 na referência de 640 px. Testes visuais pendentes.

O [backend Xrecomp](https://github.com/MisterAlex95/Xrecomp/blob/main/docs/technical/gpu-backend.md) trata reutilização de superfícies. Para não apagar profundidade numa região retangular inteira com [glClear](https://wikis.khronos.org/opengl/GLAPI/glClear), mantivemos a passagem restrita à silhueta com [glDepthRange](https://wikis.khronos.org/opengl/GLAPI/glDepthRange). Investigar separadamente a cadeia de brilho.

**Eden P03**. Na repetição isolada com eden-cli 0.2.1 Vulkan o mesmo NRO passou em câmera, escala e teste esparso dos 768 MiB, limite informado de 3.285 MiB. O log da sessão gráfica anterior estava desatualizado. O teste não executa o jogo.

**01/01/2027 — Guilda e Eden**. A oak32 registrou 16 consultas de um lote de 144 triângulos nos quadros 5880 a 6105, todas com zero amostras. A vareta é uma hipótese. A oak34 testa a passagem de profundidade para 144 e 188 triângulos apenas após observar a mesma geometria antes do painel no quadro anterior, com filtros de material e textura. A identificação dos chocolates permanece em aberto. A tela de missão perdeu o alinhamento enquanto o inventário permaneceu em 4:3. A oak34 exige detecção dos dois grupos esquerdos da HUD no quadro anterior antes de mover peças para as bordas. Teste sintético aprovado. Confirmar em jogo. A borda colorida persiste em vários ambientes e cenas.

O Eden 0.2.1 registrou a abertura do NRO aos 16,577149 s. O arquivo termina aos 16,595861 s durante a montagem dos arquivos de sistema, sem marcador P02. O P03 repete o resumo por 4,8 s sem repetir as alocações. O teste de câmera e escala no Windows passou. Não há validação de memória no Eden. Executar o diagnóstico, fechar o emulador normalmente e consultar Resultado.cmd.

Referências conferidas em 01/01. O [fable-nx](https://github.com/ip-xc/fable-nx/commit/cdbf947efbe0361186e2586ca8f8039dc6cf3dce) passou a consultar a visibilidade do sol sem bloquear. O GL local já usa consultas diferidas. Comparar o resultado da oclusão antes de associá-lo à borda. O [ajuste de leitura da pele](https://github.com/ip-xc/fable-nx/commit/14d390ddbc72f4a635cab78cf1da973e28d97224) sincroniza a leitura pela CPU. Avaliar apenas leituras de superfícies específicas. O [Xrecomp](https://github.com/MisterAlex95/Xrecomp/compare/4bd6f68ae6d06335c56faedc036d9daad122fd28...53d1e699d361dcce6d6d04a6e08f83a341ac9317) mudou em 47 commits desde a revisão de 26/12, inclusive em NV2A e rastreamento de texturas. Nenhuma troca da base local.

**01/01/2027 · Guilda** · Na oak31, a ursinha teve 78 consultas com amostras visíveis de 1.573 a 32.822. Em outro instante, no quadro 9230, um lote de 188 triângulos teve uma consulta com zero amostras. Não há identificação segura dos chocolates. A sessão incluiu diálogos, vídeos pulados e entrada na Guilda, com 28,97 FPS em 435,415 s, p99 de produção de 59,53 ms e máximo de 3.030,34 ms. O registro da janela indica fechamento e o código de saída é desconhecido.

Relatos pendentes de confirmação na oak32 incluem retângulo cinza partido nas confirmações e borda vermelha fixa nos quatro lados na Guilda. A oak32 mantém as nove peças candidatas do painel na mesma transformação e registra em before-panel.csv a geometria opaca recente antes do preenchimento. Usar -SaveSource com a sessão anterior encerrada em uma variante nova para copiar UDATA e saves rápidos sem escrever na origem. Uma cópia para o teste da Guilda foi preparada e conferida por SHA-256. Para investigar a borda, comparar uma captura F8 do framebuffer com a imagem da janela no mesmo instante. O jogo grava a captura ao fechar pelo X.

**01/01/2027 · oak31map e oak32map** · Doug confirmou a exibição da ursinha na oak31 e apontou que o minimapa ficou muito para dentro. A oak32 mantém a passagem de profundidade do item. No canto superior direito, aceita molduras com margem transparente e separa por recorte os desenhos sem posição conhecida. O deslocamento depende de pelo menos três desenhos de interface no canto no quadro anterior. Verificar o conjunto em movimento, a troca para diálogo, a volta ao jogo e a ausência de cortes no tutorial. O teste sintético de camadas e o teste de apresentação D3D11 passaram. Aguardando validação visual da oak32. Não extrapolar a confirmação da ursinha para outros itens.

**Eden** · [P02](switch.md) gerado como diagnóstico de câmera e memória. Sem vídeo, áudio, menus ou campanha.

**29/12/2026 · oak31map pronta, aguardando teste** · A captura da oak30 mostrou o mapa à direita da moldura. A oak31 mantém as camadas do minimapa na posição da oak29 e preserva as outras três âncoras e o filtro da oak30. Conferir aros, bússola e pontos durante a rotação. A oak30 atingiu o limite de 600 s sem gravar item-samples.csv. O teste do ursinho continua pendente.

**29/12/2026** · [P01 executado no Eden, oak29hud medida e oak30edges preparada](oak28-p01.md). Abrir a versão atual por Recomp/testes/PC/Jogar.cmd. Preservar apenas um backup por plataforma. Não confundir a execução do diagnóstico com a inicialização do jogo no Switch.

**28/12/2026 · oak27wide encerrada** · Doug aprovou a imagem e a jogabilidade em 16:9. Texto esticado e ursinho invisível continuam em aberto. [Medições e plano do Switch](switch.md). Priorizar o primeiro NRO de diagnóstico e manter a [oak26depth em 4:3](tela-switch.md) como controle. Preservar o registro da oak27wide e usar outro nome para novas sessões.

[Meta do projeto e oito etapas](meta.md) · Etapa 1 em andamento. Preservar as referências e todos os saves. [oak25snapshot encerrada e oak26depth preparada](oak26.md). Combinar a próxima partida com Doug antes de abrir. Não é necessário usar F8.

Atualizado em 28 de dezembro de 2026. Abra o novo chat na mesma pasta do projeto para manter acesso aos dados e às ferramentas locais já preparados.

### Histórico do teste de shaders · 28/12/2026

O perfil `oak23catalog` está preparado com `-ShaderCatalog oak-v1` e `work/recomp/windows-mingw/oak-catalog/fibers-catalog.exe`. Combinar a partida com Doug. [Resultados fora do jogo e método](shaders.md). Manter oak21gl separado para investigar o relatório periódico. A etapa 1 continua aberta.

### Resultado de oak22buffer · 28/12/2026

Saída 0. Flips 677 a 5563, 163,589 s, 29,87 FPS, p99 de 43,77 ms e máximo de 170,05 ms. Três intervalos acima de 100 ms na produção e sete no retorno da janela. Os oito intervalos após múltiplos de 600 ficaram entre 85,68 e 109,15 ms, com mediana de 89,95 ms. A escrita agrupada não eliminou esse padrão. Repetir com oak21gl antes de atribuir causa.

Até o quadro 5400 foram 112 programas recuperados e três compilados, sem espera ou lote omitido reportado. A pasta terminou com 118 binários. A união das chaves dos caches de oak20kernel e oak22buffer contém 123 programas distintos, dos quais 116 em comum. Essa união é uma contagem, não um cache instalado. Ver [estratégia e inventário](shaders.md) e [issue 11](https://github.com/dgpalmeida/recomp-fable/issues/11).

### Histórico da preparação de oak22buffer

A variante usa os objetos de oak20kernel, inclusive o relatório de 600 quadros, e acrescenta apenas buffered-stderr.o. O módulo agrupa escritas em stderr redirecionado em um buffer de 32 KiB e solicita descarga a cada 100 ms. O fechamento pela janela continua fazendo descarga explícita. Em encerramento abrupto os últimos registros podem se perder. Os marcadores de timeline.tsv são aproximados. Os horários de frames.csv são medidos diretamente no jogo.

Teste local com 24 mensagens alternando dois tamanhos, redirecionamento pelo PowerShell e fflush por mensagem. Medianas de escrita com Clang de 46,21 para 0,085 ms e com GCC de 46,29 para 0,084 ms. Conteúdo idêntico em ambos. Teste concorrente com quatro threads preservou 2.002 linhas únicas e permitiu leitura durante a execução. Resultados em work/recomp/windows-mingw/io-bench. Os tempos medem somente o custo de log.

Comparar com oak20kernel nos dois recortes. Conferir o USB, o áudio, a impressão dos relatórios e os intervalos após cada múltiplo de 600. Fechar pelo X para salvar a coleta.

```powershell
$b = 'work/recomp/windows-mingw'
& ./tools/windows/Run-NativeTest.ps1 -Variant oak22buffer -Executable "$b/oak-buffered/fibers-buffered.exe" -BufferedLog -Timeline -Seconds 600
& ./work/toolchain/python/tools/python.exe tools/windows/summarize-run.py "$b/nv2a-wait-01/oak22buffer" --oakvale
& ./work/toolchain/python/tools/python.exe tools/windows/summarize-run.py "$b/nv2a-wait-01/oak22buffer" --oakvale-full
```

### Resultado de oak20kernel e próximo teste · 28/12/2026

Saída normal com controle, D3D11 e VSync. Doug relatou algumas quedas pequenas e avaliou o restante como excelente. Ver [comparação de 54 s](meta.md). No trecho estendido dos flips 794 a 5932 houve 29,81 FPS médios em 172,344 s, p99 de 46,81 ms e oito intervalos acima de 100 ms na produção. A janela teve 16 retornos acima de 100 ms. O padrão anterior de pausas a cada dois segundos diminuiu. Preservar frames.csv, timeline.tsv, summary-oakvale.txt, summary-extended.txt e comparison.txt.

Os oito intervalos imediatamente após os flips 1200, 1800, 2400, 3000, 3600, 4200, 4800 e 5400 duraram entre 89,02 e 102,97 ms. A cada 600 quadros o renderizador imprime estatísticas. A variante oak21gl restringe a impressão detalhada ao modo verbose, preservando os contadores, o aquecimento dos shaders e os avisos de erro. O efeito ainda precisa ser medido.

```powershell
$b = 'work/recomp/windows-mingw'
& ./tools/windows/Run-NativeTest.ps1 -Variant oak21gl -Executable "$b/oak-quiet-gl/fibers-quiet-gl.exe" -QuietGL -Timeline -Seconds 600
& ./work/toolchain/python/tools/python.exe tools/windows/summarize-run.py "$b/nv2a-wait-01/oak21gl" --oakvale
& ./work/toolchain/python/tools/python.exe tools/windows/summarize-run.py "$b/nv2a-wait-01/oak21gl" --oakvale-full
```

O segundo recorte vai até o fim do registro. Comparar o intervalo entre cada múltiplo de 600 e o quadro seguinte, mesmo sem impressão de estatísticas. Em oak20kernel, a mediana desses oito intervalos foi 96,51 ms e a dos demais foi 33,31 ms. Quatro das oito pausas acima de 100 ms ocorreram fora desses pontos. Analisar as duas contagens separadamente. Se o teste incluir retorno ao menu ou outra área, limitar manualmente o trecho.

### Histórico da preparação · oak20kernel

O launcher desliga a verificação de USB depois de quatro amostras válidas, então a leitura do log não explica o ciclo persistente. Em oak19quietB houve 166 resumos do kernel na sessão inteira, 116 com diferença de até dez chamadas em relação ao anterior. Em kernel_bridge.c o horário compartilhado só é atualizado depois da impressão, das estatísticas de espera e de fflush. Várias threads podem entrar no mesmo período. Hipótese ainda sem confirmação em jogo.

tools/windows/build-quiet-kernel.py reaproveita oak-smooth e recompila apenas kernel_bridge.c sem esse bloco periódico. A versão de referência permanece separada. oak20kernel está preparada com PT-BR, 115 shaders e env.txt igual ao de oak19quietB. Fechar pela janela e comparar cerca de 54 s no mesmo percurso. Selecionar os flips de exploração pela partida real, sem incluir menus no comparativo.

Para medir a recorrência, o analisador agrupa os horários de início das pausas acima de 100 ms pela posição dentro de um ciclo de dois segundos. Em oak19quietB, 16 de 19 pausas do jogo e 23 de 28 na janela começaram dentro de uma faixa de 200 ms do ciclo. A faixa é escolhida pela maior concentração. Interpretar junto com o número de pausas por minuto e os tempos de quadro. A concentração sozinha não identifica a causa e pode cair com a deriva do período.

```powershell
$b = 'work/recomp/windows-mingw'
& ./tools/windows/Run-NativeTest.ps1 -Variant oak20kernel -Executable "$b/oak-quiet-kernel/fibers-quiet-kernel.exe" -QuietKernel -Timeline -Seconds 600
& ./work/toolchain/python/tools/python.exe tools/windows/summarize-run.py "$b/nv2a-wait-01/oak20kernel" --oakvale
```

O launcher com `-Timeline` lê só os novos registros a cada 250 ms. O analisador com `--oakvale` espera uma referência a Oakvale.wma seguida da confirmação de ritmo fixo a 30 FPS. Começa 2,2 s após essa confirmação e usa até 54 s. A hora é a da leitura do log. Conferir se o trecho corresponde à exploração, sem menus. Se faltar marcador ou a rota for diferente, usar `--frames-only --from-flip N --to-flip M` com os limites observados.

### Idiomas e texturas

Escopo solicitado de idiomas limitado a PT-BR e inglês. Preservar o banco inglês original. A tradução atual usa o caminho English em duas cópias, text.biz e text.big do cache. Tratar a seleção por perfil e manter as duas cópias coerentes.

Proposta futura, ainda sem carregador de texturas. Prototipar no PC uma substituição externa por conteúdo, formato, dimensões e paleta quando houver. Manter a identificação comum às plataformas separada de tex_upload do OpenGL. Não usar endereços de memória nem depender da função de hash interna ser estável. Começar com superfícies 2D estáticas, preservar transparência e mipmaps, ignorar alvos de renderização. Carregar fora do caminho de desenho com orçamento de memória e usar o original enquanto faltar a substituição. Usar os mesmos IDs e pacotes de resolução distintos para PC e Switch. No console validar leitura do cartão, memória e formatos no hardware. Referências de implementação [PPSSPP](https://github.com/hrydgard/ppsspp-site/blob/main/docs/reference/texture-replacement.md) e [PCSX2](https://github.com/PCSX2/pcsx2/blob/master/pcsx2/GS/Renderers/HW/GSTextureReplacements.cpp).

### Referência jogável no Windows · oak19quietB · 26/12/2026

Doug considerou o trecho de Oakvale jogável, com percepção de 24 a 30 FPS na maior parte do tempo e algumas travadas rápidas. Usar esta sessão como referência de fluidez para os próximos testes. A avaliação cobre apenas o trecho jogado no Windows. Executável verificado contra prepared.json em 26/12, SHA-256 `e6c1b27ceb0e52aec551178151bed36a99e4a96de988d8ae0cbf5209f05e5d10`.

Na primeira tentativa oak19quiet o USB completou só um relatório. Doug confirmou que controle e teclado não responderam. O launcher encerrou a tentativa. A repetição oak19quietB com o mesmo perfil chegou a 18.602 relatórios USB e fechou pela janela com saída 0. Os dois diretórios já foram usados.

Única diferença em env.txt frente a oak18smooth foi RECOMP_PB_REPORT_MS. No recorte de oak19quietB dos flips 800 a 2341 (início cerca de 2,2 s após a mensagem de estabilização a 30 FPS), 53,902 s, média 28,59 FPS, p99 111,90 ms, máximo 235,04 ms, 19 intervalos acima de 100 ms e nenhum acima de 250 ms. A janela registrou 28 intervalos de retorno acima de 100 ms e nenhum acima de 250 ms. Confirmação no recorte 1200 a 2341 com 28,58 FPS. Ver frames-800.txt, frames-1200.txt e timeline.tsv no diretório da sessão. Percursos não sincronizados.

Usar -Smooth -QuietReports com nome novo. Os picos longos sumiram nesse trecho, mas ainda há pausas menores próximas de múltiplos de dois segundos. O maior intervalo terminou no flip 1801 logo após o relatório GPUGL 1800. Sem causalidade demonstrada para as pausas residuais.

### Resultado de oak18smooth e comparação preparada · oak19quiet

Doug sentiu alguns segundos estáveis em torno de 24 FPS seguidos por uma trava repetitiva. Saída 0 com D3D11 e VSync. Entre os flips 2018 e 3176 após o carregamento, foram 58,610 s a 19,76 FPS médios. Mediana de 33,40 ms, p99 de 609,01 ms. Dos 31 intervalos acima de 250 ms, 29 vieram imediatamente após relatórios de GPU. Todos os 29 relatórios com próximo flip tiveram intervalo de 529,90 a 731,11 ms. Somam 17,443 s incluindo tempo normal de quadro. A pausa já existe na produção. Cada relatório completo incluiu 64 linhas TEXUSE. O executor chama nv2a_pb_scan_report antes de atualizar DMA GET em xbox_memory_layout.c. Ainda falta confirmar a causalidade.

Em oak18smooth ficaram frames.csv, err.log, timeline.tsv (horário de observação aproximado), hitches.csv e frames-2018.txt. A variante oak19quiet foi preparada com os mesmos arquivos de origem, executável e parâmetros, alterando somente RECOMP_PB_REPORT_MS de 2000 para 2147483647. Zero seria limitado a 100 ms. Iniciar na próxima partida e fechar pela janela antes dos 600 s. Comparar trechos equivalentes após o carregamento, sem assumir o mesmo número de flip inicial.

```powershell
$b = 'work/recomp/windows-mingw'
& ./tools/windows/Run-NativeTest.ps1 -Variant oak19quiet -Executable "$b/oak-smooth/fibers-smooth.exe" -Smooth -QuietReports -Seconds 600
& ./work/toolchain/python/tools/python.exe tools/windows/summarize-run.py "$b/nv2a-wait-01/oak19quiet" --frames-only
```

### Histórico da preparação · oak18smooth

Doug relatou travadas fortes e áudio satisfatório. Nos 102 s de exploração a espera máxima de IRQ de VBlank chegou a 286,69 ms. Esse valor não mede a duração de um quadro. Até o quadro 3000 houve 106 programas de shader recuperados e quatro compilados, sem correlação temporal demonstrada com as travadas.

Variante Windows preparada, ainda sem partida real. Reutiliza os objetos O2, save de oak10pt, PT-BR v2 e 115 binários de shader de oak17o2. Mantém áudio e limitador. A janela espera um evento de publicação, mensagens ou 50 ms para redesenhar em pausa. Solicita D3D11 com VSync e mantém a alternativa GDI. A leitura assíncrona por PBO pode adicionar um quadro de latência. Referência [Khronos](https://wikis.khronos.org/opengl/Pixel_Buffer_Objects).

Comando histórico da variante já utilizada, que não deve ser reutilizada.

```powershell
$b = 'work/recomp/windows-mingw'
& ./tools/windows/Run-NativeTest.ps1 -Variant oak18smooth -Executable "$b/oak-smooth/fibers-smooth.exe" -Smooth
```

Fechar pela janela para gravar frames.csv. Verificar D3D11 no err.log. Executar tools/windows/summarize-run.py na pasta do teste com --from-flip e --to-flip definidos pela exploração observada. O CSV acompanha o flip, a cópia pela janela e o retorno da apresentação, sem medir a exibição no monitor. No modo assíncrono o flip pode entregar pixels anteriores. O teste sintético detectou a pausa inserida no quinto flip e a substituição de um quadro pendente. Comparar p95, p99 e pausas acima de 100 ms na mesma rota. Para isolar a leitura da GPU repetir com outra variante e -Smooth -SyncReadback. Para reconstruir, executar tools/windows/build-smooth.py após a build O2, preservando os objetos usados por optimized.rsp.

#### Comparação com outros projetos

- [Conker](https://github.com/Txukie/xboxrecomp-conker/blob/main/docs/technical/porting.md) adiou a leitura da GPU por um quadro e mediu o custo de esperas, cópias e hashes separadamente. É o caso mais próximo. O backend deles é Vulkan. Os tempos medidos lá não se transferem para WGL.
- [Unleashed Recompiled](https://github.com/hedge-dev/UnleashedRecomp#asynchronous-shader-compilation) prepara pipelines no carregamento de recursos e no início. [Dolphin](https://github.com/dolphin-emu/dolphin/blob/master/Source/Core/VideoCommon/ShaderCache.h) prioriza as compilações sob demanda. Em oak17o2 o relatório de compilação registrou quatro programas, zero lotes ignorados e 0,0 ms de espera. Reavaliar ao mudar de área.
- [xemu](https://github.com/xemu-project/xemu/blob/master/hw/xbox/nv2a/pgraph/vk/texture.c) rastreia regiões de memória alteradas. Em Fable os relatórios 2400 e 3000 indicaram 5320 e 4515 KB por quadro de texturas verificadas. Medir o tempo antes de substituir a verificação. Ignorar escritas da CPU pode deixar texturas desatualizadas.
- [PCSX2](https://github.com/PCSX2/pcsx2/blob/master/pcsx2-qt/Settings/EmulationSettingsWidget.cpp) documenta o custo de latência da fila. [DXGI](https://learn.microsoft.com/pt-br/windows/uwp/gaming/reduce-latency-with-dxgi-1-3-swap-chains) oferece espera pela disponibilidade de apresentação. O evento de oak18smooth sinaliza publicação pelo produtor, não a disponibilidade do DXGI.

Nos dez relatórios IRQ da exploração de oak17o2, os picos ultrapassaram 100 ms em dez para VBlank, nove para APU e três para OHCI. Os máximos de uma janela podem ocorrer em momentos diferentes. Se a janela acompanhar os flips e persistirem travadas, medir por quadro os atrasos de atendimento de interrupções, o tempo real do limitador e as esperas do executor antes de alterar áudio ou USB.

### Resultado da build otimizada · oak17o2

Em 26/12, o usuário jogou com o controle físico e fechou a janela normalmente (saída 0). A tela de carregamento, as falas do pai, inclusive a última com marca interna, e o tutorial apareceram em PT-BR. O tutorial mostrou os ícones de botão corretamente, mas ainda tem texto a revisar. Não foi possível verificar a fala da Rosie nem a sincronização das vozes. O hash do banco em cache continuou igual ao da revisão v2 após a partida.

| Amostra em Oakvale | Tempo aproximado | Mediana de FPS | Mín. a máx. dos relatórios | Relatórios abaixo de 1 FPS | Avisos de espera IRQ |
| --- | ---: | ---: | ---: | ---: | ---: |
| oak16padC · 853–1094 | 73 s | 2,41 | 0–8,43 | 8/35 | 12 |
| oak17o2 · 1549–2958 | 74 s | 19,35 | 15,76–21,34 | 0/37 | 0 |
| oak17o2 · 1549–3519 | 102 s | 19,84 | 15,76–21,34 | 0/51 | 0 |

A última linha inclui a segunda. Início escolhido pela observação de corrida com HUD após o tutorial. São taxas agregadas em janelas de cerca de dois segundos. O ganho observado de 8,03 vezes em trechos de duração semelhante não isola compilador, otimização, cache, tradução ou percurso.

No trecho de 102 s, o backend teve mediana de 9,21 ms nas médias por relatório. O limitador programou 35,07 s de espera em 1.803 chamadas, com meta de 30 FPS em 49 relatórios e 25 FPS em dois. Há 12 faltas de amostras em nove janelas de áudio, com intervalo máximo de 133,6 ms. Essas janelas podem cruzar os limites da medição. O próximo experimento proposto é comparar o agendamento de quadros mantendo a mesma build, rota, estado de cache e apresentação síncrona. Monitorar a velocidade da simulação e o áudio. Não interpretar a espera programada como ganho disponível garantido.

Para reproduzir a análise sem abrir o jogo, execute na raiz.

```powershell
$runs = 'work/recomp/windows-mingw/nv2a-wait-01'
& ./work/toolchain/python/tools/python.exe tools/windows/summarize-run.py "$runs/oak17o2" --from-flip 1549 --to-flip 2958
& ./work/toolchain/python/tools/python.exe tools/windows/summarize-run.py "$runs/oak17o2" --from-flip 1549 --to-flip 3519
```

O lançador usa 300 s por padrão, entrada física, XMV pulado, WGL síncrono, monitor D3D, cache de shaders e a revisão PT-BR de [localização](pt-br.md). A janela de teste tem cópia do AutoSave e dos dados. Se a execução já tiver log, escolha um identificador novo para preservar o anterior.

O build em `work/recomp/windows-mingw/oak-o2/` foi criado com `work/toolchain/python/tools/python.exe tools/windows/build-optimized.py --jobs 9`. São 393 módulos numerados e o despacho compilados com Clang 22.1.8 em O2, TLS emulado, sem aliasing estrito e com aritmética inteira com sinal em wrap. Reutiliza os objetos WGL e o runtime do executável de controle. Os 40.074 símbolos globais sub_XXXXXXXX conferem. SHA-256 do EXE otimizado `f3f826b3dc98f6bc90faa8673f46703cbb83010c7d222c95550c3121e2e1b7e3`.

O cache inicial incluiu 111 binários de programas OpenGL e programs.list de oak16padC. Até o último relatório de shaders (quadro 3000), o backend reutilizou 106 programas e compilou quatro em paralelo, sem espera nem lotes descartados por compilação. O diretório terminou com 115 binários. Para repetir esta configuração em outra partida, usar uma variante nova com `-ReviewedOakvale` e `-Executable 'work/recomp/windows-mingw/oak-o2/fibers-wgl-o2.exe'`.

### Diagnóstico de desempenho

Para reproduzir a análise da exploração a partir da raiz, execute

```powershell
& .\work\toolchain\python\tools\python.exe .\tools\windows\summarize-run.py .\work\recomp\windows-mingw\nv2a-wait-01\oak14gl --after lup:4200
```

Os 13 relatórios após o comando tiveram mediana de 3,42 FPS (292,40 ms por quadro nessa taxa), com mediana de 10,39 ms no backend e zero tempo de sono registrado pelo limitador. Em 48 intervalos do kernel (26.287 ms), todas as threads do Xbox ficaram simultaneamente em espera por cerca de 28,85% do tempo, ponderado pela duração. Os intervalos podem atravessar o início do comando. As métricas podem se sobrepor e não isolam a causa. O teste seguinte, `oak15gl`, atingiu o watchdog de 45 s (saída 3) sem o comando de exploração.

Em `oak16padC`, o usuário entrou em Oakvale com controle físico, sem entrada virtual, captura BMP ou USB_TRACE. Saída normal pelo fechamento da janela (0). A criação de junction foi negada e o script copiou os dados PT-BR em pasta isolada. Para analisar cerca de 73 s entre os avisos do usuário, troque `oak14gl --after lup:4200` por `oak16padC --from-flip 853 --to-flip 1094`. Foram 35 relatórios, mediana de 2,41 FPS (0 a 8,43), 34 médias de backend com mediana de 12,70 ms e 29,39% de tempo com todas as threads em espera. Houve um intervalo sem novos quadros no contador 937. As rotas e durações diferem. A lentidão persiste sem captura.

Consulte a [auditoria de desempenho](auditoria-2026-12-26.md). Os objetos otimizados já foram gerados em pasta separada. A análise por thread e o detalhamento das esperas NV2A continuam pendentes. Os dados duplicados de quatro execuções foram removidos. A cópia PT-BR de referência permanece em `oak10pt/game`.

## Oakvale em jogo no Windows

Leia este arquivo e `INSTALACOES-LOCAIS.md`. A referência é `work/recomp/windows-mingw/nv2a-wait-01/oak10pt/`, com `env.txt`, `pad.txt`, `err.log` e saves locais. O executável `fibers-d3d.exe` na pasta acima chegou a Oakvale com legenda PT-BR, tutorial, HUD, movimento e câmera. O runtime usou fibras Win32 e o monitor D3D, sem `mirror`. A XISO validada permaneceu intacta.

1. Siga o [teste de fibras Win32 e monitor D3D](fluxo-recomp.md#teste-de-fibras-win32-e-monitor-d3d). Preserve os caches de `ohci` e `controle02` e o AutoSave de `oak10pt`. Use `-PtBr` para testar a tradução em uma cópia isolada.
2. Aguarde “Press START” ou “Aperte START”. Acrescente `start:1200` em uma linha de `pad.txt` na pasta da nova execução. Quando aparecer o perfil Default ou Padrão com DONE selecionado, acrescente `a:450`. Use ASCII. A confirmação cria um perfil nos saves de teste e inicia o carregamento.
3. Em `oak12-resume`, o usuário comandou a partida com o controle físico desde o START. Também houve comandos virtuais. Use uma única instância e encerre qualquer teste com falha antes de repetir. Combine a origem dos comandos com o usuário. Ainda faltam a verificação auditiva de vozes e a reprodução completa dos vídeos.
4. O [protótipo WGL](fluxo-recomp.md#protótipo-wgl-no-windows) chegou à vila em `oak14gl`. Use `fibers-wgl.exe` com `-ResumeOakvale -Gpu`. O Smart App Control permitiu duas aberturas após o bloqueio inicial. A mediana na exploração foi de 3,42 FPS. O próximo diagnóstico é medir o tempo gasto em lógica, submissão de comandos e esperas por quadro.

## Objetivo e ponto de partida

Portar *Fable: The Lost Chapters* de 2005, do Xbox original, para Switch 1, com interface e legendas em PT-BR e vozes do disco. A base é o Jogo 4, Europa En/Fr, revisão `MS20902E`, Title ID `4D5300D1`. O `default.xbe` validado tem SHA-256 `631de20a7a2a52556a9e25bafc460c6583380ce87bde65f00082edb4c8010358`. O XRecomp está fixado em `c34529a56a6ebc0fae2ab7c5d7122e1a30b77918`.

| Item | Caminho a partir da raiz |
| --- | --- |
| Disco de referência e dados extraídos | `work/xemu/jogo4/Fable-Europe.xiso.iso` e `work/xemu/jogo4/Fable-Europe-data/` |
| XISO PT-BR aprovada para continuar os testes no xemu | `work/xemu/jogo4/Fable-Europe-ptbr-layout.xiso.iso`, com `ptbr-layout.toml` ao lado |
| Banco PT-BR candidato | `work/xemu/jogo4/ptbr-gamevicio-overlay/Data/lang/English/text.biz` |
| Processo de importação e imagem | `tools/Prepare-SubtitleTest.py` |
| Executável nativo com Oakvale | `work/recomp/windows-mingw/nv2a-wait-01/fibers-d3d.exe` |
| Geração C e build de Windows | `work/recomp/codegen-fable-eu.log` e `tools/windows/build-title.py` |
| Diagnóstico nativo que alcançou a espera gráfica | `work/recomp/windows-mingw/fable-native-video-error.log` |
| Evidência do diálogo bilíngue no xemu | `work/evidencias/2026-12-13-xemu-oakvale-rosie.png` |
| Evidências da cena e da movimentação no Windows | `work/evidencias/2026-12-15-oak10pt-71.png` e `work/evidencias/2026-12-15-oak10pt-94.png` |
| Versões, caminhos e comandos locais | `INSTALACOES-LOCAIS.md`, ignorado pelo Git |

## Resultados e próximos testes

1. **Windows nativo.** O build de 768 MiB com fibras chegou à vila. A exploração ficou em torno de 0,5 a 1 FPS em vários intervalos com o rasterizador por CPU e diagnóstico ativo. A e START físicos foram lidos em teste anterior. Em `oak10pt`, a entrada foi virtual.
2. **PT-BR no xemu.** O banco de 8.607 entradas exibiu narração com acentos, diálogo inicial em Oakvale e comandos em português. Há 770 entradas pendentes de revisão, das quais 686 têm marcas posicionais, 69 têm texto-fonte distinto no Xbox e 15 têm marcadores diferentes. A fala da Rosie `TEXT_QST_048_TEDDYGIRL_LOST_TEDDY_10` é o primeiro caso a corrigir. A tradução existe no banco de PC, mas a entrada do Xbox tem uma marca que precisa ser remapeada. Use-a para validar posição, acentos, quebra de linha e vínculo de voz antes de aplicar a mudança em lote. A XISO remontada com nome `Fable-Europe-ptbr-gamevicio.xiso.iso` falhou com erro de leitura. A variante `-ptbr-layout` passou desse ponto e é a imagem a usar.
3. **Switch 1.** Comece o `.nro` após o marco de Oakvale no build nativo. Use o Eden para verificar a abertura e o console para aferir áudio, controles e desempenho. [Fluxo e referências](fluxo-recomp.md)

## Preferências do projeto

- Pedir autorização antes de instalar qualquer ferramenta. Consultar `INSTALACOES-LOCAIS.md` e registrar ali novas instalações com versão, origem e caminho. Reaproveitar a toolchain portátil já disponível.
- Guardar arquivos no projeto ou na pasta imediatamente acima, com cada extração junto ao pacote de origem. O xemu fica em `../Xemu/`. Os dados de teste, evidências, imagens, logs e binários ficam sob `work/`, ignorado pelo Git.
- Manter os arquivos do jogo, o banco de tradução, os binários gerados e a captura fora do Git.
