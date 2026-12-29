# Recomp Fable

- A cada nova build de teste, publicar o arquivo em `Recomp/testes/PC` ou `Recomp/testes/Switch` com `tools/publish_test.py`. Manter só a versão atual e a imediatamente anterior por plataforma em `Recomp/backup`. Conferir os hashes antes de descartar executáveis mais antigos. Repetir a mesma build não deve rotacionar o backup. Não apagar fontes, objetos necessários à recompilação, mídia, saves, traduções ou registros de teste. Manter os binários fora do Git.

- Consulte a [issue central](https://github.com/dgpalmeida/recomp-fable/issues/9) e [docs/meta.md](docs/meta.md) ao retomar o projeto.
- Use GitHub Issues como registro contínuo das tarefas e metas. Reutilize a issue correspondente, registre testes e decisões relevantes e vincule novas tarefas à etapa afetada. Siga [CONTRIBUTING.md](CONTRIBUTING.md).
- Ao atualizar o repositório, mencione as issues relacionadas e confira se a documentação corresponde ao que foi medido. Feche uma etapa somente depois da validação.
- Preserve os dados originais, as versões de referência, as traduções e os saves. Combine os testes interativos com o usuário.
