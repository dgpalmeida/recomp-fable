# Código de referência

## Pesquisa de 26 de dezembro de 2026

Os 15 arquivos adicionais estão em `references/src/`, em pastas com os dez primeiros caracteres de cada revisão. Os blobs foram conferidos com `git hash-object --no-filters`. Cada seleção inclui a licença MIT do repositório. São recortes para estudo. O build continua em `c34529a`.

| Revisão consultada | Uso no projeto |
| --- | --- |
| [Xrecomp](https://github.com/MisterAlex95/Xrecomp/tree/4bd6f68ae6d06335c56faedc036d9daad122fd28) | 214 commits à frente da base. Ver `tests/stack_switch/test_main.c` para duas fibras com o mesmo ESP e conteúdo de pilha distinto. A implementação em `src/kernel/recomp_stack_switch.c` ainda exclui Win32 do caminho nativo. Preservar a adaptação local de fibras. |
| [Double Agent](https://github.com/itouchdennis/scda-nx/tree/5e5470f2b205cc9f7c8ba844b40c0d9c173cfadb) | `PORTING_GUIDE.md`, seção 10, e `src/port/switch_profile.cpp` separam tempo de CPU por thread, afinidade e amostragem no Switch. Para Windows, usar o mesmo método de comparação em uma posição fixa. As chamadas libnx dependem do Switch. |
| [Chaos Theory](https://github.com/itouchdennis/scct-nx/tree/9ed35def401b929f8ebe58a29bc9c145db6fe033) | O mesmo profiler muda o nome da configuração e o destino do relatório. Contar como uma implementação compartilhada. |

### O que testar

1. Repetir a exploração de Oakvale com controle físico, sem comandos virtuais, BMP ou rastreamento detalhado de USB. Registrar o intervalo em jogo separadamente dos menus. A mediana de 3,42 FPS de `oak14gl` inclui movimento e câmera. A mudança de entrada limita a comparação.
2. Se a lentidão persistir, medir CPU por thread e duração das esperas na entrega de comandos ao NV2A. O código `src/kernel/recomp_d3d_service.c` explica o serviço de RunPushBuffer do XDK 5849. A detecção adicional de layouts D3D de outras versões não demonstra ganho para Fable.
3. Para artefatos visuais, consultar a seção de `frame_outliers` em `docs/technical/gpu-backend.md`. O utilitário já existe na base. Para as cenas, consultar `docs/runtime/xmv.md` e testar o ritmo de vblank em execução separada, retirando o salto de vídeos. Para perdas de controle, comparar `src/usb/ohci.c` antes de mudar o runtime.

O [FableDecomp](https://github.com/BuffJesus/FableDecomp) continuava no snapshot já guardado. As referências de Fable II para Xbox 360 não correspondem ao XBE deste projeto.

## Snapshots iniciais

Os arquivos `.tar.gz` são snapshots dos repositórios nos commits indicados. A pasta `src/` contém 48 arquivos selecionados para consulta local, entre código, licenças, documentação e scripts. Para estudar ou compilar um projeto upstream, use o snapshot correspondente com a estrutura completa. Consulte os avisos de licença de cada projeto antes de incorporar código ao port.

| Projeto e commit | O que consultar |
| --- | --- |
| [XRecomp · `c34529a`](https://github.com/MisterAlex95/Xrecomp/tree/c34529a56a6ebc0fae2ab7c5d7122e1a30b77918) | Baseline de Oakvale em ARM64, `docs/GETTING_STARTED.md` e o fluxo `tools/prepare` |
| [xboxrecomp · `e71693b`](https://github.com/sp00nznet/xboxrecomp/tree/e71693bb389e604cefd2f39dc35cc18b1a8ff5c2) | Recompilador Xbox original, guia e templates de runtime |
| [burnout3-sw · `92b2791`](https://github.com/antoxa2584x/burnout3-sw/tree/92b2791945b04d6909b655f88d5bf351bf9127f9) | `switch/build.sh`, `src/switch_nx.c` e integração com a GPU e o runtime |
| [manhunt1_nx · `bbd99f3`](https://github.com/marmota94/manhunt1_nx/tree/bbd99f3a65306740856c4cf5103b9076e7913013) | Backend NV2A sobre OpenGL e scripts de diagnóstico do boot |
| [FableDecomp · `3a03a83`](https://github.com/BuffJesus/FableDecomp/tree/3a03a83e406951c6c3d87b0ba03946b02676ad71) | Documentação de `text.big` e utilitários de texto da edição de PC, candidatos a reaproveitamento depois de testar o formato do Xbox |
