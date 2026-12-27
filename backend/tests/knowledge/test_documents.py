"""Documentos reais da pasta knowledge-base, conferidos com a tabela de fatos do design."""

import re
from pathlib import Path

import pytest

from support_api.knowledge.loader import load_knowledge_base
from support_api.knowledge.models import FaqItem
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
        "trocar em até 30 dias corridos após o recebimento, o que dá cerca de 1 mês",
        "O prazo é contado em dias, a partir da entrega do pedido",
        "Se você pedir a troca depois de 30 dias corridos, ela está fora do prazo",
        "Em calçados, o tamanho é o número: mudar a numeração do mesmo modelo é troca de tamanho",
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
        "recebimento, o que dá cerca de 3 meses",
        "O prazo é contado em dias, a partir da entrega do pedido",
        "Se o defeito aparecer depois de 90 dias corridos, o produto está fora da garantia",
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

# Fatos que precisam estar na própria seção, porque outra parte do documento também os traz.
SECTION_FACTS = {
    ("troca", "Recebi o item errado por engano da loja"): [
        # O ponto final barra condição acrescentada no fim da regra.
        "A loja enviou outro produto, outro número, outro tamanho ou outra cor, diferente do "
        "pedido?",
        "Avise em até 30 dias corridos após o recebimento, pelo e-mail "
        "atendimento@lojaexemplo.example ou pelo chat com atendentes humanos, e informe o número "
        "do pedido.",
        "A loja paga o frete de ida e volta, e essa troca não gasta a sua primeira troca grátis.",
        "Você não precisa ter a embalagem.",
        "Se não houver o item certo, a loja devolve o dinheiro.",
    ],
    ("troca", "Frete da troca"): [
        "Quando o produto tem defeito ou a loja envia o item errado, o frete é sempre por conta "
        "da loja.",
    ],
    ("devolucao", "Prazo e condições"): [
        "Você pediu um tamanho, uma cor ou um produto e a loja enviou outro? Então vale a regra do "
        "item errado, e não esta: avise em até 30 dias corridos após o recebimento.",
        "A loja paga o frete de ida e volta, e você não precisa ter a embalagem.",
        "O produto deve voltar sem sinais de uso e com a embalagem.",
    ],
    ("devolucao", "Se o prazo de devolução já passou"): [
        "avisar que a loja enviou o item errado, em até 30 dias corridos após o recebimento.",
    ],
    ("garantia-defeito", "Produto que chegou quebrado"): [
        "chegou todo quebrado, rachado ou amassado, fale com o atendimento",
        "Escreva para atendimento@lojaexemplo.example",
        "Informe o número do pedido, conte o que aconteceu e, se puder, mande fotos",
        "A loja resolve em até 30 dias corridos após a sua solicitação e paga o frete.",
        "Já jogou fora a caixa ou a embalagem? Isso não tira o seu direito.",
    ],
    ("garantia-defeito", "Como acionar a garantia"): [
        "Se o produto está quebrado ou com defeito, a falta da embalagem não tira o seu direito.",
    ],
    ("frete-prazos", "Pedido atrasado"): [
        "O pedido está atrasado quando passa o último dia útil do prazo da sua região, contado da "
        "confirmação do pagamento.",
        "Nesse caso, escreva para atendimento@lojaexemplo.example e informe o número do pedido.",
    ],
    ("canais-horarios", "Atendimento por chat"): [
        "O chat com atendentes humanos não fica nesta página.",
        "Aqui, você fala com o assistente virtual, que não consulta pedidos.",
        "Daqui, o caminho é o e-mail: escreva para atendimento@lojaexemplo.example e informe o "
        "número do pedido.",
        "segunda a sexta, das 9h às 18h;",
        "sábado, das 9h às 13h.",
        "No domingo, não há atendimento por chat.",
    ],
    ("canais-horarios", "O que informar no contato"): [
        "O assistente virtual não consulta pedidos e não consegue ver o seu, mesmo com o número.",
        "Escreva para atendimento@lojaexemplo.example e informe o número do pedido.",
    ],
    ("canais-horarios", "Loja física na sua cidade"): [
        "Vocês têm loja física na minha cidade? Não. A Loja Exemplo não tem loja em nenhuma cidade",
        "nem um lugar para ver ou experimentar os produtos antes da compra",
        "As vendas são só on-line",
    ],
}

