# Switch 1 · Compilação, atualização e mods

Plano de 28/12/2026. [Etapa 6](https://github.com/dgpalmeida/recomp-fable/issues/6) · [Ciclo de atualização #15](https://github.com/dgpalmeida/recomp-fable/issues/15) · [Mods #5](https://github.com/dgpalmeida/recomp-fable/issues/5) · [Hardware #7](https://github.com/dgpalmeida/recomp-fable/issues/7).

## Decisão de projeto

Priorizar o Switch 1 como destino. Manter o Windows para reproduzir erros rapidamente. Antecipar a verificação da cadeia de compilação e da memória do Switch enquanto as correções compartilhadas continuam. As etapas de validação permanecem abertas. A primeira entrega técnica será um NRO pequeno de diagnóstico. O produto final terá abertura normal, logos, intro e demais vídeos, menus, novo jogo, salvar e continuar, campanha até os créditos, áudio, controle e interface em PT-BR ou inglês. Os atalhos de Oakvale e de pular XMV continuam restritos ao perfil de teste de PC.

Objetivo de uso após a primeira instalação no SD: gerar localmente um executável com um comando no Windows. Nas revisões compatíveis, copiar só o executável e seu manifesto. Alterações de texto e textura devem trocar apenas o pacote correspondente. O cartão deve conservar uma única cópia da mídia extraída.

## Disponível agora

Em 01/01/2027, o diagnóstico P02 substituiu o [P01](oak28-p01.md) em `Recomp/testes/Switch/Fable.nro`. O P01 executou no Eden e ficou em `Recomp/backup/Switch`. O P02 usa a fórmula de câmera do Windows sobre dados sintéticos e testa os perfis portátil e TV. Na entrada direta de um processo novo com memória suficiente, tenta reservar 768 MiB, verificar uma palavra a cada MiB, testar a câmera no último bloco e liberar a região. Isso não valida o mapeamento de endereços espelhados nem mede o uso do jogo.

Para reproduzir, executar `tools/switch/build-probe.py` com o Python portátil, abrir o NRO diretamente no Eden e consultar `Resultado.cmd` na pasta do teste após o encerramento. A tela fica escura por cerca de três segundos. O leitor distingue PASS, FAIL e SKIP na última execução P02 gravada. A lógica portátil passou no Windows e o ELF ARM64 não possui relocações pendentes. A execução do P02 no Eden ainda precisa de validação. O programa não contém o jogo. A campanha depende do port do runtime.

O verificador [doctor.py](../tools/switch/doctor.py) usa a biblioteca padrão de Python 3.10 ou superior. Só lê os arquivos. Os exemplos usam o Python portátil do ambiente de desenvolvimento. Em outras máquinas, substituir o caminho pelo Python instalado.

```powershell
$py = './work/toolchain/python/tools/python.exe'
& $py tools/switch/doctor.py --full
& $py tools/switch/doctor.py --require-tools
```

O script procura o XBE em game/ e depois na extração original de Jogo 4. Usar `--game PASTA` para escolher outra raiz. Para conferir a cópia do SD, acrescentar `--compare PASTA_DOS_DADOS`. Indicar a pasta exclusiva dos dados, sem mods nem arquivos adicionais. O modo rápido verifica a edição, a presença de textos e vídeos, conflitos de nomes e o maior arquivo. O modo completo compara o SHA-256 da árvore com a extração local de referência, incluindo nomes relativos normalizados e conteúdo. Não comprova a procedência da mídia. Saída 0 indica sucesso no escopo pedido, 1 indica divergência de dados e 2 indica ferramentas ausentes quando exigidas. A detecção de ferramentas não substitui compilar e executar o protótipo.

| Checagem local | Resultado |
| --- | --- |
| Edição europeia 4D5300D1, original | 428 arquivos, 3.478.417.837 bytes, 71 XMV, verificação completa passou |
| Maior arquivo | 598.806.910 bytes, nenhum arquivo individual exige divisão para FAT32 |
| Comparação com a cópia PT-BR de oak27wide | Divergência detectada como esperado, sem alterar a tradução |
| Shell Windows atual | Faltam make, devkitA64, libnx, elf2nro e nacptool. nxlink opcional também ausente |

Não há NRO funcional de Fable nem instalador disponível. A automação abaixo é o desenho proposto.

## Compilação local

1. **Preparar o ambiente uma vez.** Adotar devkitA64, libnx, switch-tools e Make conforme o [modelo oficial de aplicativo](https://github.com/switchbrew/switch-examples/blob/master/templates/application/Makefile). No Windows, preferir um único lançador PowerShell que invoque a shell do devkitPro. Oferecer a [imagem devkitA64](https://hub.docker.com/r/devkitpro/devkita64) fixada por digest como alternativa de reprodução. Não depender de Docker no uso diário. Registrar versões, revisão do runtime e flags. Testar a pasta atual, que contém espaços, com uma raiz de trabalho curta e isolada.
2. **Gerar o primeiro NRO de diagnóstico.** Sem dados do jogo, exibir versão, memória disponível, modo de tela, entrada e acesso à pasta de testes no SD. Validar saída normal, suspensão e retomada. Verificar no Eden antes do hardware quando útil. Fazer o teste real no Switch em modo de aplicação. Não usar FPS do emulador para fixar requisitos de clock.
3. **Provar o mapeamento antes de compilar tudo.** No Windows observamos uma janela de 768 MiB e 26 de 28 mapeamentos espelhados. Espaço virtual não equivale a RAM física. O runtime depende de endereços, aliases, páginas e trocas de pilha. Verificar reserva, alinhamento, coerência de escrita entre duas vistas e liberação em pequena escala com [libnx](https://github.com/switchbrew/libnx/blob/master/nx/include/switch/kernel/virtmem.h). Se o espelhamento não for possível, medir tradução de endereços por software. Exercitar duas fibras com pilhas distintas, TLS, temporizadores e interrupções. Não copiar a implementação Win32.
4. **Separar componentes.** Compilar um núcleo comum de jogo, tradução, câmera, política de tela e mods. Isolar no backend Windows WGL, D3D11, fibras e entrada. Isolar no Switch memória, threads, armazenamento, controle, áudio, vídeo e apresentação. Começar com [OpenGL do Switch](https://github.com/switchbrew/switch-examples/tree/master/graphics/opengl). Medir o custo de apresentação antes de decidir por deko3d. Não copiar binários de shader da RTX.
5. **Gerar e compilar em partes.** A árvore atual contém 393 módulos numerados em C e o despacho. O gerador, os ajustes de câmera e a compilação devem partir de entradas declaradas, sem depender dos executáveis oak ou de suas pastas. Separar geração privada no PC e compilação AArch64. Usar dependências de cabeçalho e chaves por módulo com conteúdo, ABI, compilador e flags. Alterar a câmera deve recompilar os módulos afetados e religar. Mudar o compilador invalida objetos. Medir compilação limpa, repetição sem alterações e mudança de um arquivo.
6. **Empacotar.** Vincular ELF, manter símbolos e mapa privados, gerar metadados NACP e produzir `Fable.nro` com elf2nro. Incluir apenas recursos próprios mínimos no RomFS. Criar manifesto com revisão, ID da edição, versões do formato de dados, saves, mods e shaders, arquivos e SHA-256. Exibir versão no diagnóstico e registrar no log. Compilação completa e artefatos derivados da mídia ficam locais. CI pública somente com código próprio, testes e dados sintéticos.

### Interface desejada

Um lançador futuro, `Fable.ps1`, com as operações abaixo. Nenhuma dessas operações está implementada pelo verificador.

| Operação | Escopo |
| --- | --- |
| doctor | Verificar ambiente, mídia e compatibilidade |
| build | Compilar incrementalmente e preparar pacote local |
| install | Instalação inicial em destino escolhido e validado |
| update | Prévia das diferenças, verificação, troca e recuperação |
| mods | Listar, habilitar, desabilitar e diagnosticar conflitos |
| rollback | Recuperar a versão anterior compatível e preservar saves |

## Layout proposto do SD

| Caminho | Responsabilidade |
| --- | --- |
| `sdmc:/switch/Fable/Fable.nro` | Executável substituível pelo pacote local |
| `sdmc:/switch/Fable/release.json` | Versões e integridade do conjunto instalado |
| `sdmc:/Fable/base/` | Extração original imutável com default.xbe e Data/ |
| `sdmc:/Fable/mods/<id>/` | Manifesto e arquivos externos de cada pacote |
| `sdmc:/Fable/config/` | Idioma, tela, ordem dos pacotes e opções pessoais |
| `sdmc:/Fable/saves/` | Progresso por perfil, fora da área de atualização |
| `sdmc:/Fable/cache/` | Dados reconstruíveis por versão, backend, idioma e mods |
| `sdmc:/Fable/logs/` | Relatórios limitados por tamanho e sessão |
| `sdmc:/Fable/recovery/` | Execução anterior, manifesto e registro de atualização interrompida |

Usar caminhos explícitos via [sdmc da libnx](https://github.com/switchbrew/libnx/blob/master/nx/source/runtime/devices/fs_dev.c). A pasta de lançamento pode mudar durante ensaios. Começar com cópia para SD pelo PC. Avaliar nxlink para executar revisões rápidas com os dados já instalados. Enviar para teste e instalar uma versão persistente são operações diferentes.

## Atualização e recuperação

- Fechar o jogo. Conferir destino, versão instalada, espaço para arquivos novos e recuperação. Recusar destinos inesperados, caminhos absolutos dentro do pacote, travessia de diretórios, links e colisões de nomes. Mostrar apenas as diferenças. Nunca sincronizar com exclusão global.
- Preparar os arquivos em área temporária do mesmo cartão e verificar os hashes antes da troca. Guardar a versão anterior e um registro persistente das fases. Renomear os arquivos, gravar o manifesto por último e verificar a instalação. Não presumir transação atômica de vários arquivos em FAT32.
- Se faltar energia ou espaço, o atualizador no PC deve retomar ou restaurar a partir do registro mesmo sem um NRO inicializável. Conservar a última versão funcional até confirmar abertura, leitura do save e criação de um save de teste. Nunca reverter o progresso junto com o executável. Para migração de save, manter cópia anterior e recusar retorno incompatível.
- Testar interrupção em cada fase com diretório temporário, pacote corrompido, cartão errado e configuração personalizada. Comparar a árvore base e os saves antes e depois. Invalidar somente a parte do cache que depende do componente alterado.

## Mods sem recompilar o jogo

O [XRecomp](https://github.com/MisterAlex95/Xrecomp/blob/c34529a56a6ebc0fae2ab7c5d7122e1a30b77918/docs/technical/mods.md) prevê patches antes da geração. A revisão consultada não oferece a substituição de arquivos e texturas necessária aqui. Usar o [modelo de Zelda64Recomp](https://github.com/Zelda64Recomp/MMRecompModTemplate/blob/main/mod.toml) como referência para versões e dependências. O formato local deve distinguir pacotes de dados e alterações de código.

| Alteração | Ação prevista |
| --- | --- |
| PT-BR ou inglês | Trocar banco externo, reconstruir cache de idioma e reiniciar. Conferir marcadores, áudio e acentos |
| Texturas ou elementos do HUD | Trocar pacote de dados e atualizar índice. Testar formato, transparência, mipmaps e limite de memória |
| Escala, proporção e opções já expostas | Alterar configuração e reaplicar no ponto seguro |
| Lógica, correções do runtime ou transformação de código | Recompilar módulos afetados e substituir NRO e manifesto |
| Outra edição do XBE | Exigir preparação própria, sem reaproveitar patches incompatíveis |

Especificar em cada pacote ID, versão, edição, faixa de versões do runtime, dependências, conflitos, ordem e arquivos. Começar somente com dados. Se dois pacotes substituírem o mesmo recurso, exigir prioridade explícita ou desativar o conflito com aviso. Resolver via índice em memória para evitar consultas repetidas no SD. Consultar pacote habilitado antes da base. Permitir inicialização sem mods. Para recursos dentro de BIG/BIZ, resolver a entrada interna ou montar banco derivado em cache. Evitar substituir o arquivo original. Manter tradução separada do código e dos saves.

## Resultado do teste wide e ordem dos próximos passos

1. **Em paralelo com o diagnóstico do Switch**, corrigir o texto em [#14](https://github.com/dgpalmeida/recomp-fable/issues/14). Doug aprovou a imagem e a jogabilidade, mas encontrou textos largos. Manter a câmera 16:9. Identificar os lotes de fontes e interface e ajustar a largura em torno da âncora de cada bloco. Itens à esquerda, centro e direita devem preservar alinhamento, espaçamento, acentos e limites. Não comprimir a cena inteira.
2. **Ursinho [#13](https://github.com/dgpalmeida/recomp-fable/issues/13).** Continuou invisível. Nove consultas entre os quadros 2402 e 2522 do candidato com 1.057 triângulos retornaram zero amostras. Descarte de faces ativo e limite de profundidade inativo. Conferir projeção e recorte, orientação e descarte, teste de profundidade e descarte de fragmentos, uma variável por sessão. O vínculo com o modelo ainda é hipótese. Não desligar testes globalmente.
3. **Desempenho [#1](https://github.com/dgpalmeida/recomp-fable/issues/1).** oak27wide terminou com código 0. Quadros 715–2581, 62,703 s, média 29,76 FPS, p99 de produção 47,01 ms, p99 entre retornos da janela 48,84 ms e máximo de produção de 225,73 ms. Houve três pausas acima de 100 ms em cada série. Os três limites de 600 não excederam 34,03 ms. Foram aceitos 127 binários, com três compilações adicionais sem omissão registrada. A janela retornou em até 3,79 ms no percentil 99 desde a produção, métrica diferente da cadência de quadros ou latência física. Não atribuir o resultado a uma única otimização. A oak26depth em 4:3 continua disponível para comparação.
4. **Critério de entrega.** No console, atualizar somente o executável, depois somente um idioma e uma textura. Restaurar a versão anterior. Confirmar integridade da base e dos saves. Validar controle, áudio, estabilidade, consumo de memória, [portátil e TV](tela-switch.md) com clocks padrão e a campanha completa.
