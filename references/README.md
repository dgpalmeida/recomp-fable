# Código de referência

Os arquivos `.tar.gz` são snapshots dos repositórios nos commits indicados. A pasta `src/` contém 48 arquivos selecionados para consulta local, entre código, licenças, documentação e scripts. Para estudar ou compilar um projeto upstream, use o snapshot correspondente com a estrutura completa. Consulte os avisos de licença de cada projeto antes de incorporar código ao port.

| Projeto e commit | O que consultar |
| --- | --- |
| [XRecomp · `c34529a`](https://github.com/MisterAlex95/Xrecomp/tree/c34529a56a6ebc0fae2ab7c5d7122e1a30b77918) | Baseline de Oakvale em ARM64, `docs/GETTING_STARTED.md` e o fluxo `tools/prepare` |
| [xboxrecomp · `e71693b`](https://github.com/sp00nznet/xboxrecomp/tree/e71693bb389e604cefd2f39dc35cc18b1a8ff5c2) | Recompilador Xbox original, guia e templates de runtime |
| [burnout3-sw · `92b2791`](https://github.com/antoxa2584x/burnout3-sw/tree/92b2791945b04d6909b655f88d5bf351bf9127f9) | `switch/build.sh`, `src/switch_nx.c` e integração com a GPU e o runtime |
| [manhunt1_nx · `bbd99f3`](https://github.com/marmota94/manhunt1_nx/tree/bbd99f3a65306740856c4cf5103b9076e7913013) | Backend NV2A sobre OpenGL e scripts de diagnóstico do boot |
| [FableDecomp · `3a03a83`](https://github.com/BuffJesus/FableDecomp/tree/3a03a83e406951c6c3d87b0ba03946b02676ad71) | Documentação de `text.big` e utilitários de texto da edição de PC, candidatos a reaproveitamento depois de testar o formato do Xbox |
