import unicodedata

PHOTOS = {
    "santiago": {
        "name": "Santiago",
        "alt": "Santiago con la cordillera de los Andes nevada al fondo",
        "by": "Güldem Üstün", "licence": "CC BY 2.0",
        "licence_url": "https://creativecommons.org/licenses/by/2.0",
        "page": "https://commons.wikimedia.org/wiki/File:Chile_(Santiago)_Panoramic_view_of_city_and_snow-capped_Andes_(33951226871).jpg",
    },
    "mendoza": {
        "name": "Mendoza",
        "alt": "Viñedos al atardecer frente a la cordillera de los Andes en Mendoza",
        "by": "PP2025", "licence": "CC0",
        "licence_url": "https://creativecommons.org/publicdomain/zero/1.0",
        "page": "https://commons.wikimedia.org/wiki/File:Los_Pioneros_Vineyard_2.jpg",
    },
    "buenos-aires": {
        "name": "Buenos Aires",
        "alt": "El Obelisco y la avenida 9 de Julio iluminados de noche",
        "by": "Federico Pinto", "licence": "CC BY-SA 3.0",
        "licence_url": "https://creativecommons.org/licenses/by-sa/3.0",
        "page": "https://commons.wikimedia.org/wiki/File:Obelisco_nocturno.JPG",
    },
    "montevideo": {
        "name": "Montevideo",
        "alt": "El Palacio Salvo y el monumento a Artigas en la Plaza Independencia",
        "by": "Felipe Restrepo Acosta", "licence": "CC BY-SA 4.0",
        "licence_url": "https://creativecommons.org/licenses/by-sa/4.0",
        "page": "https://commons.wikimedia.org/wiki/File:2016_Plaza_de_La_Intdependencia_Palacio_Salvo_y_estatua_ecuestre_de_Artigas_-_Montevideo.jpg",
    },
    "valparaiso": {
        "name": "Valparaíso",
        "alt": "Amanecer de otoño sobre los cerros y la bahía de Valparaíso",
        "by": "Jhoncrispapo", "licence": "CC BY 4.0",
        "licence_url": "https://creativecommons.org/licenses/by/4.0",
        "page": "https://commons.wikimedia.org/wiki/File:Amanecer_de_Oto%C3%B1o_en_Valpara%C3%ADso.jpg",
    },
}


def slug(name):
    plain = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode()
    return "-".join(plain.lower().split())


def destination_photo(name):
    key = slug(name)
    photo = PHOTOS.get(key)
    if photo is None:
        return None
    return dict(photo, small=f"img/destinos/{key}-500.jpg", large=f"img/destinos/{key}-960.jpg",
                huge=f"img/destinos/{key}-1920.jpg",
                place=name)


def trip_photo(itinerary):
    for stop in reversed(tuple(itinerary)):
        photo = destination_photo(stop.destination)
        if photo is not None:
            return photo
    return None


def credits():
    return [photo for photo in PHOTOS.values() if photo.get("by")]
