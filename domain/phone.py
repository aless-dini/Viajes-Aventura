import re
from collections import namedtuple

from domain.exceptions import ValidationError

Country = namedtuple("Country", "code name prefix lengths")

COUNTRIES = (
    Country("CL", "Chile", "56", (9,)),
    Country("AR", "Argentina", "54", (10, 11)),
    Country("UY", "Uruguay", "598", (8,)),
    Country("PE", "Perú", "51", (8, 9)),
    Country("BO", "Bolivia", "591", (8,)),
    Country("BR", "Brasil", "55", (10, 11)),
    Country("PY", "Paraguay", "595", (7, 8, 9)),
    Country("CO", "Colombia", "57", (10,)),
    Country("EC", "Ecuador", "593", (8, 9)),
    Country("VE", "Venezuela", "58", (10,)),
    Country("MX", "México", "52", (10,)),
    Country("ES", "España", "34", (9,)),
    Country("US", "Estados Unidos", "1", (10,)),
)
COUNTRIES_BY_CODE = {country.code: country for country in COUNTRIES}
DEFAULT_COUNTRY = "CL"

DIGITS = re.compile(r"^[0-9]+$")


def describe_lengths(lengths):
    if len(lengths) == 1:
        return f"{lengths[0]} dígitos"
    if len(lengths) == 2:
        joiner = "u" if lengths[1] in (8, 11) else "o"
        return f"{lengths[0]} {joiner} {lengths[1]} dígitos"
    return f"entre {lengths[0]} y {lengths[-1]} dígitos"


class ContactPhone:
    def __init__(self, country_code, number):
        code = str(country_code or "").strip().upper()
        country = COUNTRIES_BY_CODE.get(code)
        if country is None:
            raise ValidationError("Elige de la lista el país del teléfono de contacto.")
        text = str(number or "").strip()
        if not text:
            raise ValidationError("El teléfono de contacto es obligatorio.")
        if not DIGITS.match(text):
            raise ValidationError(
                "Escribe el teléfono solo con números, sin espacios, guiones "
                f"ni el +{country.prefix}."
            )
        if text.startswith("0"):
            raise ValidationError("El teléfono no debe empezar con 0.")
        if len(text) not in country.lengths:
            raise ValidationError(
                f"Un teléfono de {country.name} tiene {describe_lengths(country.lengths)}, "
                f"sin contar el +{country.prefix}."
            )
        self.country = country
        self.number = text

    def __str__(self):
        return f"+{self.country.prefix} {self.number}"
