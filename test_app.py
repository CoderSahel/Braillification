import io
import os
import re
import tempfile

import fitz
import pytest

os.environ['DATABASE_URL'] = 'sqlite://'
os.environ['UPLOAD_FOLDER'] = tempfile.mkdtemp()

import main  # noqa: E402
from alphaToBraille import translate  # noqa: E402


# The expected braille was checked with liblouis, the standard braille library.
@pytest.mark.parametrize('text, braille', [
    ('The people like this knowledge.', '⠠⠮ ⠏ ⠇ ⠹ ⠅⠲'),
    ('Room 3a costs 1,250.50', '⠠⠗⠕⠕⠍ ⠼⠉⠰⠁ ⠉⠕⠎⠞⠎ ⠼⠁⠂⠃⠑⠚⠲⠑⠚'),
    ('plan b, but', '⠏⠇⠁⠝ ⠰⠃⠂ ⠃'),
    ('CD and NASA', '⠰⠠⠠⠉⠙ ⠯ ⠠⠠⠝⠁⠎⠁'),
    ('He was in. It was!', '⠠⠓⠑ ⠴ ⠊⠝⠲ ⠠⠭ ⠺⠁⠎⠖'),
    ('"You can not"', '⠦⠠⠽ ⠉ ⠝⠴'),
    ("(don't) 1/2", '⠐⠣⠙⠕⠝⠄⠞⠐⠜ ⠼⠁⠸⠌⠼⠃'),
    ('café ﬁne', '⠉⠁⠋⠘⠌⠑ ⠋⠊⠝⠑'),
    ('one\n\ntwo', '⠕⠝⠑\n\n⠞⠺⠕'),
    ('ह', '?'),
    ('', ''),
])
def test_translate(text, braille):
    assert translate(text) == braille


def test_quotes_do_not_depend_on_earlier_text():
    assert translate('"a') == translate('"a')


def make_pdf(*pages):
    pdf = fitz.open()
    for text in pages:
        pdf.new_page().insert_text((72, 72), text)
    return pdf.tobytes()


@pytest.fixture(autouse=True)
def setup():
    main.app.config.update(WTF_CSRF_ENABLED=False, MAIL_USERNAME=None, MAIL_PASSWORD=None,
                           MAIL_SUPPRESS_SEND=True)
    main.mail.init_app(main.app)
    main.bcrypt._log_rounds = 4  # Fast password hashing, for tests only.
    with main.app.app_context():
        main.db.drop_all()
        main.db.create_all()


def person(name):
    client = main.app.test_client()
    client.post('/register', data=dict(username=name, email=f'{name[-3:]}@example.com',
                                       password='password1', confirm_password='password1'))
    page = client.post('/', data=dict(email=f'{name[-3:]}@example.com', password='password1'),
                       follow_redirects=True)
    assert b'Logged in Successfully!' in page.data
    return client


def upload(client, content, name='book.pdf'):
    return client.post('/upload_pdf', data={'pdf_file': (io.BytesIO(content), name)},
                       follow_redirects=True).get_data(as_text=True)


def pdf_text(response):
    assert response.mimetype == 'application/pdf'
    return ''.join(page.get_text() for page in fitz.open(stream=response.data))


@pytest.mark.parametrize('path', ['/work', '/cnvt', '/send_mp3', '/logout'])
def test_login_is_needed(path):
    response = main.app.test_client().get(path)
    assert response.status_code == 302 and response.location.startswith('/?next=')


def test_pdf_becomes_braille():
    client = person('sahel')
    assert 'book.pdf' in upload(client, make_pdf('', 'The knowledge'))
    assert '⠠⠮ ⠅' in pdf_text(client.get('/cnvt'))


def test_long_lines_stay_on_the_page():
    pdf = fitz.open(stream=main.text_to_pdf('⠿ ' * 300 + '⠿' * 300).read())
    text = ''.join(page.get_text() for page in pdf)
    assert text.count('⠿') == 600
    right = max(word[2] for page in pdf for word in page.get_text('words'))
    assert right <= pdf[0].rect.width - 28


def test_people_cannot_see_each_others_files():
    first, second = person('first'), person('../../second')
    upload(first, make_pdf('alpha'), 'private.pdf')
    assert 'private.pdf' not in second.get('/work').get_data(as_text=True)
    assert b'Please upload a PDF first!' in second.get('/cnvt', follow_redirects=True).data
    upload(second, make_pdf('zebra'))
    assert translate('alpha') in pdf_text(first.get('/cnvt'))
    assert sorted(os.listdir(main.app.config['UPLOAD_FOLDER'])) == ['1.pdf', '2.pdf']


def test_unusable_files_are_refused():
    client = person('sahel')
    assert 'No text was found' in upload(client, b'not a pdf')
    assert 'No text was found' in upload(client, make_pdf(''))
    assert 'No file was chosen' in client.post('/upload_pdf',
                                               follow_redirects=True).get_data(as_text=True)
    assert 'too big' in upload(client, b'0' * (21 * 1024 * 1024))


def test_logout_deletes_the_file():
    client = person('sahel')
    upload(client, make_pdf('alpha'))
    client.get('/logout')
    assert '1.pdf' not in os.listdir(main.app.config['UPLOAD_FOLDER'])


def test_mp3(monkeypatch):
    client = person('sahel')
    upload(client, make_pdf('alpha'))
    monkeypatch.setattr(main, 'text_to_speech', lambda text: io.BytesIO(text.encode()))
    response = client.get('/send_mp3')
    assert response.mimetype == 'audio/mpeg' and response.data == b'alpha'

    def fail(text):
        raise main.gTTSError('busy')
    monkeypatch.setattr(main, 'text_to_speech', fail)
    assert b'could not be made' in client.get('/send_mp3', follow_redirects=True).data


def test_register_checks():
    client = main.app.test_client()
    data = dict(username='sahel', email='a@example.com', password='short', confirm_password='short')
    assert b'at least 8' in client.post('/register', data=data).data
    data.update(password='é' * 40, confirm_password='é' * 40)
    assert b'too long' in client.post('/register', data=data).data


def test_password_reset():
    person('sahel')
    client = main.app.test_client()
    assert client.get('/reset_password').status_code == 404
    assert b'Forgot Password' not in client.get('/').data
    main.app.config.update(MAIL_USERNAME='me@example.com', MAIL_PASSWORD='x')
    main.app.config['MAIL_DEFAULT_SENDER'] = 'me@example.com'
    main.mail.init_app(main.app)
    main.bcrypt._log_rounds = 4  # Fast password hashing, for tests only.
    assert b'Forgot Password' in client.get('/').data
    with main.mail.record_messages() as sent:
        client.post('/reset_password', data=dict(email='nobody@example.com'))
        client.post('/reset_password', data=dict(email='hel@example.com'))
    assert len(sent) == 1
    link = re.search(r'http://localhost(\S+)', sent[0].body).group(1)
    data = dict(password='password2', confirm_password='password2')
    assert b'has been updated' in client.post(link, data=data, follow_redirects=True).data
    assert b'invalid or expired' in client.post(link, data=data, follow_redirects=True).data
    login = client.post('/', data=dict(email='hel@example.com', password='password2'))
    assert login.location == '/work'


def test_forms_need_a_token():
    main.app.config['WTF_CSRF_ENABLED'] = True
    page = main.app.test_client().post('/upload_pdf', follow_redirects=True)
    assert b'open for too long' in page.data
