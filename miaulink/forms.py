from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, Regexp


class LoginForm(FlaskForm):
    username = StringField("Usuário", validators=[DataRequired(), Length(max=128)])
    password = PasswordField("Senha", validators=[DataRequired(), Length(max=256)])
    submit = SubmitField("Entrar")


class RegisterForm(FlaskForm):
    username = StringField(
        "Usuário",
        validators=[
            DataRequired(),
            Length(min=3, max=128),
            Regexp(r"^[A-Za-z0-9_]+$", message="Use apenas letras, números e underscore."),
        ],
    )
    password = PasswordField("Senha", validators=[DataRequired(), Length(min=12, max=256)])
    submit = SubmitField("Criar conta")


class UrlForm(FlaskForm):
    url = StringField("URL", validators=[DataRequired(), Length(max=2048)])
    submit = SubmitField("Encurtar")


class LogoutForm(FlaskForm):
    submit = SubmitField("Sair")


class LinkForm(FlaskForm):
    url = StringField("URL", validators=[DataRequired(), Length(max=2048)])
    custom_code = StringField("Código personalizado", validators=[Length(max=32)])
    expires_at = StringField("Expira em (opcional)", validators=[Length(max=32)])
    submit = SubmitField("Criar link")
