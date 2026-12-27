# AD-006: FAQ sem Ollama e indexação que tenta de novo

- **Status**: aceito
- **Data**: 2026-12-27
- **Decisores**: agente, em modo autônomo (AD-001). A spec marca a escolha como não confirmada pelo dono

## Contexto

A FAQ e o chat saem dos mesmos documentos, mas só o chat precisa do Ollama. O PLANO exige 503 apenas em `/health/ready` e `/api/chat`. A pessoa pode abrir a API antes do Ollama, ou o contrário.

## Decisão

A base é lida e validada antes de a API subir. `GET /api/faq` responde sempre que a API está no ar. O indexador roda em segundo plano e tenta de novo a cada `SUPPORT_OLLAMA_RETRY_SECONDS` (padrão de 10 s) até ficar pronto.

## Alternativas consideradas

Não registrado. A spec só anota a vantagem de não precisar reiniciar a API.

## Consequências

- **Positivas**: a ordem de abrir a API e o Ollama não importa; documento inválido aparece na hora, com arquivo e regra.
- **Negativas**: documento inválido impede a API inteira de subir, inclusive a FAQ. Depois de pronta, a API não vigia o Ollama: se ele cai, `/health/ready` continua 200 e o chat falha.
- **A acompanhar**: trocar o modelo de embedding sem mudar o nome exige reiniciar a API.

## Fontes

- [Premissas da spec](../../.specs/features/suporte-rag/spec.md#assumptions--open-questions), IDX-03 a IDX-06 e FAQ-01.
- [indexing no design](../../.specs/features/suporte-rag/design.md#indexing-t4) e [saúde](../../.specs/features/suporte-rag/design.md#saúde).
