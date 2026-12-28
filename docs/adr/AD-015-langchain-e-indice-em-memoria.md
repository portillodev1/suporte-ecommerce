# AD-015: LangChain e índice em memória

- **Status**: aceito
- **Data**: 2026-12-27
- **Decisores**: agente, em modo autônomo (AD-001)

## Contexto

A aplicação precisa trocar de provedor de modelo, usar fakes nos testes e buscar por proximidade em 12 documentos. O PLANO pede banco em memória, sem infraestrutura.

## Decisão

Usar `langchain-core` e `langchain-ollama`, com o `InMemoryVectorStore`. `BaseChatModel` e `Embeddings` são o ponto de troca: não se cria abstração própria sobre eles.

## Alternativas consideradas

- **Cliente `ollama` oficial:** o mais enxuto. Exigiria escrever as interfaces de troca e a busca vetorial.
- **ChromaDB:** 28 dependências diretas, entre elas `kubernetes`, `grpcio` e `onnxruntime`, para 12 documentos. Não resolve o chat.

## Consequências

- **Positivas**: troca de provedor e nota de cosseno já prontas, sem servidor de banco.
- **Negativas**: mais dependências; o rastreamento do LangSmith precisa ser desligado, para a conversa não sair da máquina; um stream cortado parece completo. O índice é refeito a cada início e só serve a um processo.
- **A acompanhar**: o `orjson` está excluído por falhas de memória sem correção. Rever quando sair versão nova.

## Fontes

- [Opções para a camada de IA](../../.specs/features/suporte-rag/design.md#opções-para-a-camada-de-ia), [Armadilhas](../../.specs/features/suporte-rag/design.md#armadilhas-leitura-obrigatória-para-t1-t4-t6-e-t9) e [versões](../../.specs/features/suporte-rag/design.md#versões-verificadas-em-2026-12-27) no design.
- [PLANO](../../PLANO.md#stack), seção Stack.
