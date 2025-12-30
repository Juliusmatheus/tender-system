# NTOP (National Tender & Opportunities Platform) — MVP

This is a Django MVP implementing the core SRS flow:

- Applicant → Login → Browse tenders → Eligibility check → Upload documents → Submit application → Stored + confirmation email
- Publisher → Create tenders → Review applications → Shortlist / Award / Reject → Applicant notified (email printed to console)

## Run locally (Windows PowerShell)

From the project folder:

```powershell
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py runserver 8000
```

Open:

- Home: `http://127.0.0.1:8000/`
- Sign up: `http://127.0.0.1:8000/accounts/signup/`
- Publisher dashboard (publisher users only): `http://127.0.0.1:8000/publisher/`
- Admin: `http://127.0.0.1:8000/admin/`

## Create an admin user (Django admin)

```powershell
.\.venv\Scripts\python manage.py createsuperuser
```

## Promote an existing user to admin

```powershell
.\.venv\Scripts\python manage.py promote_user yourusername
```

## Notes

- Email is configured to **console backend**, so “emails” appear in the terminal where you run the server.
- File uploads go into `media/` (served automatically in DEBUG mode).

## Architecture implementation (your diagrams)

This repo now supports the architecture you shared:

- **PostgreSQL**: primary relational DB (users/tenders/applications)
- **MongoDB**: audit logs (actions + notification events)
- **Object Storage (S3)**: uploads stored in **MinIO** locally (S3-compatible)
- **API Gateway**: **Nginx** reverse proxy with rate limiting + security headers

### Run the “diagram architecture” locally with Docker

Prerequisite: Docker Desktop installed.

1) Create `env.local` (copy from `env.example`):

- Copy `env.example` → `env.local`

2) Start the stack:

```powershell
docker compose up --build
```

3) Open via the API gateway:

- Gateway URL: `http://127.0.0.1:8080/`

Notes:
- Django app still exposes `http://127.0.0.1:8000/` directly, but the gateway is the “official” entrypoint in this architecture.
- MinIO console: `http://127.0.0.1:9001/` (login uses `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`)


