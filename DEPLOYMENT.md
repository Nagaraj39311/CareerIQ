# CareerIQ Deployment Guide

## Supported Hosting

- Backend: Render, Railway, Fly.io, or another Python container host
- Frontend: Vercel, Netlify, Cloudflare Pages, GitHub Pages, or static nginx
- Database: Hosted MySQL 8

## 1. Production Environment

Generate a secret:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Configure the backend with:

```dotenv
APP_ENV=production
SECRET_KEY=<generated-secret>
DATABASE_URL=mysql+pymysql://<user>:<password>@<host>:3306/careeriq
CORS_ORIGINS=https://your-careeriq-frontend.example
AI_PROVIDER=gemini
GEMINI_API_KEY=<optional-provider-key>
OPENAI_API_KEY=<optional-provider-key>
ADZUNA_APP_ID=<optional-job-search-provider-id>
ADZUNA_APP_KEY=<optional-job-search-provider-key>
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

Do not commit `.env` or API keys.

Adzuna credentials power external job search. Listings are source-labeled and retain their provider application links. LinkedIn, Internshala, and Naukri need separate approved partner integrations; scraping is not used.

## 2. Deploy the Backend

### Render

The repository includes `backend/render.yaml`.

1. Create a hosted MySQL database.
2. Create a Render Blueprint from the repository.
3. Set `DATABASE_URL`.
4. Set `CORS_ORIGINS` to the exact frontend origin.
5. Apply the database migration against the configured database before deploying.
6. Deploy.
7. Verify `https://<backend-host>/health` and `/ready`.

The included Render start command runs Uvicorn only; it does not apply migrations.
For a new, empty database, run `alembic upgrade head` from the backend directory.
For an existing database, take a backup and compare its schema with the initial migration
before upgrading. If the schema already matches but has no Alembic version record, use
`alembic stamp head` only after that comparison. Do not stamp a schema that differs.

For manual Render deployment:

- Root directory: `backend`
- Build: `pip install -r requirements.txt`
- Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Liveness: `/health`
- Readiness (includes database): `/ready`

### Docker

From the project root:

```bash
docker compose up --build
```

Services:

- Frontend: `http://localhost:5500`
- API: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`
- MySQL: `localhost:3306`

Replace compose credentials before any public deployment.

## 3. Deploy the Frontend

Deploy the `frontend/` directory as static files.

The frontend pages that load `js/api.js` have a `careeriq-api-url` meta tag. Set its content to the deployed backend URL:

```html
<meta name="careeriq-api-url" content="https://careeriq-2dqa.onrender.com">
```

The frontend API client uses this value for all requests; its fallback is the same backend URL. `localStorage.careeriq_api_url` is only used when a page has no API URL meta tag.

Do not place API keys in frontend JavaScript or HTML.

## 4. Configure CORS

Set the backend origin exactly, with no trailing slash:

```dotenv
CORS_ORIGINS=https://careeriq-frontend-lac.vercel.app
```

Multiple origins can be comma-separated:

```dotenv
CORS_ORIGINS=https://careeriq.example.com,https://www.careeriq.example.com
```

## 5. Database Migration

Application startup does not create or alter tables. `/ready` checks that the `users`
table is queryable, so it reports 503 when the database connection or auth schema is
unavailable. Run the required migration before deploying new code.
The initial migration is a fixed schema snapshot and is intentionally irreversible. For an existing
database, take a backup and compare its schema with the migration before using `alembic stamp head`;
stamping is safe only when the schema already matches. If it does not, write and review a reconciliation
migration rather than dropping or recreating tables.

MySQL reference setup:

```bash
mysql -u root -p < database/schema.sql
mysql -u root -p careeriq < database/seed.sql
```

## 6. Upload Storage

Development uploads are written to `backend/uploads`.

For production:

- Use persistent disk or object storage
- Validate PDF content and size
- Store the public-safe file path or object key
- Keep database records separate from binary PDF content
- Apply retention and account-deletion policies

## 7. Release Verification

- [ ] `GET /health` returns 200
- [ ] `GET /ready` returns 200 after database configuration
- [ ] `GET /docs` loads
- [ ] CORS permits the frontend origin
- [ ] Registration and login work
- [ ] Protected endpoints reject missing JWT values
- [ ] Student data is isolated
- [ ] Admin routes reject student accounts
- [ ] PDF upload works
- [ ] Database persists across restarts
- [ ] AI credentials are configured only in the backend
- [ ] Frontend uses the production API URL
