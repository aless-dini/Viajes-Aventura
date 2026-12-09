from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from business.destination_service import DELETED
from business.exceptions import BusinessRuleError, DuplicateError, NotFoundError
from domain.exceptions import ValidationError
from domain.reservation import CANCELLED, COMPLETED, IN_PROGRESS, TRIP_STATUSES
from web.auth import admin_required
from web.client import group_by_passenger, overall_status
from web.forms import ActionForm

bp = Blueprint("admin", __name__, url_prefix="/admin")

PROBLEMS = (ValidationError, BusinessRuleError, DuplicateError, NotFoundError)


def _services():
    from web import current_services
    return current_services()


def _checked_post():
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)
    return form


@bp.route("/destinos")
@admin_required
def destinations():
    places = _services().destinations.list_destinations(include_retired=True)
    return render_template("admin/destinos.html", places=places, form=ActionForm())


@bp.route("/destinos/nuevo", methods=["GET", "POST"])
@admin_required
def destination_new():
    form = ActionForm()
    values = {"name": "", "country": "", "description": ""}
    error = None
    if request.method == "POST":
        _checked_post()
        values = _destination_values()
        try:
            place = _services().destinations.create(**values)
        except PROBLEMS as problem:
            error = str(problem)
        else:
            flash(f"Destino {place.name} creado.", "ok")
            return redirect(url_for("admin.destinations"))
    return render_template("admin/destino_form.html", form=form, values=values, error=error,
                           place=None), 400 if error else 200


@bp.route("/destinos/<int:destination_id>/editar", methods=["GET", "POST"])
@admin_required
def destination_edit(destination_id):
    service = _services().destinations
    place = service.get(destination_id)
    form = ActionForm()
    values = {"name": place.name, "country": place.country,
              "description": place.description or ""}
    error = None
    if request.method == "POST":
        _checked_post()
        values = _destination_values()
        try:
            service.update(destination_id, **values)
        except PROBLEMS as problem:
            error = str(problem)
        else:
            flash(f"Destino {values['name'].strip()} actualizado.", "ok")
            return redirect(url_for("admin.destinations"))
    return render_template("admin/destino_form.html", form=form, values=values, error=error,
                           place=place), 400 if error else 200


def _destination_values():
    return {"name": request.form.get("name", ""), "country": request.form.get("country", ""),
            "description": request.form.get("description", "")}


@bp.route("/destinos/<int:destination_id>/eliminar", methods=["GET", "POST"])
@admin_required
def destination_remove(destination_id):
    service = _services().destinations
    place = service.get(destination_id)
    form = ActionForm()
    if request.method == "POST":
        _checked_post()
        if service.remove(destination_id) == DELETED:
            flash(f"Destino {place.name} eliminado.", "ok")
        else:
            flash(f"{place.name} se usa en paquetes, así que quedó retirado en vez de "
                  "eliminado. Puedes reactivarlo cuando quieras.", "ok")
        return redirect(url_for("admin.destinations"))
    return render_template("admin/destino_eliminar.html", form=form, place=place)


@bp.route("/destinos/<int:destination_id>/reactivar", methods=["POST"])
@admin_required
def destination_reactivate(destination_id):
    _checked_post()
    place = _services().destinations.reactivate(destination_id)
    flash(f"{place.name} vuelve a estar disponible para los paquetes.", "ok")
    return redirect(url_for("admin.destinations"))


@bp.route("/paquetes")
@admin_required
def packages():
    return render_template("admin/paquetes.html", packages=_services().packages.list_packages(),
                           form=ActionForm())


def _route_choices(current_ids=()):
    places = _services().destinations.list_destinations(include_retired=True)
    return [place for place in places if place.active or place.id in current_ids]


def _read_route():
    chosen = []
    for position, raw_id in enumerate(request.form.getlist("destino")):
        order = request.form.get(f"orden_{raw_id}", "").strip()
        valid = order.isascii() and order.isdigit() and len(order) <= 3
        rank = int(order) if valid else 1000 + position
        chosen.append((rank, raw_id))
    ranks = [rank for rank, _ in chosen]
    if len(set(ranks)) != len(ranks):
        raise ValidationError("Dos destinos tienen el mismo número de orden.")
    return [raw_id for _, raw_id in sorted(chosen)]


def _package_values(ids):
    return {"name": request.form.get("name", ""),
            "description": request.form.get("description", ""),
            "price": request.form.get("price", ""), "route": [str(value) for value in ids]}


def _package_page(form, values, error, package=None, locked=False, current_ids=()):
    if request.method == "POST" and not locked:
        order = {raw: request.form.get(f"orden_{raw}", "")
                 for raw in request.form.getlist("destino")}
    else:
        order = {str(value): index for index, value in enumerate(values["route"], start=1)}
    return render_template("admin/paquete_form.html", form=form, values=values, error=error,
                           package=package, locked=locked, order=order,
                           choices=_route_choices(current_ids)), 400 if error else 200


@bp.route("/paquetes/nuevo", methods=["GET", "POST"])
@admin_required
def package_new():
    form = ActionForm()
    values = {"name": "", "description": "", "price": "", "route": []}
    if request.method == "GET":
        return _package_page(form, values, None)
    _checked_post()
    try:
        ids = _read_route()
        values = _package_values(ids)
        package = _services().packages.create_package(values["name"], values["description"],
                                                      values["price"], ids)
    except PROBLEMS as problem:
        values = _package_values(request.form.getlist("destino"))
        return _package_page(form, values, str(problem))
    flash(f"Paquete {package.name} creado. Para venderlo, prográmale una salida.", "ok")
    return redirect(url_for("admin.departures_for", package_id=package.id))


