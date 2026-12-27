"""API de suporte da Loja Exemplo."""

import os

# O langchain-core enviaria as conversas ao LangSmith se o terminal tivesse o rastreamento ligado.
# Fica aqui porque este arquivo roda antes de qualquer módulo do pacote importar o LangChain.
for _name in (
    "LANGSMITH_TRACING",
    "LANGSMITH_TRACING_V2",
    "LANGCHAIN_TRACING",
    "LANGCHAIN_TRACING_V2",
):
    os.environ[_name] = "false"
