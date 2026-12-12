# Fable: The Lost Chapters para Nintendo Switch

Projeto de recompilação estática da edição de Xbox original de 2005 para homebrew no Switch 1. A meta de localização é interface e legendas em português do Brasil, com as vozes do disco utilizado.

| Pasta | Conteúdo |
| --- | --- |
| [`game/`](game/README.md) | Arquivos extraídos da sua própria mídia de Xbox |
| [`tools/`](tools/Inspect-Game.ps1) | Inspeção local do executável e dos arquivos de idioma |
| [`references/`](references/README.md) | Snapshots fixados e trechos úteis dos projetos de referência |
| [`docs/`](docs/pt-br.md) | Investigação da localização em PT-BR |

## Primeiro teste

Com a mídia extraída em `game/`, execute este comando no PowerShell a partir da raiz do projeto:

```powershell
./tools/Inspect-Game.ps1
```

O relatório JSON verifica a assinatura `XBEH`, registra o SHA-256 de `default.xbe` e lista os arquivos candidatos de idioma. A assinatura identifica o formato Xbox, e o hash permite fixar a revisão usada nos testes. O relatório só lê os arquivos da cópia local.

O primeiro marco é chegar a Oakvale com áudio e controle no XRecomp usando essa revisão. Depois, use a camada de Switch do `burnout3-sw` como referência para gerar um `.nro`, abrir a mesma cena no hardware e testar diálogos, mudanças de área e gravação. [XRecomp](https://github.com/MisterAlex95/Xrecomp) · [Burnout 3 Switch](https://github.com/antoxa2584x/burnout3-sw)
