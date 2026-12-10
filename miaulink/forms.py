from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Length


class LoginForm(FlaskForm):
    username = StringField("Usuário", validators=[DataRequired(), Length(max=128)])
    password = PasswordField("Senha", validators=[DataRequired(), Length(max=256)])
    submit = SubmitField("Entrar")


class UrlForm(FlaskForm):
    url = StringField("URL", validators=[DataRequired(), Length(max=2048)])
    submit = SubmitField("Encurtar")


class LogoutForm(FlaskForm):
    submit = SubmitField("Sair")
