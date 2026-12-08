from functools import wraps
from urllib.parse import urlparse

from flask import (Blueprint, abort, current_app, flash, g, redirect, render_template, request,
                   session, url_for)

from business.exceptions import AuthenticationError, DuplicateError
from domain.exceptions import ValidationError
from web.forms import ActionForm, LoginForm, RegisterForm, first_error

bp = Blueprint("auth", __name__)


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if g.user is None:
            flash("Inicia sesión para continuar.", "info")
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
        return view(*args, **kwargs)
    return wrapper


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapper(*args, **kwargs):
        if not g.user.is_admin:
            abort(403)
        return view(*args, **kwargs)
    return wrapper


def safe_next(target):
    if not target or not target.startswith("/") or target.startswith("//") or "\\" in target:
        return None
    parts = urlparse(target)
    if parts.scheme or parts.netloc:
        return None
    return target


def _auth():
    return current_app.extensions["viajes"].auth


def _services():
    from web import current_services
    return current_services()


@bp.route("/")
def home():
    if g.user is None:
        return redirect(url_for("auth.login"))
    services = _services()
    if g.user.is_admin:
        return render_template("inicio.html", offers=services.catalog.upcoming_departures(),
                               current=[])
    current = services.reservations.my_reservations_grouped(services.session).current
    return render_template("inicio.html", offers=services.catalog.available_departures(),
                           current=current, next_trip=_next_trip(services, current))


def _next_trip(services, current):
    if not current:
        return None
    item = min(current, key=lambda reservation: reservation.start_date)
    return {"item": item, "offer": services.catalog.get_offer(item.departure_id),
            "days": (item.start_date - services.catalog.today()).days}


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user is not None:
        return redirect(url_for("auth.home"))
    form = LoginForm()
    if request.method == "GET":
        form.next.data = request.args.get("next", "")
    if form.validate_on_submit():
        try:
            person = _auth().login(form.email.data, form.password.data)
        except AuthenticationError as error:
            return _login_page(form, str(error))
        session.clear()
        session.permanent = True
        session["user_id"] = person.user_id
        return redirect(safe_next(form.next.data) or url_for("auth.home"))
    if form.is_submitted():
        return _login_page(form, first_error(form))
    return _login_page(form)


def _login_page(form, error=None):
    status = 400 if error else 200
    services = _services()
    places = services.destinations.list_destinations()
    countries = {}
    for place in places:
        countries.setdefault(place.country, []).append(place.name)
    return render_template("login.html", form=form, error=error, places=places,
                           countries=sorted(countries.items()),
                           offers=services.catalog.available_departures()), status


@bp.route("/registro", methods=["GET", "POST"])
def register():
    if g.user is not None:
        return redirect(url_for("auth.home"))
    form = RegisterForm()
    error = None
    if form.validate_on_submit():
        try:
            _auth().register_client(form.full_name.data, form.email.data,
                                    form.password.data, form.password_confirmation.data)
        except (ValidationError, DuplicateError) as problem:
            error = str(problem)
        else:
            flash("Cuenta creada. Ya puedes iniciar sesión.", "ok")
            return redirect(url_for("auth.login"))
    elif form.is_submitted():
        error = first_error(form)
    return render_template("registro.html", form=form, error=error), 400 if error else 200


@bp.route("/logout", methods=["POST"])
def logout():
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)
    session.clear()
    flash("Sesión cerrada.", "ok")
    return redirect(url_for("auth.login"))
