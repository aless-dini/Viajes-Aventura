from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from business.exceptions import BusinessRuleError
from domain.exceptions import ValidationError
from domain.phone import COUNTRIES, DEFAULT_COUNTRY
from domain.reservation import CANCELLED, COMPLETED, CONFIRMED, Reservation, trip_status
from web.auth import login_required
from web.forms import ActionForm

bp = Blueprint("client", __name__)


def _services():
    from web import current_services
    return current_services()


def _client_only():
    if g.user.is_admin:
        abort(403)


def _passenger_count(value, available):
    text = str(value or "").strip()
    number = int(text) if text.isascii() and text.isdigit() and len(text) <= 2 else 1
    upper = max(1, min(Reservation.MAX_PASSENGERS, available))
    return max(1, min(number, upper))


def _read_passengers(form):
    count = _passenger_count(form.get("pasajeros"), Reservation.MAX_PASSENGERS)
    return [(form.get(f"nombre_{number}", "").strip(), form.get(f"documento_{number}", "").strip())
            for number in range(1, count + 1)]


def _read_phone(form):
    return (form.get("pais", DEFAULT_COUNTRY).strip(), form.get("telefono", "").strip())


def _booking_problem(offer, today):
    if not offer.package_active:
        return "Este paquete ya no se ofrece."
    if offer.start_date <= today:
        return "Esta salida ya comenzó; no se puede reservar."
    if offer.available_slots < 1:
        return "Esta salida ya no tiene cupos."
    return None


@bp.route("/paquetes")
@login_required
def catalog():
    return render_template("paquetes.html", offers=_services().catalog.available_departures())


@bp.route("/salidas/<int:departure_id>")
@login_required
def departure(departure_id):
    catalog = _services().catalog
    offer = catalog.get_offer(departure_id)
    return render_template("salida.html", offer=offer,
                           problem=_booking_problem(offer, catalog.today()),
                           max_passengers=max(1, min(Reservation.MAX_PASSENGERS,
                                                     offer.available_slots)))


@bp.route("/salidas/<int:departure_id>/reservar", methods=["GET", "POST"])
@login_required
def book(departure_id):
    _client_only()
    services = _services()
    offer = services.catalog.get_offer(departure_id)
    problem = _booking_problem(offer, services.catalog.today())
    form = ActionForm()
    if request.method == "GET":
        count = _passenger_count(request.args.get("pasajeros"), offer.available_slots)
        return _book_page(offer, form, [("", "")] * count, (DEFAULT_COUNTRY, ""), problem)
    if not form.validate_on_submit():
        abort(400)
    phone = _read_phone(request.form)
    passengers = _read_passengers(request.form)
    if request.form.get("paso") == "corregir":
        return _book_page(offer, form, passengers, phone, problem)
    try:
        _, reservation = services.reservations.prepare(services.session, departure_id,
                                                        passengers, phone)
    except (ValidationError, BusinessRuleError) as error:
        return _book_page(offer, form, passengers, phone, problem, str(error))
    return render_template("reserva_revisar.html", offer=offer, form=form,
                           reservation=reservation)


@bp.route("/salidas/<int:departure_id>/confirmar", methods=["POST"])
@login_required
def confirm(departure_id):
    _client_only()
    services = _services()
    offer = services.catalog.get_offer(departure_id)
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)
    passengers = _read_passengers(request.form)
    phone = _read_phone(request.form)
    try:
        summary = services.reservations.book(services.session, departure_id, passengers, phone)
    except (ValidationError, BusinessRuleError) as error:
        offer = services.catalog.get_offer(departure_id)
        return _book_page(offer, form, passengers, phone,
                          _booking_problem(offer, services.catalog.today()), str(error))
    flash(f"Reserva N° {summary.reservation_id} confirmada.", "ok")
    return redirect(url_for("client.reservation", reservation_id=summary.reservation_id))


def _book_page(offer, form, passengers, phone, problem=None, error=None):
    upper = max(1, min(Reservation.MAX_PASSENGERS, offer.available_slots))
    return render_template("reservar.html", offer=offer, form=form, passengers=passengers,
                           phone=phone, countries=COUNTRIES, problem=problem, error=error,
                           max_passengers=upper), 400 if error else 200


@bp.route("/mis-reservas")
@login_required
def reservations():
    services = _services()
    groups = services.reservations.my_reservations_grouped(services.session)
    return render_template("mis_reservas.html", groups=groups)


def group_by_passenger(stages):
    people = []
    for stage in stages:
        if not people or people[-1]["id"] != stage.passenger_id:
            people.append({"id": stage.passenger_id, "name": stage.passenger_name,
                           "document": stage.document_id, "stages": []})
        people[-1]["stages"].append(stage)
    return people


def overall_status(people):
    stages = [stage for person in people for stage in person["stages"]]
    completed = sum(1 for stage in stages if stage.status == COMPLETED)
    started = sum(1 for stage in stages if stage.status is not None)
    return trip_status(completed, started, len(stages))


@bp.route("/mis-reservas/<int:reservation_id>")
@login_required
def reservation(reservation_id):
    services = _services()
    summary, stages = services.reservations.trip_progress(services.session, reservation_id)
    people = group_by_passenger(stages)
    can_cancel = (summary.status == CONFIRMED
                  and summary.start_date > services.catalog.today())
    return render_template("reserva.html", reservation=summary, people=people,
                           trip=None if summary.status == CANCELLED else overall_status(people),
                           can_cancel=can_cancel)


@bp.route("/mis-reservas/<int:reservation_id>/cancelar", methods=["GET", "POST"])
@login_required
def cancel(reservation_id):
    services = _services()
    summary = services.reservations.get_own(services.session, reservation_id)
    form = ActionForm()
    error = None
    if request.method == "POST":
        if not form.validate_on_submit():
            abort(400)
        try:
            services.reservations.cancel(services.session, reservation_id)
        except BusinessRuleError as problem:
            error = str(problem)
        else:
            flash("Reserva cancelada. Sus cupos quedaron libres.", "ok")
            return redirect(url_for("client.reservation", reservation_id=reservation_id))
    return render_template("reserva_cancelar.html", reservation=summary, form=form,
                           error=error), 400 if error else 200


@bp.route("/destinos")
@login_required
def destinations():
    return render_template("destinos.html",
                           destinations=_services().destinations.list_destinations())
