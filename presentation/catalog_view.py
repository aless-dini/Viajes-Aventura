"""How departures (package + date + price + slots) are shown to the user.

The list is a compact table (one line per departure); the detail of one
departure adds the description and the itinerary with countries.
"""

from presentation.console import day, money


NO_OFFERS = "No hay salidas disponibles por ahora."


def print_offers(output, offers, empty_message=NO_OFFERS):
    """One line per departure. Returns False when there is nothing to show."""
    if not offers:
        output(empty_message)
        return False
    output(f"{'Salida':>6}  {'Paquete':<18} {'Fechas':<24} {'Precio':>10}  Cupos")
    for offer in offers:
        slots = ("AGOTADO" if offer.available_slots <= 0
                 else f"{offer.available_slots} de {offer.total_slots}")
        dates = f"{day(offer.start_date)} al {day(offer.end_date)}"
        output(f"{offer.departure_id:>6}  {offer.package_name:<18} {dates:<24} "
               f"{money(offer.price):>10}  {slots}")
    return True


def print_offer_detail(output, offer):
    """Everything about one departure, with the countries of the itinerary."""
    output(f"\n{offer.package_name} · Salida {offer.departure_id}")
    if offer.description:
        output(offer.description)
    output(f"Fechas: {day(offer.start_date)} al {day(offer.end_date)}")
    output(f"Precio: {money(offer.price)} por persona")
    output(f"Cupos disponibles: {offer.available_slots} de {offer.total_slots}")
    output("Itinerario:")
    for item in offer.itinerary:
        output(f"   {item.visit_order}. {item.destination} ({item.country})")


def browse_offers(output, read, catalog, offers, empty_message=NO_OFFERS):
    """Show the table and, if the user types a departure number, its detail."""
    if not print_offers(output, offers, empty_message):
        return
    choice = read("\nNúmero de salida para ver el detalle (Enter para volver): ").strip()
    if choice:
        print_offer_detail(output, catalog.get_offer(choice))
