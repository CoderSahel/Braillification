# Braillification

A Flask web app that turns a PDF into braille (as a PDF) or speech (as an MP3).

- **Live app:** https://braillification-sahel.onrender.com (free server, so the first visit can take a minute)
- **About the project:** https://codersahel.github.io/Braillification/

It helps visually impaired students read books, manuals and lessons, and helps sighted people learn braille. We made it for the Google Solution Challenge 2023, under the United Nations goal of Quality Education.

## Use it

1. Sign up and log in.
2. Choose a PDF and click **Upload**.
3. Click **Convert to Braille** or **Download MP3**.

## Run it on your computer

Needs Python 3.9 or newer.

```bash
git clone https://github.com/CoderSahel/Braillification.git
cd Braillification
python3 -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Open http://127.0.0.1:5000/.

Run the tests with `pip install pytest`, then `python -m pytest`.

## Settings

All are optional environment variables.

| Name | What it does |
|---|---|
| `SECRET_KEY` | Signs the login cookies. Without it, everyone is logged out at each restart. |
| `DATABASE_URL` | Where accounts are kept. Default: a SQLite file in `instance/`. |
| `COOKIE_SECURE` | Set to `1` when the site runs on https. |
| `MAIL_USERNAME`, `MAIL_PASSWORD` | A Gmail address and its app password. They turn on "Forgot Password?". |

## How it works

- `main.py`: pages, accounts, reading the PDF, making the braille PDF and the MP3
- `alphaToBraille.py`: the translator, with the rules explained at the top
- `mapAlphaToBraille.py`: the braille signs

The braille follows Unified English Braille. Common words such as "the" become one sign; longer words are spelled out.

## Limits

- English only, and the PDF must contain text. Scanned pages are pictures, so they are refused.
- PDFs up to 20 MB, and up to 20,000 letters for an MP3.
- The MP3 is made by Google's speech service, so the text is sent to Google.
- Your PDF is deleted when you log out or upload another one.

## Team

Sahel Bej, Debjit Daw, Snahanku Karar and Priyanshu
