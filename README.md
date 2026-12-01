# Dr. Nebil Tamene portfolio and appointments

A Django 5.2 site with a public portfolio, an appointment request form and a staff queue at `/admin/`. The site uses Addis Ababa time. The portfolio's clinic details are based on [Ethio Tebib Hospital's public profile](https://ethiotebibhospital.com/doctors/dr-nebil-tamene/). The hero image is an illustration.

## Run locally

Python 3.11 or later is supported by this setup.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export DJANGO_DEBUG=1
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. Staff sign in at `http://127.0.0.1:8000/admin/`.

## Appointment workflow

1. A patient submits a name, callback number, preferred date and time window. The site returns a request reference.
2. Staff open **Appointment requests** in Django admin and filter for **Pending**.
3. Staff call the patient, enter the agreed date and time, and set the request to **Confirmed**. Staff can also mark a request **Declined**, **Cancelled** or **Completed**.
4. To grant queue access without superuser privileges, create a staff account and give it **Can view appointment request** and **Can change appointment request**. Grant delete permission only to staff who handle removal requests.

The form accepts preferences up to 60 days ahead, Monday through Saturday. Saturdays offer the morning window. The booking queue is reviewed in admin and staff contact patients by phone. There are no automated notifications. The database rejects repeated active requests for the same phone number, date and window, and prevents staff from confirming the same start time twice.

## Deploy on the existing Passenger host

1. Point the Passenger Python application to the project directory and its Python 3.11+ virtual environment. Use `passenger_wsgi.py` and the `application` callable.
2. Set `DJANGO_SECRET_KEY` to a new, stable, random value in the hosting environment. Keep `DJANGO_DEBUG=0`. Set `DJANGO_ALLOWED_HOSTS` if the live hostname differs from `drnebilortho.com,www.drnebilortho.com`.
3. Configure HTTPS on the host. If a trusted proxy terminates TLS and overwrites `X-Forwarded-Proto`, set `DJANGO_TRUST_PROXY_HTTPS=1`. Set `DJANGO_CSRF_TRUSTED_ORIGINS` only if the actual proxy setup requires additional trusted origins.
4. If reusing the existing database, back it up before migration. Keep SQLite outside any public document root. Set `DJANGO_DB_PATH` if using a persistent database path outside the release directory. The Passenger process needs write access to the database and its containing directory.
5. Run the commands below in the app virtual environment with the same environment variables Passenger uses. Restart the application from the hosting panel, then open the public page and admin over HTTPS. Verify that clinic staff can see a test request and confirm the clinic hours and phone contact before opening bookings.

```sh
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser  # Only if you need a new admin account
```

## Verify

```sh
DJANGO_DEBUG=1 python manage.py check
DJANGO_DEBUG=1 python manage.py test
```
