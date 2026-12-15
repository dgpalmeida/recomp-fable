# Retomada do Recomp Fable

Atualizado em 15 de dezembro de 2026. Abra o novo chat na mesma pasta do projeto para manter acesso aos dados e às ferramentas locais já preparados.

## Comece pelo carregamento de Oakvale no Windows

No próximo chat, leia este arquivo e `INSTALACOES-LOCAIS.md`. A última execução foi `work/recomp/windows-mingw/nv2a-wait-01/controle02/`. Confira `env.txt`, `pad.txt` e `err.log` nessa pasta. O perfil Default está em `saves/UDATA/4d5300d1/17BC17F1B373/Profile.bin`. Os arquivos locais em `work/` ficam fora do Git e exigem o mesmo ambiente para reproduzir o teste.

1. Repita o [teste de controle](fluxo-recomp.md#controle-usb-no-windows-em-15-de-dezembro) com o executável pronto, em uma pasta nova. Preserve `ohci/saves/Cache`, usado pelo parâmetro `-WarmCache`. Confirme que o total de `reports` cresce. O usuário pode testar o controle físico.
2. Aguarde “Press START”. Para repetir os comandos virtuais, acrescente `start:1200` em uma linha de `pad.txt` na pasta da nova execução. Quando aparecer o perfil Default com DONE selecionado, acrescente `a:250`. Use ASCII. A confirmação cria um perfil nos saves de teste e inicia o carregamento.
3. Deixe o watchdog encerrar o processo. Colete `[WATCHDOG]`, registradores, linhas `GS`, últimos arquivos, GET/PUT e evolução dos ordinais 277/294. Compare com o [fim do teste anterior](fluxo-recomp.md#carregamento-de-oakvale). O número de quadros varia por execução. A causa da parada ainda está em investigação.

## Objetivo e ponto de partida

Portar *Fable: The Lost Chapters* de 2005, do Xbox original, para Switch 1, com interface e legendas em PT-BR e vozes do disco. A base é o Jogo 4, Europa En/Fr, revisão `MS20902E`, Title ID `4D5300D1`. O `default.xbe` validado tem SHA-256 `631de20a7a2a52556a9e25bafc460c6583380ce87bde65f00082edb4c8010358`. O XRecomp está fixado em `c34529a56a6ebc0fae2ab7c5d7122e1a30b77918`.

| Item | Caminho a partir da raiz |
| --- | --- |
| Disco de referência e dados extraídos | `work/xemu/jogo4/Fable-Europe.xiso.iso` e `work/xemu/jogo4/Fable-Europe-data/` |
| XISO PT-BR aprovada para continuar os testes no xemu | `work/xemu/jogo4/Fable-Europe-ptbr-layout.xiso.iso`, com `ptbr-layout.toml` ao lado |
| Banco PT-BR candidato | `work/xemu/jogo4/ptbr-gamevicio-overlay/Data/lang/English/text.biz` |
| Processo de importação e imagem | `tools/Prepare-SubtitleTest.py` |
| Executável nativo de teste | `work/recomp/fable-eu/project/build/title_4d5300d1.exe` |
| Geração C e build de Windows | `work/recomp/codegen-fable-eu.log` e `tools/windows/build-title.py` |
| Diagnóstico nativo que alcançou a espera gráfica | `work/recomp/windows-mingw/fable-native-video-error.log` |
| Evidência do diálogo bilíngue no xemu | `work/evidencias/2026-12-13-xemu-oakvale-rosie.png` |
| Versões, caminhos e comandos locais | `INSTALACOES-LOCAIS.md`, ignorado pelo Git |

## Resultados e próximos testes

1. **Windows nativo.** O build de 768 MiB usa o modo de diagnóstico `mirror` e o slot `0x862288` para passar da espera do semáforo. O runtime leu A e START físicos. A entrada virtual abriu a criação de perfil. A barra encheu após os pedidos de arquivos de Oakvale e a apresentação de quadros parou. Faltam a vila jogável, validação de áudio e controle em jogo e o teste do monitor D3D experimental. [Diagnóstico](fluxo-recomp.md#diagnóstico-do-semáforo-no-windows)
2. **PT-BR no xemu.** O banco de 8.607 entradas exibiu narração com acentos, diálogo inicial em Oakvale e comandos em português. Há 770 entradas pendentes de revisão, das quais 686 têm marcas posicionais, 69 têm texto-fonte distinto no Xbox e 15 têm marcadores diferentes. A fala da Rosie `TEXT_QST_048_TEDDYGIRL_LOST_TEDDY_10` é o primeiro caso a corrigir. A tradução existe no banco de PC, mas a entrada do Xbox tem uma marca que precisa ser remapeada. Use-a para validar posição, acentos, quebra de linha e vínculo de voz antes de aplicar a mudança em lote. A XISO remontada com nome `Fable-Europe-ptbr-gamevicio.xiso.iso` falhou com erro de leitura. A variante `-ptbr-layout` passou desse ponto e é a imagem a usar.
3. **Switch 1.** Comece o `.nro` após o marco de Oakvale no build nativo. Use o Eden para verificar a abertura e o console para aferir áudio, controles e desempenho. [Fluxo e referências](fluxo-recomp.md)

## Preferências do projeto

- Pedir autorização antes de instalar qualquer ferramenta. Consultar `INSTALACOES-LOCAIS.md` e registrar ali novas instalações com versão, origem e caminho. Reaproveitar a toolchain portátil já disponível.
- Guardar arquivos no projeto ou na pasta imediatamente acima, com cada extração junto ao pacote de origem. O xemu fica em `../Xemu/`. Os dados de teste, evidências, imagens, logs e binários ficam sob `work/`, ignorado pelo Git.
- Manter os arquivos do jogo, o banco de tradução, os binários gerados e a captura fora do Git.
