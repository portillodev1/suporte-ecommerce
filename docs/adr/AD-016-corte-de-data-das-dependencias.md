# AD-016: Dependências com data de corte

- **Status**: aceito
- **Data**: 2026-12-27
- **Decisores**: agente, em modo autônomo (AD-001)

## Contexto

As bibliotecas de IA mudam rápido, e uma atualização pode quebrar a aplicação. O design lista isso como risco.

## Decisão

O `uv.lock` é versionado e o `pyproject.toml` fixa `exclude-newer`. Só entram pacotes com algumas semanas de publicação. Correção de segurança mais nova avança a data, com justificativa no PR. Os MCPs do `.mcp.json` seguem a mesma data.

## Alternativas consideradas

Não registrado.

## Consequências

- **Positivas**: instalação igual em toda máquina e no CI, e nenhum pacote recém-publicado entra sozinho.
- **Negativas**: correção de segurança recente não chega sem alguém avançar a data. O `pip-audit` avisa, mas pede rede.
- **A acompanhar**: a data tem horário e fuso (`2026-12-02T00:00:00Z`). Só com o dia, ela valia no fuso de cada máquina, e o CI recusou o `uv.lock`.

## Fontes

- [Versões](../../.specs/features/suporte-rag/design.md#versões-verificadas-em-2026-12-27) e [riscos](../../.specs/features/suporte-rag/design.md#risks--concerns) no design.
- Correção do fuso: commit `d50ef22`.
