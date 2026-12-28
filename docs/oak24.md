# Oakvale no Windows · investigação de 28/12/2026

## Atualização após o teste · usar oak25snapshot

O diagnóstico de oak24preview descrito abaixo foi retirado. Duas sequências de F8 consecutivas produziram sete pausas medidas de 2,7 a 3,2 segundos junto à coleta detalhada de assinaturas. A janela foi fechada durante a segunda sequência (saída 0). Nas quatro capturas da primeira sequência faltou o Ursinho. A segunda sequência saiu da cena do item. Chocolates ainda sem comparação controlada.

Antes de F8, nos quadros 7200–13039 em Oakvale (195,149 s), média de 29,92 FPS, p99 de produção de 41,67 ms, três intervalos acima de 100 ms e máximo de 322,62 ms. Os dez intervalos após múltiplos de 600 ficaram entre 30,65 e 45,49 ms. Manter o relatório extenso desligado e investigar as pausas restantes separadamente.

Em oak25snapshot, F8 é opcional e só copia a imagem da janela para a memória. Limite de quatro imagens de 640×480 por sessão, intervalo mínimo de 1,5 s. Os arquivos são gravados no fechamento normal da janela. Não há mudança de estado gráfico nem geração de assinaturas pela tecla. Teste isolado do código gerado com 408 pedidos, quatro arquivos, pixels conferidos. Validação em partida pendente.

O comando atual de preparação é o seguinte. Não repetir em uma sessão já preparada.

```powershell
./tools/windows/Run-NativeTest.ps1 -Variant oak25snapshot -Executable work/recomp/windows-mingw/oak-snapshot/fibers-snapshot.exe -PreviewProbe -ShaderCatalog oak-v1 -Seconds 600 -PrepareOnly
```

## Histórico de oak24preview · não repetir o teste de F8

Referências [#1](https://github.com/dgpalmeida/recomp-fable/issues/1), [#11](https://github.com/dgpalmeida/recomp-fable/issues/11) e [#13](https://github.com/dgpalmeida/recomp-fable/issues/13). A etapa 1 segue aberta.

## Evidências e hipótese de desempenho

Em oak23catalog, a amostra estimada entre os quadros 702 e 12267 durou 388,584 s. Inclui interações. A média de produção foi de 29,76 FPS, com p99 de 45,17 ms e cinco intervalos acima de 100 ms. A janela teve doze acima de 100 ms. Os 19 intervalos após múltiplos de 600 variaram de 86,33 a 105,38 ms, mediana de 89,76 ms. Em oak22buffer a mediana foi de 89,95 ms. O catálogo terminou no quadro 244, antes do sinal de Oakvale. Os 123 binários foram aceitos. As quatro compilações registradas ocorreram fora do desenho, sem espera ou omissão relatada.

O relatório extenso do OpenGL percorre as tabelas e formata as estatísticas a cada 600 quadros. Já o contador do kernel usa 600 interrupções de vídeo, aproximadamente 10 s a 60 Hz. A 30 FPS, 600 quadros do jogo levam cerca de 20 s. Em oak24preview o relatório longo fica restrito ao modo detalhado. O contador ainda reinicia e os alertas de shaders continuam ativos. Comparar contra oak23catalog, com o mesmo conjunto inicial de programas. A build oak21gl permanece como controle independente.

O intervalo de 938,89 ms no quadro 3450 não coincide com um múltiplo de 600. O log próximo contém esvaziamento do áudio, atraso de USB e pedidos de 25 e 30 FPS. O observador viu o primeiro pedido 238 ms depois do quadro 3450. O buffer atrasa as mensagens. Não atribuir a pausa à mudança de frequência sem medir a transição na origem.

## Prévias de Ursinho e Chocolates

As duas capturas têm texto e personagens visíveis. Confirmar na edição Xbox europeia a apresentação esperada do item. A [implementação do xemu](https://github.com/xemu-project/xemu/blob/master/hw/xbox/nv2a/pgraph/gl/texture.c) verifica compatibilidade de superfícies antes de usá-las como textura. O [Dolphin](https://github.com/dolphin-emu/dolphin/blob/master/Source/Core/VideoCommon/TextureCacheBase.cpp) verifica alterações na memória ao reaproveitar cópias de EFB. O [XRecomp](https://github.com/MisterAlex95/Xrecomp/blob/c34529a56a6ebc0fae2ab7c5d7122e1a30b77918/src/gpu/nv2a_gl.c) oferece caminhos alternativos para ler os alvos. Essas referências orientam o diagnóstico. Não identificam por si só a causa em Fable.

Na tela de recebimento, pressionar F8 uma vez e aguardar a sequência antes de avançar. O teste dura 24 quadros mais a restauração. Repetir no outro item. O launcher mantém a captura local. Os arquivos preview-N-M.bmp identificam a sequência N e o modo M. O log PREVIEW registra o quadro efetivamente copiado pela janela. Conferir esse número antes de associar as imagens aos registros GPUSIG, pois a apresentação é assíncrona.

| M | Variação por seis quadros | Se a prévia voltar |
| --- | --- | --- |
| 0 | Padrão | Conferir a referência e a duração da animação |
| 1 | Leitura pela memória em vez de amostragem direta | Restringir a cópia aos alvos incompatíveis |
| 2 | Preservar dados antes da troca de layout | Verificar passo de linha e organização dos texels |
| 3 | Suspender invalidações de framebuffer | Rever descarte de cor e profundidade e retângulos de limpeza |

Se nenhuma prévia voltar, comparar sequências de desenho, máscara de cor, alfa e profundidade com a referência. A ordem pode influenciar o estado acumulado. Confirmar qualquer melhora isoladamente em nova partida antes de adotar a correção. Excluir o diagnóstico com F8 e suas leituras de volta das medições de fluidez. Fazer primeiro dois minutos sem F8.

## Reprodução local

Requer os objetos, ferramentas e dados privados do projeto. A build deriva de oak22buffer e usa o [catálogo de shaders](shaders.md). Em uma nova preparação, usar um identificador de sessão livre. A sessão oak24preview já foi preparada. Omitir a preparação quando ela já existir.

```powershell
$py = './work/toolchain/python/tools/python.exe'
$b = 'work/recomp/windows-mingw'
& $py tools/windows/build-catalog.py --preview
./tools/windows/Run-NativeTest.ps1 -Variant oak24preview -Executable "$b/oak-preview/fibers-preview.exe" -PreviewProbe -ShaderCatalog oak-v1 -Seconds 600 -PrepareOnly
```

Após combinar com o jogador, usar a mesma linha do launcher sem -PrepareOnly. Analisar frames.csv com summarize-run.py --oakvale e --oakvale-full. Não reconstruir o executável entre preparo e teste. O teste isolado test-preview.c verificou 8 combinações de flags, 32 pedidos de captura, preservação do rastreamento externo e restauração. Não valida o desenho real.

## Limpeza local

Removida somente a subpasta game de oak23catalog depois de conferir os 428 arquivos por caminho, tamanho e SHA-256 com oak19quietB/game. Inventário mantido na sessão. A cópia ocupava 3.478.432.803 bytes. Foram removidos também test.exe, test.o e live.exe do microteste io-bench, 128.283 bytes, mantendo fontes e medições. A nova sessão tem sua própria cópia de teste. O volume removido não representa ganho líquido de espaço. Ferramentas portáteis mantidas para builds e verificações. Nenhum dado do jogo, save, log bruto ou captura privada faz parte desta publicação.
