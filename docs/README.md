# Guia de desenvolvimento

[Início](../README.md) · [Plano no GitHub](https://github.com/dgpalmeida/recomp-fable/issues/9) · [Como contribuir](../CONTRIBUTING.md)

## Por onde começar

| Quero… | Onde encontrar |
| --- | --- |
| Preparar o Switch, atualizar ou criar mods | [Verificador local e plano de compilação](switch.md) |
| Conferir a edição de Xbox | [Preparação dos arquivos](../game/README.md) e [análise das mídias](analise-da-imagem-xbox.md) |
| Entender o caminho do XBE até o Windows | [Geração e execução](fluxo-recomp.md) |
| Repetir o teste atual em um ambiente preparado | [Retomada e comandos](retomada.md) |
| Comparar o resultado com a referência | [Metas e medições em Oakvale](meta.md) |
| Revisar a localização | [Bancos de texto, marcadores e validação](pt-br.md) |
| Entender os shaders | [Cache no PC e preparação para Switch](shaders.md) |
| Investigar decisões técnicas | [Auditoria](auditoria-2026-12-26.md) e [projetos de referência](../references/README.md) |

## O que existe no clone

A pasta [tools](../tools/) reúne a inspeção do disco e as ferramentas de legendas. Em [tools/windows](../tools/windows/), os scripts de geração usam o ambiente local de recompilação. A cadeia otimizada parte dos objetos do jogo e das bibliotecas já construídas. Os scripts dependem dessas saídas, dos snapshots de referência e da cadeia de compilação local.

| Ferramenta | Função |
| --- | --- |
| [build-fibers.py](../tools/windows/build-fibers.py) | Integra as fibras do Windows e o caminho gráfico WGL. |
| [build-optimized.py](../tools/windows/build-optimized.py) | Compila os módulos gerados com otimização e cria a base O2. |
| [build-smooth.py](../tools/windows/build-smooth.py) | Reutiliza a base O2 e mede a produção e a apresentação de quadros. |
| [build-quiet-kernel.py](../tools/windows/build-quiet-kernel.py) | Isola o impacto dos relatórios periódicos do kernel. |
| [Run-NativeTest.ps1](../tools/windows/Run-NativeTest.ps1) | Prepara uma sessão separada, confere os arquivos e executa a variante escolhida. |
| [summarize-run.py](../tools/windows/summarize-run.py) | Analisa os registros e os tempos por quadro de uma sessão encerrada. |

## Interpretar uma sessão

Feche pela janela para gravar os tempos. Selecione o início e o fim da exploração na sessão que acabou de medir. Os números abaixo são os da referência `oak19quietB` e variam conforme o tempo no menu.

```powershell
$sessao = 'work/recomp/windows-mingw/nv2a-wait-01/oak19quietB'
python tools/windows/summarize-run.py $sessao --frames-only --from-flip 800 --to-flip 2341
```

O primeiro intervalo mede a produção do jogo. Os seguintes medem quando a janela recebe o quadro e quando a apresentação retorna. Nenhum mede diretamente o instante em que o monitor exibe a imagem. Compare percursos semelhantes e normalize a contagem de pausas por minuto.

As [capturas](capturas/) da página inicial vieram da sessão nativa `oak14gl`, anterior à referência de desempenho. Foram preservadas em 640 × 480.
