"""Entrada de `python -m support_api`."""

import logging
import sys

import uvicorn

from support_api.app import create_app
from support_api.knowledge.loader import KnowledgeBaseError, load_knowledge_base
from support_api.settings import load_settings


def main() -> None:
    settings = load_settings()
    try:
        # A aplicação lê a base de novo ao subir. Aqui é só para o erro sair sem traceback.
        load_knowledge_base(settings.rag_knowledge_base_path)
    except KnowledgeBaseError as error:
        sys.exit(str(error))
    logging.basicConfig(format="%(levelname)s: %(name)s: %(message)s")
    logging.getLogger("support_api").setLevel(logging.INFO)
    # Porta fixa: o proxy do front aponta para ela. O prazo impede que um stream aberto trave o
    # encerramento.
    uvicorn.run(create_app(settings), host="127.0.0.1", port=5080, timeout_graceful_shutdown=5)


if __name__ == "__main__":
    main()
