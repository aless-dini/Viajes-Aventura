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
        "alt": "Viñedos de Mendoza con los Andes en el horizonte",
        "by": "Smsuez", "licence": "CC BY-SA 4.0",
        "licence_url": "https://creativecommons.org/licenses/by-sa/4.0",
        "page": "https://commons.wikimedia.org/wiki/File:BODEGA_SALENTEIN.jpg",
    },
    "buenos-aires": {
        "name": "Buenos Aires",
        "alt": "Casas de chapa pintadas de colores en Caminito, La Boca",
        "by": "Lars Curfs", "licence": "CC BY-SA 3.0 NL",
        "licence_url": "https://creativecommons.org/licenses/by-sa/3.0/nl/deed.en",
        "page": "https://commons.wikimedia.org/wiki/File:Calle_Caminito_in_La_Boca,_Buenos_Aires-2.JPG",
    },
    "montevideo": {
        "name": "Montevideo",
        "alt": "Montevideo y su bahía vistos desde el avión",
        "by": "Rabble", "licence": "CC BY-SA 2.0",
        "licence_url": "https://creativecommons.org/licenses/by-sa/2.0",
        "page": "https://commons.wikimedia.org/wiki/File:Montevideo_aerial.jpg",
    },
    "valparaiso": {
        "name": "Valparaíso",
        "alt": "Fachadas de calamina amarilla y lila en un cerro de Valparaíso",
        "by": "LBM1948", "licence": "CC BY-SA 4.0",
        "licence_url": "https://creativecommons.org/licenses/by-sa/4.0",
        "page": "https://commons.wikimedia.org/wiki/File:Fachadas_Valpara%C3%ADso_17.jpg",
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
                place=name)


def trip_photo(itinerary):
    for stop in reversed(tuple(itinerary)):
        photo = destination_photo(stop.destination)
        if photo is not None:
            return photo
    return None


def credits():
    return list(PHOTOS.values())