# Texto inteiro das seções com regra aprovada pelo dono: uma frase a mais já muda a regra.
SECTION_TEXTS = {
    ("frete-prazos", "Pedido atrasado"): (
        "Você comprou e o pedido ainda não chegou? O pedido está atrasado quando passa o último "
        "dia útil do prazo da sua região, contado da confirmação do pagamento. Nesse caso, escreva "
        "para atendimento@lojaexemplo.example e informe o número do pedido."
    ),
    ("garantia-defeito", "Produto que chegou quebrado"): (
        "Se o eletrodoméstico, o copo ou qualquer outro produto chegou todo quebrado, rachado ou "
        "amassado, fale com o atendimento. Escreva para atendimento@lojaexemplo.example ou chame "
        "no chat com atendentes humanos. Informe o número do pedido, conte o que aconteceu e, se "
        "puder, mande fotos.\n\n"
        "A loja resolve em até 30 dias corridos após a sua solicitação e paga o frete. Já jogou "
        "fora a caixa ou a embalagem? Isso não tira o seu direito."
    ),
    ("canais-horarios", "Atendimento por chat"): (
        "O chat com atendentes humanos não fica nesta página. Aqui, você fala com o assistente "
        "virtual, que não consulta pedidos. Daqui, o caminho é o e-mail: escreva para "
        "atendimento@lojaexemplo.example e informe o número do pedido.\n\n"
        "O chat com atendentes humanos funciona nestes horários:\n\n"
        "- segunda a sexta, das 9h às 18h;\n"
        "- sábado, das 9h às 13h.\n\n"
        "No domingo, não há atendimento por chat. O e-mail recebe mensagens a qualquer hora."
    ),
}

# Fatos que cada resposta da FAQ precisa trazer. Pergunta nova entra aqui.
FAQ_FACTS = {
    "devolucao-1": ["até 7 dias corridos após o recebimento", "sem sinais de uso", "embalagem"],
    "devolucao-2": ["Não. ", "o frete de retorno é grátis"],
    "devolucao-3": [
        "pedida por quem comprou, em até 7 dias corridos após o recebimento",
        "o reembolso vai para essa pessoa",
        "O prazo conta da entrega do pedido, não do dia em que você ganhou o presente",
        "a troca com o número do pedido",
    ],
    "troca-1": [
        "até 30 dias corridos após o recebimento, cerca de 1 mês",
        "Se você pedir depois disso, a troca está fora do prazo",
        "sem sinais de uso",
        "embalagem",
    ],
    "troca-2": [
        "A primeira troca é grátis",
        "A partir da segunda, o frete é pago por você, a não ser que a loja tenha "
        "enviado o item errado.",
    ],
    "troca-3": [
        "Sim. Peça o número do pedido",
        "até 30 dias corridos após o recebimento",
        "O prazo conta da entrega do pedido, não do dia em que você ganhou o presente",
    ],
    "troca-4": [
        "A troca é só de tamanho ou cor",
        "Em calçados, o tamanho é o número: mudar a numeração do mesmo modelo é troca de tamanho",
        "devolução em até 7 dias corridos após o recebimento",
    ],
    "reembolso-1": [
        "analisa o produto em até 3 dias úteis após a chegada",
        "No cancelamento antes do envio, não há análise",
        "Pix em até 2 dias úteis",
        "boleto por depósito em até 5 dias úteis",
        "cartão em até 2 faturas",
    ],
    "reembolso-2": [
        "Por depósito em conta, em até 5 dias úteis depois da análise do produto",
        "se você cancelou antes do envio, da confirmação do cancelamento",
    ],
    "reembolso-3": ["até 2 faturas"],
    "frete-prazos-1": [
        "Sudeste, de 2 a 5 dias úteis",
        "Sul e Centro-Oeste, de 4 a 8 dias úteis",
        "Nordeste e Norte, de 6 a 12 dias úteis",
    ],
    "frete-prazos-2": ["O frete é grátis em compras a partir de R$ 199"],
    "frete-prazos-3": ["Não. ", "só para endereços no Brasil"],
    "rastreamento-1": ["chega por e-mail em até 1 dia útil após o envio"],
    "rastreamento-2": ["até 48 horas"],
    "rastreamento-3": ["três tentativas de entrega"],
    "cancelamento-1": ["ainda não foi enviado", '"Meus pedidos"', "sem custo"],
    "cancelamento-2": [
        "recusar a entrega",
        "a devolução em até 7 dias corridos após o recebimento",
    ],
    "cancelamento-3": [
        "o Pix volta em até 2 dias úteis",
        "o boleto é devolvido por depósito em até 5 dias úteis",
        "o cartão é estornado em até 2 faturas",
    ],
    "pagamento-1": ["Pix, boleto e cartão", "até 6 vezes sem juros", "parcela mínima de R$ 50"],
    "pagamento-2": ["Em até 6 vezes sem juros no cartão", "pelo menos R$ 50"],
    "pagamento-3": ["O código Pix vale 30 minutos"],
    "pagamento-4": ["O boleto vence em 2 dias úteis"],
    "garantia-defeito-1": ["até 30 dias corridos", "paga o frete"],
    "garantia-defeito-2": ["até 30 dias corridos após a sua solicitação", "paga o frete"],
    "garantia-defeito-3": [
        "Para produtos duráveis, a garantia é de 90 dias corridos após o recebimento, cerca de 3 "
        "meses",
        "Se o defeito aparecer depois disso, o produto está fora da garantia",
    ],
    "garantia-defeito-4": ["A loja. Você não paga nada"],
    "cupons-1": ["BEMVINDO10 e ganhe 10%", "não vale para o frete"],
    "cupons-2": ["Não. Cada pedido aceita um cupom", "não acumula com outro"],
    "cupons-3": ["O BEMVINDO10 vale só na primeira compra"],
    "conta-senha-1": ["vale 30 minutos"],
    "conta-senha-2": ["O link vale 30 minutos"],
    "conta-senha-3": ["Fale com o atendimento", "não é feita pelo site"],
    "privacidade-1": ["não guarda o número completo do cartão"],
    "privacidade-2": ["atendimento@lojaexemplo.example", "até 15 dias corridos"],
    "privacidade-3": ["A loja não vende seus dados"],
    "canais-horarios-1": [
        "de segunda a sexta das 9h às 18h e sábado das 9h às 13h",
        "atendimento@lojaexemplo.example, com resposta em até 1 dia útil",
    ],
    "canais-horarios-2": ["No sábado, o chat funciona das 9h às 13h", "até 1 dia útil"],
    "canais-horarios-3": ["Não. "],
}

