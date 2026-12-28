<h1 align="center">Fable: The Lost Chapters</h1>

<p align="center">
  Recompilação estática do Xbox original para Windows e Nintendo Switch
</p>

<p align="center">
  <a href="https://github.com/dgpalmeida/recomp-fable/issues/9">Plano do projeto</a> ·
  <a href="https://github.com/dgpalmeida/recomp-fable/issues/1">Teste atual</a> ·
  <a href="docs/pt-br.md">Tradução</a> ·
  <a href="docs/README.md">Documentação</a>
</p>

<p align="center">
  <a href="docs/capturas/oakvale.png"><img src="docs/capturas/oakvale.png" width="48%" alt="Vista da rua principal de Oakvale com o herói entre as casas"></a>
  <a href="docs/capturas/exploracao.png"><img src="docs/capturas/exploracao.png" width="48%" alt="Herói correndo perto de uma galinha nos arredores da vila"></a>
  <br>
  <a href="docs/capturas/dialogo-pt-br.png"><img src="docs/capturas/dialogo-pt-br.png" width="48%" alt="Conversa com o pai na abertura, com legendas em português do Brasil"></a>
  <a href="docs/capturas/tutorial-pt-br.png"><img src="docs/capturas/tutorial-pt-br.png" width="48%" alt="Tutorial em português sobre como conversar com os moradores de Oakvale"></a>
</p>

<p align="center"><em>Oakvale na versão nativa para Windows · Capturas de desenvolvimento em 640 × 480</em></p>

## O que já funciona

A versão experimental para **Windows x64** já chega a Oakvale. É possível andar pela vila, controlar a câmera e interagir com personagens. A interface e as legendas em português do Brasil estão em revisão. As vozes são as da mídia original.

O **Nintendo Switch 1** é o destino principal. O [plano de compilação e atualização](docs/switch.md) prevê um comando para gerar o `.nro` localmente e pacotes separados para textos e texturas. Ainda não há versão jogável no console nem validação da campanha completa.

| Frente | Resultado atual | Próxima verificação |
| --- | --- | --- |
| Desempenho | 29,76 FPS em 62,7 s de Oakvale em 16:9 no Windows | [Eliminar as pausas recorrentes](https://github.com/dgpalmeida/recomp-fable/issues/1) |
| Entrada | Controle físico testado em Oakvale | [Corrigir a falha intermitente ao iniciar](https://github.com/dgpalmeida/recomp-fable/issues/3) |
| Idiomas | Menus, falas e tutorial testados em PT-BR | [Validar PT-BR e inglês](https://github.com/dgpalmeida/recomp-fable/issues/4) |
| Switch | Alvo definido para ARM64 com devkitA64 e libnx | [Gerar o primeiro .nro](https://github.com/dgpalmeida/recomp-fable/issues/6) |

## Por que medir cada quadro?

Na primeira comparação em Oakvale, a imagem congelava por mais de meio segundo logo após cada relatório gráfico. Ao adiar esses relatórios, o maior intervalo observado caiu de **731 para 235 ms**. Na oak27wide houve três pausas acima de 100 ms. A câmera ampla teve boa avaliação, mas os textos ficaram esticados e o ursinho continuou invisível.

| Sessão no Windows | Trecho | FPS médio | Maior intervalo | Pausas acima de 250 ms |
| --- | ---: | ---: | ---: | ---: |
| OAK18 · relatórios a cada 2 s | 58,6 s | 19,76 | 731 ms | 31 |
| OAK19B · relatórios adiados | 53,9 s | 28,59 | 235 ms | 0 |
| OAK27 · câmera 16:9 | 62,7 s | 29,76 | 225,73 ms | 0 |

As rotas foram percorridas manualmente e têm durações diferentes. Os números medem a produção de quadros nesse trecho do Windows. As imagens da galeria vêm de uma sessão anterior, em OpenGL. [Método e registros de teste](docs/retomada.md)

## Para quem quer experimentar

O repositório contém ferramentas, adaptações e documentação. Você precisa dos arquivos extraídos da sua própria mídia de Xbox. A edição de referência é a europeia **En/Fr MS20902E**, Title ID <code>4D5300D1</code>. O projeto não usa a edição Anniversary.

Para conferir uma extração no PowerShell, execute na raiz do repositório. Ajuste o caminho para a pasta que contém <code>default.xbe</code> e <code>Data/</code>.

~~~powershell
./tools/Inspect-Game.ps1 -GameRoot 'D:\\Fable'
~~~

A inspeção informa o SHA-256 do executável e lista os arquivos de idioma. Para preparar o ambiente de desenvolvimento, consulte o [guia técnico](docs/README.md). Os scripts de teste dependem de artefatos locais que não acompanham o clone.

## Acompanhar e contribuir

Consulte o [plano em oito etapas](https://github.com/dgpalmeida/recomp-fable/issues/9) e as [tarefas abertas](https://github.com/dgpalmeida/recomp-fable/issues). Ao relatar uma falha, inclua a versão, o trecho do jogo, o que fez e o que aconteceu. Veja [como registrar um teste](CONTRIBUTING.md).

Projeto independente, sem vínculo oficial com a Lionhead Studios ou a Microsoft. A base técnica é o [XRecomp](https://github.com/MisterAlex95/Xrecomp). Consulte as [referências e revisões estudadas](references/README.md). O jogo, seus arquivos e seus direitos pertencem aos respectivos titulares.
