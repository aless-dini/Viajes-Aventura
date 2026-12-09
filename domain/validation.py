import re

from domain.exceptions import ValidationError

LETTERS = "A-Za-zÁÉÍÓÚÜÑáéíóúüñ"
WORD = rf"[{LETTERS}]+(?:['\-][{LETTERS}]+)*\.?"
TEXT_PATTERN = re.compile(rf"^{WORD}(?: {WORD})*$")
NAME_MAX = 120
ALLOWED_CONTROL = "\n\r\t"


def clean_text(value, field, max_length, min_length=2):
    text = " ".join(str(value or "").split())
    if not text:
        raise ValidationError(f"El {field} es obligatorio.")
    if len(text) < min_length:
        raise ValidationError(f"El {field} debe tener al menos {min_length} caracteres.")
    if len(text) > max_length:
        raise ValidationError(f"El {field} no puede superar los {max_length} caracteres.")
    if not TEXT_PATTERN.match(text):
        raise ValidationError(
            f"El {field} debe empezar con una letra y solo puede tener letras y espacios; "
            "se permiten un apóstrofo o un guion entre letras (O'Higgins, Ana-María) "
            "y un punto al final de una palabra."
        )
    return text


def clean_name(value, field):
    text = clean_text(value, field, NAME_MAX, min_length=3)
    words = [word for word in text.split(" ") if len(word.rstrip(".")) >= 2]
    if len(words) < 2:
        raise ValidationError(f"El {field} debe tener nombre y apellido.")
    return text


def clean_description(value, max_length):
    text = str(value or "").strip()
    if len(text) > max_length:
        raise ValidationError(f"La descripción no puede superar los {max_length} caracteres.")
    if any(ord(char) < 32 and char not in ALLOWED_CONTROL for char in text):
        raise ValidationError("La descripción tiene caracteres no permitidos.")
    return text or None