# Valem para qualquer frase de qualquer documento: padrão e o que ele pode capturar.
INVARIANTS = [
    (r"\d+ dias corridos após (\w+ \w+)", {"o recebimento", "a sua"}),
    (r"(\d+) dias corridos após a sua solicitação", {"30"}),
    (r"pix[^.;\n]*? em até (\d+ dias úteis)", {"2 dias úteis"}),
    (r"boleto[^.;\n]*? em até (\d+ dias úteis)", {"5 dias úteis"}),
    (r"cartão[^.;\n]*? em até (\d+ faturas)", {"2 faturas"}),
    (r"frete de retorno(?: é)? (\w+)", {"grátis"}),
]

# Todo prazo e valor de cada documento. Um número fora daqui muda um fato ou cria outro.
AMOUNT = re.compile(
    r"(?:\d+ a )?\d+ (?:dias? (?:úteis|útil|corridos)|\w+)|R\$ \d+|\d+%|\d+h|\d+(?=\W)"
)
AMOUNTS = {
    "devolucao": {"7 dias corridos", "3 dias úteis", "30 dias corridos", "90 dias corridos"},
    # 1 mês é só a conversão aproximada dos 30 dias.
    "troca": {"30 dias corridos", "7 dias corridos", "1 mês"},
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
    # 3 meses é só a conversão aproximada dos 90 dias.
    "garantia-defeito": {"90 dias corridos", "30 dias corridos", "7 dias corridos", "3 meses"},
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


@pytest.mark.parametrize(
    ("document_id", "section", "fact"),
    [(*key, fact) for key, facts in SECTION_FACTS.items() for fact in facts],
)
def test_section_states_canonical_fact(document_id: str, section: str, fact: str) -> None:
    texts = [c.text for c in BASE.chunks if (c.document_id, c.section) == (document_id, section)]

    assert len(texts) == 1
    assert fact in texts[0]


@pytest.mark.parametrize(
    ("key", "body"), SECTION_TEXTS.items(), ids=[section for _, section in SECTION_TEXTS]
)
def test_section_with_approved_rule_has_no_other_text(key: tuple[str, str], body: str) -> None:
    texts = [c.text for c in BASE.chunks if (c.document_id, c.section) == key]

    assert [text.split("\n", 1)[1] for text in texts] == [body]


def test_every_faq_answer_has_its_facts_listed() -> None:
    assert {item.id for item in BASE.faq} == FAQ_FACTS.keys()


@pytest.mark.parametrize("item", BASE.faq, ids=lambda item: item.id)
def test_faq_answer_states_canonical_facts(item: FaqItem) -> None:
    missing = [fact for fact in FAQ_FACTS[item.id] if fact not in item.answer]

    assert missing == []


@pytest.mark.parametrize(("pattern", "allowed"), INVARIANTS)
def test_same_fact_has_the_same_value_in_every_document(pattern: str, allowed: set[str]) -> None:
    text = "\n".join(read(document_id) for document_id in CATEGORIES)

    assert set(re.findall(pattern, text, re.IGNORECASE)) == allowed


@pytest.mark.parametrize("document_id", CATEGORIES)
def test_document_has_only_canonical_amounts(document_id: str) -> None:
    # Os marcadores de lista numerada ("1. ") não são prazo nem valor.
    text = re.sub(r"^\d+\. ", "", read(document_id), flags=re.MULTILINE)
    text = text.replace("BEMVINDO10", "")

    assert set(AMOUNT.findall(text)) == AMOUNTS[document_id]


def test_documents_use_only_the_canonical_email() -> None:
    text = "".join(read(document_id) for document_id in CATEGORIES)

    assert set(re.findall(r"\S+@[\w.]*\w", text)) == {"atendimento@lojaexemplo.example"}
