# Análise da imagem de Xbox

A imagem local `game/fable/Fable.iso` tem 3.447.521.280 bytes. Seu SHA-256 é `206316e3dab090c21acf3ae08706d3b7a89341fc702ebdb451e9000a1516ee12`. A partição XDVDFS começa no offset zero e contém 452 arquivos em 25 diretórios. As extensões encontradas apontam para conteúdo do Xbox, como os executáveis `.xbe`, os bancos `.biz` e `Data/Levels/FinalAlbion_RT_XB.stb`. O inventário completo, com os setores e tamanhos, está em `work/game-inventory.json` e fica fora do Git.

## Executável para o recomp

| Arquivo na imagem | Identificação |
| --- | --- |
| `default.xbe` | Launcher **XMenu**, Title ID `00000005`, 282.624 bytes |
| `eng.xbe` | **Fable: The Lost Chapters**, Title ID `4D5300D1`, versão `2` no certificado, bibliotecas XDK `5849`, 10.383.360 bytes |
| `rus.xbe` | Variante de Fable com o mesmo Title ID, versão e tamanho, mas com alterações nas seções `.text`, `.rdata` e em duas seções de scripts |

O `menu.xml` associa a opção inglesa a `eng.xbe` e a russa a `rus.xbe`. Nos executáveis, as referências aos diretórios de idioma são `d:\Data\eang\` e `d:\Data\lang\`, respectivamente. Essa composição identifica uma imagem modificada. O Title ID coincide com o catálogo de *The Lost Chapters*, mas o hash local do executável fica como identificação da variante, sem atribuir uma revisão comercial específica. [Catálogo de títulos do Xbox](https://www.mobcat.zip/XboxIDs/) · [Ficha do disco europeu no Redump](https://redump.info/disc/29622)

| O que foi medido | SHA-256 |
| --- | --- |
| `eng.xbe` | `8298bd89e616f1e814578d824316ed3e7e41b04a89015821c5b587aa2f438eec` |
| Seção `.text` de `eng.xbe` | `3129f1698628c91acd2f850721d572b8d41e1b0d25ae4696afee8c6a73261e8d` |

Para um teste de bancada com esta imagem, apontar o recompilador para `eng.xbe`. Se a ferramenta exigir o nome `default.xbe`, usar uma cópia de trabalho com esse nome e manter `Data/eang` acessível. A ISO fica intacta. Para fixar uma revisão pública do projeto, priorizar uma extração limpa do disco e registrar seu próprio hash.

## Bancos de texto e fontes

O banco a usar como base para a revisão inglesa desta imagem é `Data/eang/English/text.biz`. Ele tem a assinatura ASCII `biz!`, seguida por um inteiro de 32 bits little-endian com o tamanho descompactado e um fluxo zlib no offset `0x08`. O fluxo produz um arquivo `BIGB` versão `100` com 6.654.381 bytes. O SHA-256 do conteúdo descompactado é `511f64270740b2291c4e76a4ec0b2c798537d47c67973fad1521b6924e406d3b`.

A leitura percorreu toda a tabela e confirmou 28.913 entradas, incluindo 26.807 registros de texto com conteúdo UTF-16LE terminado em zero. Os três bancos analisados, `eang/English`, `lang/English` e `lang/French`, têm os mesmos IDs, tipos e nomes de entrada. Apesar da pasta `English`, o `text.biz` de `Data/lang/English` difere em 26.435 registros de texto do banco de `Data/eang/English`. Os caminhos de idioma e essa diferença tornam o banco em `eang/English` a referência para o teste com `eng.xbe`. Nenhuma pasta de idioma em português foi identificada na imagem.

O `fonts.biz` de `Data/eang/English` tem a mesma embalagem comprimida e contém o sub-banco `STREAMING_FONT_ENGLISH_XBOX`, separado do sub-banco de fontes de PC. A leitura do banco de texto confirma a estrutura básica documentada pelo FableDecomp para Windows. Também validei descompactação e recompressão sem alterações no conteúdo interno. Ainda faltam testar o editor do FableDecomp com o banco de Xbox e verificar os glifos de PT-BR na fonte do console. [Formato de texto do FableDecomp](https://github.com/BuffJesus/FableDecomp/blob/3a03a83e406951c6c3d87b0ba03946b02676ad71/docs/formats/TEXT.md)

O próximo teste de localização é trocar uma entrada de menu e uma legenda numa cópia do `text.biz`. O teste precisa conferir acentos, quebra de linha e sincronização com a voz. A inspeção dos bancos e dos executáveis foi estática.

## Teste no xemu 0.8.140

Na primeira gravação, a variante inglesa passou pela intro, chegou à criação de perfil e ainda estava no primeiro carregamento quando o vídeo terminou. Na segunda gravação, a variante com legendas em russo mostrou uma cena em Oakvale, o tutorial, movimentação do personagem e interação com um NPC. Por volta de `00:55` aparecem listras verticais no diálogo. O log local mais recente aponta para o HD padrão, então o vídeo não confirma o teste com o HD limpo.

Oakvale está confirmado no emulador para a variante russa dessa imagem. Ainda falta reproduzir o trecho com `eng.xbe` e chegar ao mesmo ponto com o código recompilado.

## Comparação inicial das cópias

| Cópia | Resultado da inspeção |
| --- | --- |
| `game/fable/Fable.iso` | Primeira imagem testada no Xbox emulado. O alvo inglês é `eng.xbe` e a base de localização está em `Data/eang/English/text.biz`. |
| Primeiro `.7z` de `game/Jogo 2` | Removido após a inspeção. O 7-Zip retornou `Unexpected end of archive` porque o arquivo tinha 641.695.515 dos 2.652.605.681 bytes indicados pelo cabeçalho. |
| `game/Jogo 3` | Edição norte-americana de Windows em quatro CDs `BIN/CUE`. O primeiro CD contém `Fable.exe`, Windows Installer e o CAB que guarda o banco de texto em inglês. |

Extraí o `text.big` do primeiro CD de Windows sem executar o instalador. O arquivo tem 6.652.561 bytes, SHA-256 `f1b76255aaf469a00cdb484cac5bcf68a65f5a370cc011d185985dd1def26f0c`, e permanece em `work/pc-disc1/text.big`.

O banco de Windows e o banco inglês de Xbox descompactado têm as mesmas **28.913 combinações de ID, tipo e nome de entrada**. Dos 26.807 textos, 26.728 são idênticos e 79 diferem. A correspondência permite comparar o banco de Windows original com uma versão traduzida para detectar quais textos mudaram. A adaptação pode então aplicar apenas as strings traduzidas às entradas de Xbox correspondentes, preservando os metadados, as referências de áudio e os registros específicos do console. Os 79 textos que já diferem em inglês devem ser revisados durante a adaptação. O primeiro CD de Windows contém o banco inglês original. A tradução em PT-BR ainda precisa ser obtida e validada separadamente.

## Cópia europeia do Jogo 4

O SHA-1 da ISO integral extraída é `44a36f34164305158a9da1fedd07505e79ef5410`, igual ao da edição europeia En/Fr catalogada como `MS20902E`. Separei a partição de jogo de 387 MiB em diante para criar `work/xemu/jogo4/Fable-Europe.xiso.iso`. O `.7z` com a ISO integral está em `game/Jogo 4`. [Redump](https://redump.info/disc/29622) · [Imagens de disco no xemu](https://xemu.app/docs/disc-images/#about-redump-isos)

O `default.xbe` dessa cópia é o próprio *Fable: The Lost Chapters*, com Title ID `4D5300D1`, região PAL (`4`) e versão `2` no certificado. Seu SHA-256 é `631de20a7a2a52556a9e25bafc460c6583380ce87bde65f00082edb4c8010358`. O banco descompactado de `Data/lang/English/text.biz` é idêntico ao banco inglês já estudado da imagem modificada. Assim, a comparação com o `text.big` de Windows também vale para a edição europeia limpa.

O xemu 0.8.140 iniciou a XISO limpa e reproduziu os logotipos e a abertura. A configuração `work/xemu/jogo4/jogo4.toml` usa um HD de teste separado e vincula o teclado à porta 1. A gravação de 13 de dezembro de 2026 confirmou **Oakvale jogável em inglês**. À `1:07` o diálogo inicial com o pai já aparece na vila, a `2:13` há movimentação com o HUD visível e a `2:36` o jogo reconhece a primeira boa ação. A `2:58` aparecem listras verticais brancas em parte da tela de diálogo, semelhantes às vistas na variante russa. A inspeção da gravação validou gameplay e legendas, com áudio fora do escopo dessa checagem.

Esta é a referência emulada para o recomp com o `default.xbe` da cópia limpa. Para a localização, o banco alvo é `Data/lang/English/text.biz`. O próximo marco é repetir o trecho de Oakvale com o código recompilado e validar uma legenda de teste em PT-BR.
