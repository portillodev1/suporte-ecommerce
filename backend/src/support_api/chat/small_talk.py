"""Cumprimentos, agradecimentos e despedidas, respondidos sem busca nem LLM."""

import unicodedata
from typing import Literal

GREETING_REPLY = "Olá! Pergunte sobre trocas, entregas, pagamentos e outras regras da loja."
CLOSING_REPLY = (
    "Agradecemos o contato! Se surgir outra dúvida sobre a loja, é só perguntar por aqui."
)

type _Kind = Literal["greeting", "closing", "filler"]

# Frases em minúsculas, sem acento nem pontuação, como `split_words` as deixa.
_GREETINGS = """
oi|oii|oie|ola|opa|alo|bom dia|boa tarde|boa noite
"""
_CLOSINGS = """
obrigado|obrigada|brigado|brigada|obg|obgd|valeu|vlw|agradecido|agradecida|agradeco|grato|grata
muito obrigado|muito obrigada|mto obrigado|mto obrigada|nao obrigado|nao obrigada
tchau|adeus|ate logo|ate mais|ate breve|ate a proxima|flw
bom fim de semana|boa semana|tenha um bom dia|tenha uma boa tarde|tenha uma boa noite
"""
# Só contam junto de uma frase acima. Sozinhas, podem responder a algo dito antes ("ok", "blz").
_FILLERS = """
tudo bem|tudo bom|tudo bem com voce|tudo bem e voce|como vai|e ai|pessoal|gente
ok|blz|beleza|certo|ta bom|entendi|perfeito|otimo|show|legal|e
pela ajuda|pela atencao|por tudo|por enquanto|ajudou muito|me ajudou muito
so isso|era so isso|ate amanha
"""


def _phrases(kind: _Kind, text: str) -> dict[str, _Kind]:
    return {phrase: kind for line in text.split("\n") if line for phrase in line.split("|")}


PHRASES: dict[str, _Kind] = {
    **_phrases("greeting", _GREETINGS),
    **_phrases("closing", _CLOSINGS),
    **_phrases("filler", _FILLERS),
}
_MAX_WORDS = max(len(phrase.split()) for phrase in PHRASES)


def small_talk_reply(message: str) -> str | None:
    """Resposta fixa, ou `None` se sobrar qualquer palavra fora da lista."""
    words = split_words(message)
    kinds: set[_Kind] = set()
    start = 0
    while start < len(words):
        # A frase mais longa primeiro: "tudo bem com voce" antes de "tudo bem".
        for end in range(min(start + _MAX_WORDS, len(words)), start, -1):
            kind = PHRASES.get(" ".join(words[start:end]))
            if kind:
                kinds.add(kind)
                start = end
                break
        else:
            return None
    if "closing" in kinds:
        return CLOSING_REPLY
    return GREETING_REPLY if "greeting" in kinds else None


def split_words(message: str) -> list[str]:
    """Palavras em minúsculas e sem acento. Pontuação e emoji só separam palavras."""
    decomposed = unicodedata.normalize("NFKD", message.casefold())
    letters = (char for char in decomposed if not unicodedata.combining(char))
    return "".join(char if char.isalnum() else " " for char in letters).split()
