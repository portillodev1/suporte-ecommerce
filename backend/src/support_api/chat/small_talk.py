"""Cumprimentos, agradecimentos e despedidas, respondidos sem busca nem LLM."""

import re
import unicodedata
from typing import Literal

GREETING_REPLY = (
    "Olá! Posso ajudar com trocas, entregas, pagamentos e outras regras da loja. "
    "Qual é a sua dúvida?"
)
CLOSING_REPLY = (
    "Agradecemos o contato! Se surgir outra dúvida sobre a loja, é só perguntar por aqui."
)

type _Kind = Literal["greeting", "closing", "courtesy", "filler"]

# Frases em minúsculas, sem acento nem pontuação, como `split_words` as deixa.
_GREETINGS = """
oi|oie|ola|opa|alo|eae|salve|bom dia|boa tarde|boa noite
oi gente|oi pessoal|ola gente|ola pessoal
"""
_CLOSINGS = """
obrigado|obrigada|brigado|brigada|obrigadao|brigadao|obg|obgd|valeu|vlw
agradecido|agradecida|agradeco|grato|grata
muito obrigado|muito obrigada|mto obrigado|mto obrigada|nao obrigado|nao obrigada
tchau|adeus|ate logo|ate mais|ate breve|ate a proxima|flw
bom fim de semana|boa semana|tenha um bom dia|tenha uma boa tarde|tenha uma boa noite
"""
# As duas listas abaixo só contam junto de uma frase das listas acima. Sozinhas, podem responder a
# algo dito antes ("ok", "blz"). Só as de cortesia podem ser perguntadas: "oi, tudo bem?".
_COURTESIES = """
tudo bem|tudo bom|tudo bem com voce|tudo bem e voce|como vai|e ai|blz|beleza
"""
_FILLERS = """
ok|certo|ta bom|entendi|perfeito|otimo|show|legal|e
pela ajuda|pela atencao|por tudo|por enquanto|ajudou muito|me ajudou muito
so isso|era so isso|ate amanha
"""


def _phrases(kind: _Kind, text: str) -> dict[str, _Kind]:
    return {phrase: kind for line in text.split("\n") if line for phrase in line.split("|")}


PHRASES: dict[str, _Kind] = {
    **_phrases("greeting", _GREETINGS),
    **_phrases("closing", _CLOSINGS),
    **_phrases("courtesy", _COURTESIES),
    **_phrases("filler", _FILLERS),
}
_MAX_WORDS = max(len(phrase.split()) for phrase in PHRASES)
# "oiii" vale "oi". O "r" e o "s" ficam como estão: dobrados, formam outra palavra ("isso", "iso").
_STRETCHED = re.compile(r"([^\Wrs])\1+")


def small_talk_reply(message: str) -> str | None:
    """Resposta fixa, ou `None` se sobrar qualquer palavra fora da lista."""
    words = split_words(message)
    kinds: set[_Kind] = set()
    kind: _Kind | None = None
    start = 0
    while start < len(words):
        if words[start] == "?":
            if kind != "courtesy":
                return None
            start += 1
            continue
        # A frase mais longa primeiro: "tudo bem com voce" antes de "tudo bem".
        for end in range(min(start + _MAX_WORDS, len(words)), start, -1):
            found = PHRASES.get(" ".join(words[start:end]))
            if found:
                kind = found
                kinds.add(found)
                start = end
                break
        else:
            return None
    if "closing" in kinds:
        return CLOSING_REPLY
    return GREETING_REPLY if "greeting" in kinds else None


def split_words(message: str) -> list[str]:
    """Palavras em minúsculas, sem acento nem letras esticadas, e cada "?" como uma palavra.

    O resto da pontuação e os emoji só separam palavras.
    """
    decomposed = unicodedata.normalize("NFKD", message.casefold())
    letters = (char for char in decomposed if not unicodedata.combining(char))
    text = "".join(char if char.isalnum() or char == "?" else " " for char in letters)
    return _STRETCHED.sub(r"\1", text).replace("?", " ? ").split()
