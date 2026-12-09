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
        "name": "Mendoza", "width": 651,
        "alt": "Viñedos rojos de otoño y álamos al pie de la cordillera nevada en Mendoza",
    },
    "buenos-aires": {
        "name": "Buenos Aires", "width": 736,
        "alt": "El Obelisco y la avenida 9 de Julio iluminados al anochecer",
    },
    "montevideo": {
        "name": "Montevideo", "width": 683,
        "alt": "El Palacio Salvo y la bandera de Uruguay bajo el cielo azul",
    },
    "valparaiso": {
        "name": "Valparaíso", "width": 736,
        "alt": "Casas de colores en los cerros de Valparaíso frente a la bahía",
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
    return [photo for photo in PHOTOS.values() if photo.get("by")]
