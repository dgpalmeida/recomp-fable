# Fable: The Lost Chapters para Nintendo Switch

Projeto de recompilação estática da edição de Xbox original de 2005 para homebrew no Switch 1. A meta de localização é interface e legendas em português do Brasil, com as vozes do disco utilizado.

| Pasta | Conteúdo |
| --- | --- |
| [`game/`](game/README.md) | Arquivos extraídos da sua própria mídia de Xbox |
| [`tools/`](tools/Inspect-Game.ps1) | Inspeção local do executável e dos arquivos de idioma |
| [`references/`](references/README.md) | Snapshots fixados e trechos úteis dos projetos de referência |
| [`docs/`](docs/pt-br.md) | Investigação da localização em PT-BR |

[Estado atual e retomada em um novo chat](docs/retomada.md) · [Fluxo de recompilação e testes](docs/fluxo-recomp.md)

## Retomar o recomp

O alvo é **Fable: The Lost Chapters (2005) do Xbox original, edição europeia En/Fr `MS20902E` (Jogo 4)**. A cópia limpa rodou no xemu 0.8.140 até Oakvale em inglês, com movimentação, diálogos e a primeira boa ação. A gravação também mostrou listras brancas em um diálogo. Esse resultado serve de referência para comparar o recomp. [Análise das imagens e dos testes](docs/analise-da-imagem-xbox.md)

| Item | Referência |
| --- | --- |
| Arquivo compactado do Jogo 4 | `game/Jogo 4/Fable - The Lost Chapters (E) (En,Fr).7z` |
| Partição de jogo já disponível | `work/xemu/jogo4/Fable-Europe.xiso.iso` |
| Executável para o recomp | `default.xbe` · Title ID `4D5300D1` · SHA-256 `631de20a7a2a52556a9e25bafc460c6583380ce87bde65f00082edb4c8010358` |
| Banco de texto do Xbox | `Data/lang/English/text.biz` · 28.913 entradas com correspondência no banco de PC |

O build de Windows com XRecomp `c34529a` e MinGW chegou à criação de perfil e ao carregamento de Oakvale. A apresentação de quadros parou com a barra cheia. O próximo teste é capturar a pilha durante essa espera. A adaptação para Switch depende da validação de Oakvale no PC. [Retomada](docs/retomada.md) · [Scripts de Windows](tools/windows/)

No xemu, o banco de 8.607 textos em PT-BR exibiu legendas com acentos em Oakvale. Faltam 770 entradas para revisar, começando pela fala sobre Rosie. [Plano de localização](docs/pt-br.md)

Peça autorização antes de instalar qualquer ferramenta. Descompacte arquivos na mesma pasta do arquivo compactado e mantenha imagens, arquivos do jogo e saídas geradas fora do Git. O script [`Inspect-Game.ps1`](tools/Inspect-Game.ps1) pode validar o cabeçalho e o hash quando receber uma pasta que já contenha o `default.xbe`.
