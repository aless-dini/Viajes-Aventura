from flask_wtf import FlaskForm
from wtforms import EmailField, HiddenField, PasswordField, StringField
from wtforms.validators import InputRequired, Length


class LoginForm(FlaskForm):
    email = EmailField("Correo", validators=[
        InputRequired("Escribe tu correo."), Length(max=150)])
    password = PasswordField("Contraseña", validators=[
        InputRequired("Escribe tu contraseña."), Length(max=200)])
    next = HiddenField()


class RegisterForm(FlaskForm):
    full_name = StringField("Nombre completo", validators=[
        InputRequired("Escribe tu nombre completo."), Length(max=120)])
    email = EmailField("Correo", validators=[
        InputRequired("Escribe tu correo."), Length(max=150)])
    password = PasswordField("Contraseña", validators=[
        InputRequired("Escribe una contraseña."), Length(max=200)])
    password_confirmation = PasswordField("Repite la contraseña", validators=[
        InputRequired("Repite la contraseña."), Length(max=200)])


class ActionForm(FlaskForm):
    pass


def first_error(form):
    for messages in form.errors.values():
        if messages:
            return messages[0]
    return "Revisa los datos del formulario."
