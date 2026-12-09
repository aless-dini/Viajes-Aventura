from datetime import timedelta
from urllib.parse import urlparse

from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFError, CSRFProtect

import config
from business.exceptions import NotFoundError, PermissionDeniedError
from business.service_factory import build_services
from domain.exceptions import ViajesAventuraError
from domain.user import Session
from persistence.database import DatabaseError
from persistence.user_repository import UserRepository
from web.backdrops import extra_backdrop, page_backdrop
from web.photos import credits, destination_photo, trip_photo

MISSING_SECRET = (
    "Falta FLASK_SECRET_KEY en el archivo .env. Genera una con: "
    'python -c "import secrets; print(secrets.token_hex(32))"'
)
SESSION_MINUTES = 30

csrf = CSRFProtect()

ERROR_PAGES = {
    400: ("No pudimos procesar el formulario",
          "El formulario venció o llegó incompleto. Vuelve a la página anterior y envíalo otra vez."),
    403: ("No tienes permiso para esta acción",
          "Esta página es solo para el administrador de la agencia."),
    404: ("No encontramos esa página",
          "Puede que el enlace esté mal escrito o que el dato ya no exista."),
    405: ("Esa acción no se hace así",
          "Usa los botones de la página en vez de escribir la dirección."),
    500: ("Ocurrió un error inesperado",
          "No se guardó nada a medias. Intenta de nuevo en unos minutos."),
    503: ("La base de datos no está disponible",
          "No se pudo conectar con la base de datos. Revisa que el servidor esté encendido e "
          "intenta de nuevo."),
}


def create_app(application, secret_key=None, testing=False):
    secret_key = secret_key if secret_key is not None else config.FLASK_SECRET_KEY
    if not secret_key:
        raise ViajesAventuraError(MISSING_SECRET)

    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=secret_key,
        TESTING=testing,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=SESSION_MINUTES),
        WTF_CSRF_TIME_LIMIT=SESSION_MINUTES * 60,
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    app.extensions["viajes"] = application
    csrf.init_app(app)

    from web.auth import bp as auth_bp
    from web.admin import bp as admin_bp
    from web.client import bp as client_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(client_bp)
    app.register_blueprint(admin_bp)

    app.add_template_filter(format_clp, "clp")
    app.add_template_filter(format_date, "fecha")
    app.add_template_global(destination_photo, "foto")
    app.add_template_global(trip_photo, "foto_viaje")
    app.add_template_global(credits, "creditos_fotos")
    _register_request_hooks(app)
    _register_error_handlers(app)
    return app


def format_clp(amount):
    return "$" + f"{int(amount):,}".replace(",", ".")


def format_date(value):
    return value.strftime("%d-%m-%Y") if value else ""


def current_services():
    if "services" not in g:
        from flask import current_app
        application = current_app.extensions["viajes"]
        g.services = build_services(application.database, g.user, application.clock)
    return g.services


def _register_request_hooks(app):
    @app.before_request
    def load_user():
        g.user = None
        user_id = session.get("user_id")
        if user_id is None:
            return
        user = UserRepository(app.extensions["viajes"].database).get_by_id(user_id)
        if user is None:
            session.clear()
            return
        g.user = Session(user.id, user.full_name, user.role)

    @app.context_processor
    def inject_user():
        from web.forms import ActionForm
        user = g.get("user")
        return {"user": user, "logout_form": ActionForm() if user else None,
                "fondo": page_backdrop(request.endpoint, user),
                "fondo_extra": extra_backdrop(request.endpoint)}

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'"
        )
        if g.get("user") is not None:
            response.headers["Cache-Control"] = "no-store"
        return response


def _error_page(status):
    title, text = ERROR_PAGES[status]
    return render_template("error.html", status=status, title=title, text=text), status


def _previous_page():
    from web.auth import safe_next
    parts = urlparse(request.referrer or "")
    if parts.netloc == request.host:
        target = safe_next(parts.path + (f"?{parts.query}" if parts.query else ""))
        if target:
            return target
    return url_for("auth.home")


def _register_error_handlers(app):
    @app.errorhandler(PermissionDeniedError)
    def permission_denied(_error):
        return _error_page(403)

    @app.errorhandler(NotFoundError)
    def not_found_error(_error):
        return _error_page(404)

    @app.errorhandler(DatabaseError)
    def database_down(_error):
        return _error_page(503)

    @app.errorhandler(CSRFError)
    def csrf_failed(_error):
        return _error_page(400)

    @app.errorhandler(ViajesAventuraError)
    def rule_broken(error):
        if request.method != "POST":
            return _error_page(404)
        flash(str(error), "error")
        return redirect(_previous_page())

    for status in (400, 403, 404, 405, 500):
        app.register_error_handler(status, lambda _error, status=status: _error_page(status))
