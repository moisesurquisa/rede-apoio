import re
import unicodedata

# Listas iniciais para demonstração. Devem ser revisadas e ampliadas
# com orientação da instituição antes de qualquer uso real.
ABUSIVE_TERMS = [
    "idiota", " imbecil ", "babaca", "retardado", " lixo "
]

RISK_TERMS = [
    "quero me machucar",
    "não quero mais viver",
    "nao quero mais viver",
    "quero acabar com tudo",
    "estou em perigo",
    "estou sofrendo violência",
    "estou sofrendo violencia",
    "quero desaparecer"
]


def normalize(text):
    text = text.lower().strip()
    text = unicodedata.normalize("NFD", text)
    text = "".join(char for char in text if unicodedata.category(char) != "Mn")
    return f" {text} "


def contains_term(text, terms):
    normalized = normalize(text)
    for term in terms:
        candidate = normalize(term)
        if candidate.strip() in normalized:
            return True
    return False


def check_message(message):
    # O alerta de risco tem prioridade sobre o bloqueio de linguagem.
    if contains_term(message, RISK_TERMS):
        return {"kind": "risk"}

    if contains_term(message, ABUSIVE_TERMS):
        return {"kind": "abuse"}

    return {"kind": "ok"}
