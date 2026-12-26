# Fable TLC em Oakvale | Auditoria de 26/12/2026

**Decisão recomendada** — preparar uma variante otimizada dos módulos C do jogo e manter o executável atual como controle. Medir as interrupções e os intervalos entre quadros desde a primeira comparação. Manter a GPU, o monitor D3D e a sincronização iguais nessa rodada. O maior sinal de trabalho evitável está no código gerado para CPU. A origem das pausas ainda precisa de medição dinâmica.

Esta análise usou registros existentes e compilação isolada de seis módulos, sem abrir Fable. O alvo é o Xbox original, edição MS20902E do Jogo 4, com dados PT-BR. O GitHub de [recomp-fable](https://github.com/dgpalmeida/recomp-fable/tree/f8e1a796f70a1159cec0c1e9c32ad186fc6ac04d) termina em `f8e1a79`. A análise inclui o commit local `e302ba9`, as alterações ainda sem commit e os artefatos ignorados pelo Git.

## 1. O que está lento

| Medida | oak14gl · entrada virtual | oak16padC · controle físico |
| --- | ---: | ---: |
| Recorte | após lup:4200 | flips 853 a 1094 |
| Tempo coberto pelos relatórios do kernel | 26,29 s | 73,05 s |
| Mediana dos relatórios de FPS | 3,42 | 2,41 |
| Relatórios abaixo de 1 FPS | 0 de 13 | 8 de 35 |
| Mediana das médias do backend | 10,39 ms | 12,70 ms |
| Todas as threads do Xbox simultaneamente em espera | 28,85% | 29,39% |
| Avisos de espera de interrupção | 0 | 12 |
| Picos de espera de VBlank / áudio / USB em ms | 172 / 361 / 80 | 507 / 569 / 575 |
| Faltas de amostras de áudio | 1 em 2 janelas | 10 em 5 janelas |

Os percursos, os tempos de coleta, a entrada e os diagnósticos diferem. A segunda execução demonstra que as pausas persistem sem BMP e sem USB_TRACE. A comparação não mede o custo individual dessas opções. Os limites de cada janela de áudio, interrupções e kernel podem cruzar as bordas do recorte. O log mede falta de amostras, sem avaliação auditiva das vozes.

**O trecho mais útil para localizar a demora** está entre os contadores 978 e 983. Quatro relatórios seguidos ficaram abaixo de 1 FPS, mediana de 0,84 FPS. O backend registrou mediana de 16,60 ms e o limitador dormiu zero. A janela de leituras registrada ali teve máximo de 1,5 ms por leitura. Entre 1010 e 1075, a mediana voltou a 6,42 FPS. Procurar diferenças de carga e bloqueios entre esses dois trechos.

O temporizador de `src/kernel/nv2a_pb_exec.c` inclui trabalho de apresentação e resolução de visibilidade. Não mede a duração inteira do quadro nem isola o tempo da GPU. O percentual de espera conjunta também não mede a utilização de um núcleo. Subtrair essas métricas produziria uma estimativa enganosa.

## 2. A compilação merece a primeira mudança

`tools/windows/build-title.py` fixa `--opt 0`. O driver desktop do XRecomp usa 2 por padrão e o manifesto local não sobrescreve a otimização. O runtime em `build-with-specs/build.ninja` usa `-O3`. O Clang em `build-fibers.py` aplica `-O2` só aos módulos adicionais. Ele reutiliza os objetos de `title-link.rsp`. Recompilar apenas as fibras e o WGL deixa o código do jogo como estava.

Foram examinados os 393 objetos numerados ligados ao título. Somam 237.801.504 bytes nas seções de código e 1.486.609 referências de relocação para `__emutls_get_address`. Esse auxiliar encontra o estado por thread usado pelos registradores do Xbox. É uma contagem estática, sem frequência de execução. O pacote de geração registra 40.048 funções, três stubs sem resolução, 20 entradas não implementadas e uma decodificação suspeita. O log de exploração não mostra que esses stubs expliquem a lentidão.

### Comparação isolada sem executar o jogo

Escolhi arquivos por endereços de fibras, esperas e seções críticas observados nos registros. Recompilei os mesmos fontes com o Clang portátil 22.1.8, destino x86_64-w64-windows-gnu, TLS emulado, `-fwrapv` e `-fno-strict-aliasing` nas duas variantes. Só mudou o nível de otimização entre as duas colunas Clang. A coluna original usa GCC, portanto a diferença para o original também inclui a troca de compilador.

| Módulo e ponto associado | Original · refs. TLS | Clang O0 | Clang O2 |
| --- | ---: | ---: | ---: |
| 0014 · troca de pilha 0004B44E | 2.699 | 15.561 | 160 |
| 0023 · 0007E3B8 | 5.516 | 32.629 | 237 |
| 0062 · 00190A7B | 4.324 | 27.547 | 107 |
| 0078 · 001EB653 | 4.783 | 22.518 | 120 |
| 0265 · 005F3257 | 5.033 | 23.960 | 315 |
| 0387 · espera de GPU 008556FA | 3.242 | 19.536 | 110 |
| **Total de referências** | **25.597** | **141.751** | **1.049** |
| **Bytes de código** | **3.447.600** | **6.788.770** | **1.380.777** |

O total de referências do objeto original 0014 foi confirmado também com `objdump -r -j .text`. O roteiro local para reproduzir a medição é `work/evidencias/2026-12-26-audit-coff.py`, executado a partir da raiz com o Python portátil. Ele depende da ordem atual de `title-link.rsp`. As amostras foram descartadas após a contagem. Não há previsão confiável de ganho de FPS a partir de bytes e relocações.

**Implementação proposta** — compilar os 393 módulos e o despacho em diretório próprio, usando os mesmos cabeçalhos, ABI, macros, mapa de 768 MiB e bibliotecas. Preferir GCC 15.3 se estiver operacional. Há histórico de bloqueio do compilador. O Clang já compilou os seis módulos com TLS emulado. Se for usado, registrar que o compilador também mudou. Manter `-femulated-tls` no Clang para compartilhar `g_cpu` com o GCC. Evitar fast-math e LTO na primeira comparação. Validar os símbolos, a ordem dos objetos e os hashes antes da linkedição. Gravar um novo arquivo de resposta, mapa de símbolos e executável. Não sobrescrever `title-link.rsp`, `fibers-wgl.exe` nem os objetos de referência.

## 3. Onde as interrupções ficaram presas

Em `oak16padC`, houve 12 avisos de espera. Cinco não trazem endereço de retorno. Seis são compatíveis com `ohci_isr_call` e um com `kernel_call_isr`. A associação foi feita cruzando `nm -n`, `objdump -d` e os retornos após chamadas de `xbox_IrqlEnterInterrupt`. Os pares de endereços abaixo produzem o mesmo deslocamento de relocação do executável. O endereço absoluto muda entre processos.

| Retorno no log | Retorno na imagem local | Rotina |
| --- | --- | --- |
| 00007FF7A27ED37D | 14E38D37D | ohci_isr_call |
| 00007FF7A275CAE6 | 14E2FCAE6 | kernel_call_isr |

O valor `DEADBEEF` é colocado na pilha deliberadamente por `src/usb/ohci.c`. A presença dele nesse aviso não caracteriza falha de memória. O aviso indica que uma interrupção ficou pendente enquanto outra rotina mantinha o controle. Pode haver demora no código do jogo chamado pela rotina ou atraso do escalonador. Isso não condena o controle físico. O trecho 978–983 também teve lentidão sem novos avisos desse tipo.

**Instrumentação proposta** — medir tempo de CPU e de relógio por thread, duração da chamada ao manipulador USB, espera pelo acesso exclusivo às interrupções, espera pelo reconhecimento do comando NV2A, execução dos comandos e apresentação. Usar contadores agregados por janela, com p50, p95, p99 e máximos. Registrar identificador da thread, endereço relativo ao módulo e contador de quadros nos eventos longos. Preservar a ordem das interrupções. Desativar a exclusão mútua ou forçar entregas concorrentes pode introduzir erros de áudio e controle.

No Windows, `nv2a_kick_wait` usa `Sleep(0)` em laço nas duas revisões do XRecomp. O monitor local consulta o D3D com `Sleep(1)`. Medir separadamente essas esperas antes de trocar o mecanismo. Se o reconhecimento dominar, experimentar sinalização pelo produtor após limpar o bit, com nova leitura da condição e espera limitada para não perder notificações. Conservar o caminho atual como opção de retorno.

## 4. O que aproveitar dos outros projetos

| Projeto consultado | Evidência e decisão |
| --- | --- |
| [XRecomp 4bd6f68](https://github.com/MisterAlex95/Xrecomp/tree/4bd6f68ae6d06335c56faedc036d9daad122fd28) | 214 commits além de c34529a. A transformação local de fibras reproduziu exatamente o C de referência. Aplicada ao arquivo novo, falhou porque o padrão de criação de pilha aparece duas vezes. Adaptar ambos os caminhos e testar pilhas copiadas antes de migrar. A revisão também altera a resolução de buffers USB no heap e a inicialização tardia do controle. Avaliar essas correções separadamente. |
| [xboxrecomp e71693b](https://github.com/sp00nznet/xboxrecomp/tree/e71693bb389e604cefd2f39dc35cc18b1a8ff5c2) | Conferir convenções de registradores e memória nos headers e a separação das bibliotecas CMake. Não misturar seus objetos com os do snapshot XRecomp. |
| [Burnout 3 92b2791](https://github.com/antoxa2584x/burnout3-sw/tree/92b2791945b04d6909b655f88d5bf351bf9127f9) | CMake distingue custo de compilar e desempenho no Switch. Inspira o nível de otimização configurável e os cuidados com aliasing e overflow no C gerado. |
| [Manhunt NX bbd99f3](https://github.com/marmota94/manhunt1_nx/tree/bbd99f3a65306740856c4cf5103b9076e7913013) | Usar a separação entre apresentação e leitura dos alvos em OpenGL. Adiar otimização guiada por perfil da APU até medir o custo do áudio. |
| [Double Agent 5e5470f](https://github.com/itouchdennis/scda-nx/tree/5e5470f2b205cc9f7c8ba844b40c0d9c173cfadb) e [Chaos Theory 9ed35de](https://github.com/itouchdennis/scct-nx/tree/9ed35def401b929f8ebe58a29bc9c145db6fe033) | O profiler de CPU é compartilhado entre os projetos. Reaproveitar o método por thread e núcleo. Os tempos de submissão em Vulkan do segundo são referência para separar CPU de GPU. As APIs de libnx não se aplicam ao Windows. |
| [Pandora Tomorrow cfe27d9](https://github.com/itouchdennis/scpt-nx/tree/cfe27d9b61de5c427df0cc36cc313d299457083d) | O registro de problemas de áudio sugere medir a granularidade real das esperas. O kernel local já solicita resolução de 1 ms. Medir os atrasos efetivos antes de alterar temporizadores. |
| [XboxXBERecomp 909742f](https://github.com/TGP482/XboxXBERecomp/tree/909742fe6900e74666fbb82175ed1eb71453b41c) | A arquitetura C++ e o SDK diferem da nossa. Aproveitar a ideia de captura sob demanda para diagnosticar um quadro ruim sem escrever BMP continuamente. |
| [Conker ee67b1c](https://github.com/rashevskyv/conker-lr-recomp/tree/ee67b1c18dc71e9008f6b2247fa458114062d39c) | Validar revisão de entrada e separar dados do pacote de homebrew. Gravar SHA-256 do XBE, da tradução e do executável em cada ensaio. |
| [FableDecomp 3a03a83](https://github.com/BuffJesus/FableDecomp/tree/3a03a83e406951c6c3d87b0ba03946b02676ad71) | Mantém a mesma revisão local. Usar os utilitários de texto em uma cópia para remapear a fala da Rosie e validar CRC, posição e voz. Manter o bloqueio de marcas desconhecidas em `Prepare-SubtitleTest.py` até essa validação. |

## 5. Correções no processo e ordem de validação

1. **Comparação de CPU.** Usar o mesmo AutoSave de oak10pt, PT-BR, controle físico, câmera, rota e estado de cache nas duas variantes. Manter `RECOMP_GPU_PRESENT=sync`, sem BMP ou USB_TRACE. Separar 20 s parado, 30 s de caminhada e 20 s de interação. Excluir o menu e o carregamento. Repetir a rota pelo menos duas vezes por variante para detectar variação. Usar marcações no log no começo de cada fase.
2. **Critério proposto.** Buscar ganho de pelo menos 50% na mediana e reduzir pela metade a proporção de relatórios abaixo de 1 FPS na mesma fase. Verificar também o p95 dos intervalos reais entre quadros. A aprovação depende de manter save, câmera, controle e texto corretos, sem novas falhas de áudio. A meta intermediária não equivale a uma experiência fluida. Para 30 FPS o orçamento é 33,3 ms por quadro.
3. **Apresentação.** O script atual força leitura síncrona. O relatório até o quadro 1200 registra 599 leituras em 600 quadros. Comparar em seguida o caminho padrão assíncrono por PBO, que pode acrescentar um quadro de latência. Verificar imagem, sombras, HUD e resposta do controle. O caminho `host` depende de integração com a janela. O adaptador WGL ainda não compartilha o contexto.
4. **Shaders.** O log confirmou compilação paralela KHR, sem lotes pulados ou espera registrada nos dois primeiros blocos de 600 quadros. A pasta isolada começou com zero binários e terminou com 112 arquivos de cache. Usar a mesma cópia inicial compatível em cada comparação. Medir partida fria separadamente.
5. **Ferramentas.** O filtro de processos do lançador pode não enxergar uma instância iniciada por outra sessão. Usar bloqueio exclusivo por arquivo enquanto o lançador estiver ativo. Separar o caminho dos dados de leitura do diretório de saves para evitar novas cópias de 3,48 GB quando a junction falhar. Registrar as opções efetivas do runtime além das variáveis do ambiente. A próxima compilação deve continuar isolada da comparação de vídeos, tradução e port ARM64.

### Reprodução da análise de logs

Execute a partir da raiz, sem iniciar Fable.

```powershell
$python = 'work/toolchain/python/tools/python.exe'
$runs = 'work/recomp/windows-mingw/nv2a-wait-01'
& $python tools/windows/summarize-run.py "$runs/oak16padC" --from-flip 853 --to-flip 1094
& $python tools/windows/summarize-run.py "$runs/oak14gl" --after lup:4200
```

### Limpeza

Foram removidas apenas as subpastas `game` de oak06pt, oak08pt, oak09pt e oak16padC após comparar árvore e SHA-256 com oak10pt/game. Cada uma tinha 428 arquivos e 3.478.438.625 bytes. Os diretórios antigos conservam registros e saves. Para reproduzir uma dessas execuções, usar os dados de oak10pt em novo diretório. Também foram removidos oito temporários de montagem de 13/12 (6.977.069 bytes). Total lógico removido de 13.920.731.569 bytes. Foram preservados os caches de ohci e controle02, a XISO, as evidências, os objetos de build, os executáveis e os dados originais.
