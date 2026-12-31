# ELORA backend (Django)

## Run it (Python 3.10+)
    python -m venv venv
    venv\Scripts\activate          (Mac/Linux: source venv/bin/activate)
    pip install -r requirements.txt
    python manage.py migrate       (creates the database and adds your products)
    python manage.py createsuperuser
    python manage.py runserver

Shop: http://127.0.0.1:8000  -  Admin: http://127.0.0.1:8000/admin

Open the site through that address, not by double-clicking the HTML file.

## Before going live
- Set DEBUG=0, SECRET_KEY and ALLOWED_HOSTS; use HTTPS and a server such as gunicorn.
- Run collectstatic and let the web server serve /static/ and /media/.
- Configure SMTP (EMAIL_BACKEND, EMAIL_HOST, EMAIL_USER, EMAIL_PASSWORD).
- Not included: online card payments, password reset, shared login rate limiting.
