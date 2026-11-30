import re
import unicodedata


def normalized(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def tokens(text: str) -> set[str]:
    return set(re.findall(r"\b\w+(?:[+#]+|\.\w+)?", normalized(text)))


def clean_pdf_text(text: str) -> str:
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())
