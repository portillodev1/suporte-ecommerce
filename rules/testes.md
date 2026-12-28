# Testes

Para toda mudança de comportamento. Quem decide se está pronto é o comando, não a sua leitura do código.

## Regras

- **Toda mudança de comportamento vem com teste.** Escreva antes, e veja falhar pelo motivo certo.
- **O teste sai do critério da spec**, não do código. Confira o valor que a spec define, não só que "funcionou".
- **Não apague, pule ou enfraqueça um teste para fazer passar.** Se o teste está errado, diga no PR qual, por quê e o que ele deixou de conferir.
- **Prove que o teste detecta o erro.** Em uma cópia fora do repositório, quebre o código e confirme a falha. Mutante que sobrevive vira teste novo.
- **Nenhum teste acessa o Ollama nem a rede externa.** O `conftest.py` bloqueia; use os fakes de `backend/tests/fakes.py`.
- **Teste que espera algo tem prazo.** Um teste de vazamento de conexão já travou a suíte em vez de falhar.
- O teste novo cobre sucesso, borda e erro. Teste que passa com qualquer resposta não conta.

## Onde fica e como rodar

| O que mudou | Onde fica o teste | Durante o trabalho |
| --- | --- | --- |
| Back-end | `backend/tests/<módulo>/` | `uv run --directory backend pytest tests/<módulo>` |
| Front-end | ao lado do arquivo, `*.spec.ts` | `cd frontend && npm test -- --no-watch` |
| Scripts, eval e specs | `scripts/*.test.mjs` | `node --test 'scripts/*.test.mjs'` |
| Tudo, antes do PR | - | `scripts/check.sh all` |

O gate leva cerca de 20 s. O `pip-audit` precisa de rede. A cobertura mínima do back-end é de 90%, com ramos; ela não substitui a conferência de cada critério.

## O que o gate não vê

- Qualidade da resposta: só o eval, com o Ollama real. Veja [base e RAG](base-e-rag.md).
- A tela de verdade: abra a página em 1280 e 375 px quando mudar `frontend/`, e use só o teclado.
- O que ficou sem teste vai escrito no PR.

## Quando falhar

1. Leia a mensagem inteira. O gate mostra a saída só do que falhou.
2. Corrija a causa. Aumentar prazo ou repetir até passar não é correção.
3. Após 3 tentativas sem sucesso, pare e descreva o bloqueio no PR (rascunho).