@bp.route("/paquetes/<int:package_id>/editar", methods=["GET", "POST"])
@admin_required
def package_edit(package_id):
    service = _services().packages
    current = service.package_details(package_id)
    locked = service.itinerary_locked(package_id)
    form = ActionForm()
    values = {"name": current.name, "description": current.description or "",
              "price": str(current.price), "route": [str(value) for value in current.destination_ids]}
    if request.method == "GET":
        return _package_page(form, values, None, current, locked, current.destination_ids)
    _checked_post()
    try:
        ids = list(current.destination_ids) if locked else _read_route()
        values = _package_values(ids)
        package = service.update_package(package_id, values["name"], values["description"],
                                         values["price"], ids)
    except PROBLEMS as problem:
        route = current.destination_ids if locked else request.form.getlist("destino")
        return _package_page(form, _package_values(route), str(problem), current, locked,
                             current.destination_ids)
    flash(f"Paquete {package.name} actualizado.", "ok")
    return redirect(url_for("admin.packages"))


@bp.route("/paquetes/<int:package_id>/retirar", methods=["POST"])
@admin_required
def package_retire(package_id):
    _checked_post()
    try:
        package = _services().packages.retire_package(package_id)
    except BusinessRuleError as problem:
        flash(str(problem), "error")
    else:
        flash(f"{package.name} ya no se ofrece a los clientes. Las reservas existentes se "
              "conservan.", "ok")
    return redirect(url_for("admin.packages"))


@bp.route("/paquetes/<int:package_id>/reactivar", methods=["POST"])
@admin_required
def package_reactivate(package_id):
    _checked_post()
    try:
        package = _services().packages.reactivate_package(package_id)
    except BusinessRuleError as problem:
        flash(str(problem), "error")
    else:
        flash(f"{package.name} vuelve a ofrecerse.", "ok")
    return redirect(url_for("admin.packages"))


@bp.route("/paquetes/<int:package_id>/salidas", methods=["GET", "POST"])
@admin_required
def departures_for(package_id):
    services = _services()
    package = services.packages.get_package(package_id)
    form = ActionForm()
    values = {"start": "", "end": "", "slots": ""}
    error = None
    if request.method == "POST":
        _checked_post()
        values = {key: request.form.get(key, "") for key in values}
        try:
            services.packages.schedule_departure(package_id, values["start"], values["end"],
                                                 values["slots"])
        except PROBLEMS as problem:
            error = str(problem)
        else:
            flash("Salida programada. Los clientes ya pueden reservarla.", "ok")
            return redirect(url_for("admin.departures_for", package_id=package_id))
    upcoming = [offer for offer in services.catalog.upcoming_departures()
                if offer.package_id == package_id]
    return render_template("admin/salidas_paquete.html", package=package, upcoming=upcoming,
                           form=form, values=values, error=error), 400 if error else 200


@bp.route("/salidas")
@admin_required
def departures():
    return render_template("admin/salidas.html",
                           offers=_services().catalog.upcoming_departures())


@bp.route("/reservas")
@admin_required
def reservations():
    trips = _services().trips
    chosen = request.args.get("salida", "").strip()
    everything = trips.list_reservations()
    departures = {}
    for item in everything:
        departures.setdefault(item.departure_id, item)
    try:
        items = trips.list_reservations(chosen) if chosen else everything
    except ValidationError:
        items, chosen = everything, ""
    return render_template("admin/reservas.html", items=items, chosen=chosen,
                           departures=sorted(departures.values(),
                                             key=lambda item: item.start_date, reverse=True))


def _reservation_page(reservation_id, form, error=None, values=None):
    reservation, client, stages = _services().trips.reservation_detail(reservation_id)
    people = group_by_passenger(stages)
    stops = people[0]["stages"] if people else []
    return render_template("admin/reserva.html", reservation=reservation, client=client,
                           people=people, stops=stops, form=form, error=error,
                           values=values or {},
                           trip=None if reservation.status == CANCELLED else overall_status(people)
                           ), 400 if error else 200


@bp.route("/reservas/<int:reservation_id>")
@admin_required
def reservation(reservation_id):
    return _reservation_page(reservation_id, ActionForm())


@bp.route("/reservas/<int:reservation_id>/avance", methods=["POST"])
@admin_required
def record_progress(reservation_id):
    form = _checked_post()
    values = {key: request.form.get(key, "").strip() for key in ("pasajero", "etapa", "estado")}
    statuses = {"en_curso": IN_PROGRESS, "completada": COMPLETED}
    try:
        if values["estado"] not in statuses:
            raise ValidationError("Elige si la etapa queda en curso o completada.")
        count = _services().trips.record_stage(reservation_id, values["etapa"],
                                               statuses[values["estado"]],
                                               values["pasajero"] or None)
    except PROBLEMS as problem:
        return _reservation_page(reservation_id, form, str(problem), values)
    flash(f"Avance registrado para {count} "
          f"{'pasajero' if count == 1 else 'pasajeros'}.", "ok")
    return redirect(url_for("admin.reservation", reservation_id=reservation_id))


@bp.route("/informe-pasajeros")
@admin_required
def passenger_report():
    services = _services()
    filters = {key: request.args.get(key, "").strip()
               for key in ("paquete", "desde", "hasta", "estado")}
    error = None
    rows = []
    try:
        rows = services.trips.passenger_report(filters["paquete"], filters["desde"],
                                               filters["hasta"], filters["estado"])
    except PROBLEMS as problem:
        error = str(problem)
    return render_template("admin/informe.html", rows=rows, filters=filters, error=error,
                           packages=services.packages.list_packages(),
                           statuses=TRIP_STATUSES), 400 if error else 200
