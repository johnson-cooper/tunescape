from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo
from flask_wtf.file import FileField, FileRequired, FileAllowed



class SignUpForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Sign Up')

class SignInForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Sign In')

class UploadForm(FlaskForm):
    file = FileField('Select File', validators=[DataRequired()])
    song_name = StringField('Song Name', validators=[DataRequired()])
    artwork = FileField('Artwork', validators=[DataRequired()])  # Add optional artwork field
    description = TextAreaField('Description', validators=[DataRequired()])  # New field for description
    submit = SubmitField('Upload')