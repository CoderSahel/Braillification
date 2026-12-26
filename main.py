import io
import os
import secrets
import textwrap

import fitz
from flask import (Flask, abort, flash, redirect, render_template, request, send_file, session,
                   url_for)
from flask_bcrypt import Bcrypt
from flask_login import (LoginManager, UserMixin, current_user, login_required, login_user,
                         logout_user)
from flask_mail import Mail, Message
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect, FlaskForm
from flask_wtf.csrf import CSRFError
from fpdf import FPDF
from gtts import gTTS
from gtts.tts import gTTSError
from itsdangerous import BadSignature, URLSafeTimedSerializer
from werkzeug.middleware.proxy_fix import ProxyFix
from wtforms import BooleanField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError

import alphaToBraille

# Google's speech service takes about 100 characters per request, so long texts are slow.
MAX_SPEECH_CHARS = 20_000
MAX_TEXT_CHARS = 500_000
RESET_LINK_SECONDS = 1800

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app)
os.makedirs(app.instance_path, exist_ok=True)
app.config.update(
    SECRET_KEY=os.environ.get('SECRET_KEY') or secrets.token_hex(32),
    SQLALCHEMY_DATABASE_URI=os.environ.get('DATABASE_URL') or 'sqlite:///site.db',
    UPLOAD_FOLDER=os.environ.get('UPLOAD_FOLDER') or os.path.join(app.instance_path, 'uploads'),
    MAX_CONTENT_LENGTH=20 * 1024 * 1024,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=os.environ.get('COOKIE_SECURE') == '1',
    REMEMBER_COOKIE_SECURE=os.environ.get('COOKIE_SECURE') == '1',
    REMEMBER_COOKIE_SAMESITE='Lax',
    MAIL_SERVER=os.environ.get('MAIL_SERVER', 'smtp.gmail.com'),
    MAIL_PORT=587,
    MAIL_USE_TLS=True,
    MAIL_USERNAME=os.environ.get('MAIL_USERNAME'),
    MAIL_PASSWORD=os.environ.get('MAIL_PASSWORD'),
    MAIL_DEFAULT_SENDER=os.environ.get('MAIL_USERNAME'),
)
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
mail = Mail(app)
CSRFProtect(app)
login_manager = LoginManager(app)
login_manager.login_view = 'log'
login_manager.login_message = 'Please log in first!'
login_manager.login_message_category = 'info'


def mail_is_set_up():
    return bool(app.config['MAIL_USERNAME'] and app.config['MAIL_PASSWORD'])


app.jinja_env.globals['mail_is_set_up'] = mail_is_set_up


# model
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(220), unique=True, nullable=False)
    password = db.Column(db.String(60), nullable=False)

    def get_reset_token(self):
        # Part of the old password hash is included, so a link works only once.
        return reset_serializer().dumps([self.id, self.password[-12:]])

    @staticmethod
    def verify_reset_token(token):
        try:
            user_id, old_password = reset_serializer().loads(token, max_age=RESET_LINK_SECONDS)
        except BadSignature:
            return None
        user = db.session.get(User, user_id)
        return user if user and user.password[-12:] == old_password else None


def reset_serializer():
    return URLSafeTimedSerializer(app.config['SECRET_KEY'], salt='reset-password')


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


with app.app_context():
    db.create_all()


# helper functions
def send_reset_email(user):
    link = url_for('reset_token', token=user.get_reset_token(), _external=True)
    mail.send(Message('BrailleHeads Password Reset Request', recipients=[user.email], body=(
        f'To reset your password, visit the following link: {link}\n\n'
        'If you did not make this request, simply ignore this email!')))


def upload_path():
    return os.path.join(app.config['UPLOAD_FOLDER'], f'{current_user.id}.pdf')


def remove_upload():
    session.pop('pdf_name', None)
    if os.path.exists(upload_path()):
        os.remove(upload_path())


def reader(filename):
    """Return the text of a PDF, or '' if it has none or cannot be read."""
    try:
        with fitz.open(filename, filetype='pdf') as pdf:
            return '\n'.join(page.get_text().strip() for page in pdf).strip()
    except (RuntimeError, ValueError):  # Damaged or locked with a password.
        return ''


def text_to_pdf(text):
    pdf = FPDF(orientation='P', unit='mm', format='A4')
    pdf.set_auto_page_break(True, margin=10)
    pdf.add_font('DejaVu', fname=os.path.join(app.root_path, 'DejaVuSansCondensed.ttf'))
    pdf.add_page()
    pdf.set_font('DejaVu', size=10)
    columns = int(pdf.epw / pdf.get_string_width('⠿')) - 1
    for line in text.split('\n'):
        for part in textwrap.wrap(line, columns) or ['']:
            pdf.cell(0, 5, part, new_x='LMARGIN', new_y='NEXT')
    return io.BytesIO(pdf.output())


def text_to_speech(text):
    audio = io.BytesIO()
    gTTS(text, lang='en', tld='co.uk').write_to_fp(audio)
    audio.seek(0)
    return audio


# forms
def fits_bcrypt(form, field):
    if len(field.data.encode()) > 72:
        raise ValidationError('That password is too long.')


class RegForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=2, max=20)])
    email = StringField('Email', validators=[DataRequired(), Email(), Length(max=220)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8), fits_bcrypt])
    confirm_password = PasswordField('Confirm Password',
                                     validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Sign Up')

    def validate_username(self, username):
        if User.query.filter_by(username=username.data).first():
            raise ValidationError('That username seems to be taken. Please choose a unique one')

    def validate_email(self, email):
        if User.query.filter_by(email=email.data).first():
            raise ValidationError('That email seems to be taken. Please choose a unique one')


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), fits_bcrypt])
    remember = BooleanField('Remember Me')
    submit = SubmitField('Login')


class RequestResetForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    submit = SubmitField('Request Password Reset')


class ResetPassword(FlaskForm):
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8), fits_bcrypt])
    confirm_password = PasswordField('Confirm Password',
                                     validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Reset Password')


# routing paths
@app.route('/work')
@login_required
def home():
    has_file = os.path.exists(upload_path())
    return render_template('front.html', name=session.get('pdf_name') if has_file else None)


@app.route('/upload_pdf', methods=['POST'])
@login_required
def upload_pdf():
    pdf_file = request.files.get('pdf_file')
    remove_upload()
    if not pdf_file or not pdf_file.filename:
        flash('No file was chosen!', 'danger')
        return redirect(url_for('home'))
    pdf_file.save(upload_path())
    text = reader(upload_path())
    if not text:
        remove_upload()
        flash('No text was found. Please choose a PDF that has text in it, not a scan.', 'danger')
    elif len(text) > MAX_TEXT_CHARS:
        remove_upload()
        flash('That PDF is too long. Please split it into smaller files.', 'danger')
    else:
        session['pdf_name'] = pdf_file.filename[:100]
        flash(f'{pdf_file.filename} was uploaded Successfully!', 'success')
    return redirect(url_for('home'))


@app.route('/register', methods=['GET', 'POST'])
def reg():
    if current_user.is_authenticated:
        flash(f'You are already Logged in as {current_user.username} !', 'success')
        return redirect(url_for('home'))
    form = RegForm()
    if form.validate_on_submit():
        password = bcrypt.generate_password_hash(form.password.data).decode()
        db.session.add(User(username=form.username.data, email=form.email.data, password=password))
        db.session.commit()
        flash(f'Account created for {form.username.data}! Login to Continue!', 'success')
        return redirect(url_for('log'))
    return render_template('register.html', form=form)


@app.route('/', methods=['GET', 'POST'])
def log():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and bcrypt.check_password_hash(user.password, form.password.data):
            login_user(user, remember=form.remember.data)
            flash('Logged in Successfully!', 'success')
            return redirect(url_for('home'))
        flash('Login Unsuccessful! Please recheck the email and password!', 'danger')
    return render_template('login.html', form=form)


def uploaded_text():
    text = reader(upload_path()) if os.path.exists(upload_path()) else ''
    if not text:
        flash('Please upload a PDF first!', 'danger')
    return text


@app.route('/cnvt')
@login_required
def my_function():
    text = uploaded_text()
    if not text:
        return redirect(url_for('home'))
    return send_file(text_to_pdf(alphaToBraille.translate(text)), mimetype='application/pdf',
                     as_attachment=True, download_name='BrailleHeads-convt.pdf')


@app.route('/send_mp3')
@login_required
def send_mp3():
    text = uploaded_text()
    if not text:
        return redirect(url_for('home'))
    if len(text) > MAX_SPEECH_CHARS:
        flash(f'That PDF is too long for an MP3. The limit is {MAX_SPEECH_CHARS:,} letters.',
              'danger')
        return redirect(url_for('home'))
    try:
        audio = text_to_speech(text)
    except (gTTSError, AssertionError):  # AssertionError: nothing in the text can be spoken.
        app.logger.exception('Speech failed')
        flash('The MP3 could not be made. Please try again in a few minutes.', 'danger')
        return redirect(url_for('home'))
    return send_file(audio, mimetype='audio/mpeg', as_attachment=True,
                     download_name='BrailleHeads-convt.mp3')


@app.route('/logout')
@login_required
def lout():
    remove_upload()
    logout_user()
    flash('Logged Out !', 'danger')
    return redirect(url_for('log'))


@app.route('/reset_password', methods=['GET', 'POST'])
def reset_request():
    if not mail_is_set_up():
        abort(404)
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    form = RequestResetForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user:
            send_reset_email(user)
        flash('If that email has an account, a link to reset the password is on its way!', 'info')
        return redirect(url_for('log'))
    return render_template('reset_request.html', form=form)


@app.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_token(token):
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    user = User.verify_reset_token(token)
    if user is None:
        flash('That is an invalid or expired token', 'warning')
        return redirect(url_for('log'))
    form = ResetPassword()
    if form.validate_on_submit():
        user.password = bcrypt.generate_password_hash(form.password.data).decode()
        db.session.commit()
        flash('Password has been updated!', 'success')
        return redirect(url_for('log'))
    return render_template('reset_token.html', form=form)


@app.errorhandler(413)
def too_large(error):
    flash('That file is too big. The limit is 20 MB.', 'danger')
    return redirect(url_for('home'))


@app.errorhandler(CSRFError)
def expired(error):
    flash('The page was open for too long. Please try again.', 'warning')
    return redirect(url_for('log'))


if __name__ == '__main__':
    app.run()
