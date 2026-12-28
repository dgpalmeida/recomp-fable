# Shaders de Fable · PC e Switch

## Teste local de Oakvale em 28/12/2026

O catálogo `oak-v1` reúne 123 programas de oak20kernel e oak22buffer. As sessões herdaram 115 binários, portanto a presença nas duas listas não comprova uso nas duas partidas. O gerador prioriza dois programas observados na abertura e depois os presentes em mais listas. A combinação por região depende das sessões selecionadas.

Na RTX 3060 Ti com OpenGL 3.3 NVIDIA 621.47, os 123 programas passaram nos dois caminhos em contexto oculto. As duas execuções levaram 40,45 e 39,82 ms com binários e 2950,01 e 2926,80 ms com GLSL. O teste mede chamadas de criação e vínculo até a consulta de estado, sem leitura de disco, desenho ou limpeza do cache interno do driver. O pacote sem binários também vinculou 123 fontes. Esses tempos não medem FPS.

O perfil experimental oak23catalog deriva de oak22buffer. Após a abertura tenta um binário a cada dois quadros. Quando o monitor observa Oakvale.wma, passa a até quatro por quadro se ainda houver fila. O sinal pode chegar tarde devido ao buffer do log. A cada lote o carregador verifica o orçamento de 1 ms entre chamadas, sem interromper uma chamada em curso. O log CATALOG registra o maior lote, carregados e rejeitados. A compilação assíncrona existente continua separada. A ordenação e o sinal passaram em testes isolados.

Para reconstruir, usar nomes novos para o catálogo e a sessão. Acrescentar `--sources-only` ao gerador para excluir binários de PC. A lista resultante usa o formato OpenGL desktop e ainda requer adaptação ao backend do Switch.

```powershell
$py = './work/toolchain/python/tools/python.exe'
& $py tools/windows/shader-catalog.py oak-v2 oakvale oak20kernel oak22buffer
& $py tools/windows/check-shaders.py oak-v2
& $py tools/windows/build-catalog.py
./tools/windows/Run-NativeTest.ps1 -Variant oakCatalogRepeat -Executable work/recomp/windows-mingw/oak-catalog/fibers-catalog.exe -ShaderCatalog oak-v2 -Seconds 600 -PrepareOnly
```

Combinar a partida antes de retirar `-PrepareOnly`. Comparar com oak22buffer no mesmo percurso e separar os picos a cada 600 quadros do custo de carregar shaders. Para isolar o efeito da ordem, repetir oak22 com o mesmo conjunto de 123 programas via `-ShaderSeed` de uma sessão encerrada sem novas entradas. Não substituir as referências.

## Estratégia proposta

Preparar os efeitos conhecidos antes da primeira utilização, por região. Guardar o que aparecer durante a partida e reduzir o trabalho durante a exploração. Tratar a instalação inicial, a troca de região e a partida com cache já preenchido como cenários diferentes.

| Momento | Trabalho |
| --- | --- |
| Abertura | Priorizar interface, menus e efeitos frequentes. Validar o cache do dispositivo. |
| Carregamento | Preparar os programas conhecidos da área de destino. Medir o custo por lote e o tempo extra de carregamento. |
| Exploração | Registrar combinações inéditas, compilar em segundo plano onde houver suporte e evitar saltos visuais. |
| Próxima partida | Reutilizar fontes e binários válidos. Recompilar quando o gerador, o driver ou o formato exigir. |

O [Unleashed Recompiled](https://github.com/hedge-dev/UnleashedRecomp#asynchronous-shader-compilation) antecipa a preparação de pipelines no carregamento de recursos. Para Fable, levantar as combinações por área antes de definir o conjunto comum. O catálogo de Oakvale não cobre a campanha.

## O que o Windows já faz

O código local de XRecomp em `src/gpu/nv2a_gl.c` usa `programs.list` para guardar fontes GLSL e referências aos programas de vértice. Os arquivos `.bin` contêm os programas vinculados pelo driver. O aquecimento atual processa até quatro binários por quadro. Na configuração KHR observada, um desenho pode esperar até 4 ms por um programa novo e ser omitido se ainda não estiver pronto. Medir também lotes omitidos, mesmo quando o FPS é alto.

O formato do binário e o driver podem mudar. A [documentação do OpenGL](https://wikis.khronos.org/opengl/Program_Pipeline_Object) recomenda um caminho alternativo quando o binário é rejeitado. Regenerar a partir das fontes ou dos estados de renderização originais, sem descompilar os binários do PC.

O launcher usa uma sessão de origem fixa para manter comparações reproduzíveis. Para testar reaproveitamento, passar `-ShaderSeed oak20kernel` ao preparar uma variante nova. Isso copia a lista e os binários juntos, preservando a origem. Evitar misturar arquivos de listas diferentes por simples concatenação.

Para conferir metadados, tamanhos e conjuntos de binários de sessões encerradas, executar na raiz.

```powershell
$r = 'work/recomp/windows-mingw/nv2a-wait-01'
& ./work/toolchain/python/tools/python.exe tools/windows/shader-inventory.py "$r/oak17o2" "$r/oak20kernel" "$r/oak22buffer"
```

O inventário verifica a estrutura dos arquivos do OpenGL desktop v1. Somente a carga pelo driver confirma a aceitação dos binários. Preservar os arquivos de shader nos dados locais.

## Caminhos para o Switch

1. Prototipar com [OpenGL e Mesa](https://github.com/switchbrew/switch-examples/tree/master/graphics/opengl), adaptando a geração das fontes e verificando extensões e formatos no aparelho. Recriar o cache no dispositivo se houver suporte. Não presumir compilação paralela, carregamento de binários ou custo por lote iguais aos do PC.
2. Avaliar [deko3d](https://github.com/devkitPro/deko3d/blob/master/Primer.md) separadamente. Ele exige código nativo em DKSH. O [uam](https://github.com/devkitPro/uam) pode gerar esses módulos durante o preparo no PC a partir de fontes compatíveis. Antes de adotar esse caminho, definir como atender combinações ainda desconhecidas, por exemplo com um programa genérico pré-compilado. A integração exige adaptações do renderizador.
3. Decidir com medições de tempo de inicialização, tempo de troca de região, memória máxima, p99, compilações, lotes omitidos e falhas visuais no console. Comparar o mesmo percurso com cache vazio e preenchido. Não extrapolar o uso de memória do tamanho dos arquivos em disco.
