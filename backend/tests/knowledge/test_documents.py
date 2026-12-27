"""Documentos reais da pasta knowledge-base, conferidos com a tabela de fatos do design."""

import re
from pathlib import Path

import pytest

from support_api.knowledge.loader import load_knowledge_base
from support_api.settings import Settings

FOLDER: Path = Settings.model_fields["rag_knowledge_base_path"].default
BASE = load_knowledge_base(FOLDER)

CATEGORIES = {
    "devolucao": "Trocas e devoluções",
    "troca": "Trocas e devoluções",
    "reembolso": "Trocas e devoluções",
    "frete-prazos": "Entrega",
    "rastreamento": "Entrega",
    "cancelamento": "Pedidos",
    "pagamento": "Pedidos",
    "garantia-defeito": "Trocas e devoluções",
    "cupons": "Pedidos",
    "conta-senha": "Conta e privacidade",
    "privacidade": "Conta e privacidade",
    "canais-horarios": "Atendimento",
}

# Trechos exatos que levam cada fato da tabela.
FACTS = {
    "devolucao": [
        "devolver o produto em até 7 dias corridos após o recebimento",
        "sem sinais de uso e com a embalagem",
        "O frete de retorno é grátis",
        "quem comprou precisa fazer o pedido de devolução",
        "O reembolso também vai para quem comprou",
    ],
    "troca": [
        "trocar em até 30 dias corridos após o recebimento",
        "A primeira troca é grátis",
        "o frete das trocas seguintes é por sua conta",
        "Quem ganhou o presente pode pedir a troca de tamanho ou cor. Basta ter o número do pedido",
    ],
    "reembolso": [
        "Quando o produto devolvido chega à loja, a análise leva até 3 dias úteis",
        "Pix: em até 2 dias úteis",
        "Boleto: por depósito em conta, em até 5 dias úteis",
        "Cartão: o estorno aparece em até 2 faturas",
    ],
    "frete-prazos": [
        "Espírito Santo): de 2 a 5 dias úteis",
        "Rio Grande do Sul): de 4 a 8 dias úteis",
        "Distrito Federal): de 4 a 8 dias úteis",
        "Sergipe): de 6 a 12 dias úteis",
        "Tocantins): de 6 a 12 dias úteis",
        "O frete é grátis em compras a partir de R$ 199",
        "Não fazemos entregas em outros países",
    ],
    "rastreamento": [
        "código de rastreamento por e-mail em até 1 dia útil após o envio",
        "atualizadas em até 48 horas",
        "São feitas três tentativas de entrega",
    ],
    "cancelamento": [
        "Enquanto o pedido não foi enviado, o cancelamento é grátis",
        'Acesse "Meus pedidos"',
        "recusar a entrega quando o pedido chegar",
        "pedir a devolução em até 7 dias corridos após o recebimento",
    ],
    "pagamento": [
        "Pix, boleto ou cartão",
        "até 6 vezes sem juros",
        "pelo menos R$ 50",
        "O código Pix vale 30 minutos",
        "O boleto vence em 2 dias úteis",
    ],
    "garantia-defeito": [
        "Produtos duráveis, feitos para uso prolongado, têm garantia de 90 dias corridos após o "
        "recebimento",
        "resolve o problema em até 30 dias corridos",
        "o frete é por conta da loja",
    ],
    "cupons": [
        "Cada pedido aceita um cupom",
        "Um cupom não acumula com outro",
        "não para o frete",
        "Na sua primeira compra, use o cupom BEMVINDO10 e ganhe 10% de desconto",
    ],
    "conta-senha": [
        "O link vale 30 minutos",
        "A troca de e-mail é feita pelo atendimento",
    ],
    "privacidade": [
        "não guarda o número completo do seu cartão",
        "responde ao pedido em até 15 dias corridos",
        "A loja não vende seus dados",
    ],
    "canais-horarios": [
        "atendimento@lojaexemplo.example",
        "A resposta chega em até 1 dia útil",
        "segunda a sexta, das 9h às 18h",
        "sábado, das 9h às 13h",
        "não atende por telefone e não tem loja física",
    ],
}

# Todo prazo e valor de cada documento. Um número fora daqui muda um fato ou cria outro.
AMOUNT = re.compile(
    r"(?:\d+ a )?\d+ (?:dias? (?:úteis|útil|corridos)|\w+)|R\$ \d+|\d+%|\d+h|\d+(?=\W)"
)
AMOUNTS = {
    "devolucao": {"7 dias corridos", "3 dias úteis", "30 dias corridos", "90 dias corridos"},
    "troca": {"30 dias corridos", "7 dias corridos"},
    "reembolso": {"3 dias úteis", "2 dias úteis", "5 dias úteis", "2 faturas"},
    "frete-prazos": {"2 a 5 dias úteis", "4 a 8 dias úteis", "6 a 12 dias úteis", "R$ 199"},
    "rastreamento": {"1 dia útil", "48 horas"},
    "cancelamento": {
        "7 dias corridos",
        "2 dias úteis",
        "5 dias úteis",
        "2 faturas",
        "3 dias úteis",
    },
    # R$ 150 em 3 vezes e R$ 300 em 6 vezes são exemplos da parcela mínima de R$ 50.
    "pagamento": {
        "6 vezes",
        "3 vezes",
        "R$ 50",
        "R$ 150",
        "R$ 300",
        "30 minutos",
        "2 dias úteis",
    },
    "garantia-defeito": {"90 dias corridos", "30 dias corridos", "7 dias corridos"},
    "cupons": {"10%", "R$ 199"},
    "conta-senha": {"30 minutos"},
    "privacidade": {"15 dias corridos"},
    "canais-horarios": {"1 dia útil", "9h", "18h", "13h"},
}


def read(document_id: str) -> str:
    return (FOLDER / f"{document_id}.md").read_text(encoding="utf-8")


def test_base_has_the_12_documents_in_design_order_with_their_categories() -> None:
    assert list(dict.fromkeys(chunk.document_id for chunk in BASE.chunks)) == list(CATEGORIES)
    categories = {item.document_id: item.category for item in BASE.faq}
    assert list(categories.items()) == list(CATEGORIES.items())


@pytest.mark.parametrize("document_id", CATEGORIES)
def test_document_has_fictional_notice(document_id: str) -> None:
    assert "> Conteúdo fictício, criado para demonstração." in read(document_id)


@pytest.mark.parametrize(
    ("document_id", "fact"), [(name, fact) for name, facts in FACTS.items() for fact in facts]
)
def test_document_states_canonical_fact(document_id: str, fact: str) -> None:
    assert fact in read(document_id)


@pytest.mark.parametrize("document_id", CATEGORIES)
def test_document_has_only_canonical_amounts(document_id: str) -> None:
    # Os marcadores de lista numerada ("1. ") não são prazo nem valor.
    text = re.sub(r"^\d+\. ", "", read(document_id), flags=re.MULTILINE)
    text = text.replace("BEMVINDO10", "")

    assert set(AMOUNT.findall(text)) == AMOUNTS[document_id]


def test_documents_use_only_the_canonical_email() -> None:
    text = "".join(read(document_id) for document_id in CATEGORIES)

    assert set(re.findall(r"\S+@[\w.]*\w", text)) == {"atendimento@lojaexemplo.example"}
