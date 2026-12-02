# ExampleForYou: a FastAPI web application

The example application built step by step in the **FastAPI** guide at
[codewalker.co.uk/notes/fastapi](https://www.codewalker.co.uk/notes/fastapi/): a blog with a
database, CRUD APIs and server-rendered pages, a contact form, user accounts, site
administration, Stripe payments and monitoring, deployed on OpenShift.

Built with FastAPI, SQLModel, Pydantic, Alembic and Jinja2.

## The code at each chapter

Each chapter of the guide ends with a git tag of the code at that point:

| Tag | Chapter |
|---|---|
| `ch01-getting-started` | Health API, settings, middleware, CORS, TLS, unit tests |
| `ch02-databases` | SQLModel, Pydantic schemas, Alembic migrations |
| `ch03-crud-apis` | Create, read, update and delete APIs, with tests |
| `ch04-web-pages` | Templates, blog pages, Markdown, image uploads, custom 404 |
| `ch05-contact-form` | Email with `smtplib`, contact form, CAPTCHA |
| `ch06-authentication` | Users, Argon2 passwords, JWT login cookie |
| `ch07-authorisation` | Post authors, owner-only editing, comments |
| `ch08-registration` | Registration, email verification, password reset |
| `ch09-site-admin` | Admin pages for users, comments and posts |
| `ch10-user-profile` | Profile page, profile images, password change |
| `ch11-payments` | Stripe Checkout and webhooks |
| `ch12-observability` | Prometheus metrics and logging |
| `ch13-openshift` | Container image and OpenShift manifests |

```text
git checkout ch04-web-pages
```

## Running it

Needs Python 3.11 or newer.

```text
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
mkdir -p mnt/db mnt/uploads
alembic upgrade head
python -m db.seed
fastapi dev main.py
```

Then open [http://localhost:8000](http://localhost:8000). Settings come from environment
variables or a `.env` file (see `config/settings.py`). To create a user to log in with:

```text
python -m db.create_user admin@example.com Ada Admin --author --superuser
```

Run the tests with `pytest`.

## Licence

The code is available under the [MIT licence](LICENSE).

## Third-party assets

`web/static` includes the [Clean Blog](https://github.com/StartBootstrap/startbootstrap-clean-blog)
theme by Start Bootstrap (MIT, see `web/static/LICENSE-clean-blog`), with Bootstrap, Font Awesome
and jQuery, and [EasyMDE](https://github.com/Ionaru/easy-markdown-editor) (MIT). They keep their own licences.
