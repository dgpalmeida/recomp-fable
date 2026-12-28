# Meta do Recomp Fable

Levar a edição europeia de Xbox de *Fable: The Lost Chapters* ao Switch 1, mantendo uma versão de referência no Windows. Escopo de idioma limitado a PT-BR e inglês.

**[Etapa atual · 1 de 8](https://github.com/dgpalmeida/recomp-fable/issues/1)** · [Acompanhar todas as etapas no GitHub](https://github.com/dgpalmeida/recomp-fable/issues/9)

Registrar tarefas e decisões nas [Issues](https://github.com/dgpalmeida/recomp-fable/issues). Atualizar esta página depois de cada validação. Registrar a versão, a medição, o resultado percebido e as pendências na [retomada](retomada.md).

**Prioridade de engenharia** · Antecipar o [diagnóstico de compilação e memória do Switch](switch.md) da etapa 6 em paralelo à etapa 1. Manter os critérios de validação das oito etapas.

| Etapa | Objetivo | Como validar | Estado |
| --- | --- | --- | --- |
| [1](https://github.com/dgpalmeida/recomp-fable/issues/1) | Eliminar travadas recorrentes | Repetir a rota de Oakvale, verificar se os picos periódicos desapareceram no jogo e na janela e confirmar a fluidez com Doug. | Em teste |
| [2](https://github.com/dgpalmeida/recomp-fable/issues/2) | Estabilizar 30 FPS | Verificar intervalos próximos de 33,3 ms durante movimentação, câmera e interação, sem alterar a velocidade do jogo, o áudio ou os comandos. | Pendente |
| [3](https://github.com/dgpalmeida/recomp-fable/issues/3) | Corrigir a inicialização do controle | Testar controle e teclado desde o menu em aberturas consecutivas, sem reiniciar para recuperar a entrada. | Pendente |
| [4](https://github.com/dgpalmeida/recomp-fable/issues/4) | Finalizar PT-BR e inglês | Alternar os bancos, conferir interface, acentos, ícones, falas e legendas após reiniciar e carregar um save. | Pendente |
| [5](https://github.com/dgpalmeida/recomp-fable/issues/5) | Preparar modificações externas | Carregar uma textura de teste, desativá-la e recuperar a original sem modificar os arquivos do jogo. | Pendente |
| [6](https://github.com/dgpalmeida/recomp-fable/issues/6) | Iniciar o port para Switch | Gerar um .nro reproduzível e verificar inicialização, leitura dos dados, vídeo, áudio e entrada. | Em planejamento |
| [7](https://github.com/dgpalmeida/recomp-fable/issues/7) | Validar no Switch 1 | Testar no aparelho em modo portátil, medir memória e tempo de quadro, conferir saves e comandos e comparar com o Windows. | Pendente |
| [8](https://github.com/dgpalmeida/recomp-fable/issues/8) | Melhorar os gráficos opcionalmente | Comparar um pacote gráfico ligado e desligado, medir o custo no PC e no console e preservar o modo original. | Pendente |

## Comparação em Oakvale · 28/12/2026

O recorte automático com `--oakvale` reproduziu os flips 800 a 2341 da referência e selecionou 794 a 2400 na nova partida. Doug considerou o jogo praticamente jogável, com quedas pequenas. As rotas manuais podem variar.

Na [oak25snapshot](oak26.md), a amostra de 236,406 s teve 29,91 FPS e p99 de produção de 46,35 ms. Nenhum dos 11 intervalos após múltiplos de 600 superou 50 ms. Ainda houve três pausas acima de 100 ms na produção e sete na janela. A oak26depth segue disponível como controle em 4:3. [Investigação de shaders](shaders.md).

Na [oak27wide](switch.md), 29,76 FPS por 62,703 s, com três pausas de produção acima de 100 ms. Preservar a câmera ampla, corrigir o texto esticado e investigar o ursinho invisível.

| Indicador em Oakvale | oak19quietB | oak20kernel |
| --- | ---: | ---: |
| Duração | 53,90 s | 54,00 s |
| FPS médio | 28,59 | 29,74 |
| Tempo de quadro no percentil 99 | 111,90 ms | 47,08 ms |
| Maior intervalo entre quadros | 235,04 ms | 168,24 ms |
| Intervalos acima de 100 ms no jogo | 19 | 3 |
| Intervalos acima de 100 ms por minuto no jogo | 21,15 | 3,33 |
| Inícios desses intervalos na faixa de 200 ms mais frequente do ciclo de 2 s | 16 de 19 | 2 de 3 |
| Intervalos acima de 250 ms no jogo | 0 | 0 |
| Intervalos acima de 100 ms no retorno da janela | 28 | 7 |

Na etapa 8, [avaliar 60 FPS opcionais no PC](https://github.com/dgpalmeida/recomp-fable/issues/10) mantendo 30 FPS como padrão. Validar a velocidade da simulação, os comandos, a física e a sincronização do áudio.

### Escopo do Switch 1 em 28/12/2026

Comparar [câmera 16:9 e conteúdo 4:3](tela-switch.md) na [issue de enquadramento](https://github.com/dgpalmeida/recomp-fable/issues/14). A resolução interna é independente da proporção exibida. A integração com o console e a validação de desempenho estão pendentes.

O PC pode continuar com o atalho de Oakvale. No Switch, validar a abertura normal sem save prévio, logos, intro XMV com áudio, menus, novo jogo, gravação, retomada e campanha até os créditos em PT-BR e inglês. Primeiro ensaio técnico previsto no [Eden](https://git.eden-emu.dev/eden-emu/eden/) para Windows com um NRO de diagnóstico. A etapa 1 continua em andamento.

Na [pesquisa de resolução dinâmica](https://github.com/dgpalmeida/recomp-fable/issues/12), comparar perfis fixos e ajuste por tempo de GPU a 30 FPS com clocks padrão. Testar no aparelho em modo portátil, na TV e durante a troca de modo. As faixas propostas ainda precisam de medições.

## Organização local

- O código de preparação e análise fica em [tools/windows](../tools/windows/). Os binários, dados privados e medições ficam em `work/`, fora do Git.
- Preservar a mídia e a extração de origem, os saves, as traduções, os objetos de compilação em uso e as pastas referenciadas pelos scripts. A pasta `game` de um teste pode ser uma junção para dados compartilhados.
- A referência jogável é `oak19quietB`. As cópias antigas de `game` em `oak17o2`, `oak18smooth` e `oak19quiet` eram idênticas à referência e foram removidas em 26/12/2026. Cada pasta manteve um inventário SHA-256, os registros e os saves. O cache de shaders de `oak17o2` continua em uso.
