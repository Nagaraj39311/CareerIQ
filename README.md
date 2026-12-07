# CareerIQ – AI Career Intelligence Platform

CareerIQ is a full-stack FastAPI and vanilla JavaScript application for resume analysis, career matching, learning roadmaps, interview preparation, project recommendations, and persistent AI career assistance.

## Features

- JWT registration and login with student and administrator roles
- Student profiles and technical skills
- PDF resume extraction and deterministic analysis
- Transparent job compatibility matching
- Career skill-gap analysis with readiness score
- Personalized learning roadmaps and task progress
- Mock interview questions, answer feedback, and final reports
- Role-specific project recommendations
- Persistent career assistant conversations
- LangGraph StateGraph routing across specialized career agents
- AI-generated mock interview questions and feedback when an AI provider is configured
- Admin analytics and job management
- Responsive HTML/CSS/JavaScript interface
- Persistent global light and dark themes across all frontend pages
- SQLAlchemy models and MySQL support

## Prerequisites

- Python 3.11+
- MySQL 8.x for production
- Modern browser

## Quick start

```bash
cd "/Users/nagarajkalburgi/Downloads/ai resume analyzer/backend"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# For a new, empty database only:
alembic upgrade head
uvicorn app.main:app --reload
```

The development configuration uses SQLite automatically unless `DATABASE_URL` is changed to MySQL.
For an existing database, follow the schema comparison and migration-adoption steps in [DEPLOYMENT.md](./DEPLOYMENT.md) instead of running the initial migration blindly.

Open another terminal:

```bash
cd "/Users/nagarajkalburgi/Downloads/ai resume analyzer/frontend"
python3 -m http.server 5500
```

Open `http://localhost:5500`.

API documentation:

- Swagger: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/health`
- Database readiness: `http://127.0.0.1:8000/ready`

## MySQL setup

```sql
CREATE DATABASE careeriq CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'careeriq'@'localhost' IDENTIFIED BY 'replace-with-a-strong-password';
GRANT ALL PRIVILEGES ON careeriq.* TO 'careeriq'@'localhost';
FLUSH PRIVILEGES;
```

Set:

```dotenv
DATABASE_URL=mysql+pymysql://careeriq:replace-with-a-strong-password@localhost:3306/careeriq
SECRET_KEY=generate-a-long-random-production-secret
```

Application startup does not modify the schema. Use `database/schema.sql` as the MySQL reference and `database/seed.sql` for sample listings.

### Alembic migrations

```bash
cd backend
source .venv/bin/activate
alembic upgrade head
```

For adopting an existing database, follow the backup and schema-comparison guidance in [DEPLOYMENT.md](./DEPLOYMENT.md) before stamping a revision.

### Seed an administrator

```bash
cd backend
source .venv/bin/activate
export ADMIN_EMAIL=admin@careeriq.local
export ADMIN_PASSWORD='replace-with-a-strong-admin-password'
python seed_admin.py
```

## Tests

```bash
cd backend
source .venv/bin/activate
pytest -q app/tests
```

## AI provider configuration

Set `AI_PROVIDER=gemini` or `AI_PROVIDER=openai` and the corresponding API key. Resume analysis and matching use deterministic functions; the career assistant uses the configured provider and relevant saved profile context.

Configure one provider with environment variables:

```dotenv
AI_PROVIDER=gemini
GEMINI_API_KEY=your-key
GEMINI_MODEL=gemini-2.0-flash
```

or:

```dotenv
AI_PROVIDER=openai
OPENAI_API_KEY=your-key
OPENAI_MODEL=gpt-4o-mini
```

When credentials are absent or a provider request fails, the assistant returns deterministic, database-backed career guidance instead of exposing an outage or inventing an AI result.

## Job search providers

Job Explorer combines CareerIQ-managed listings with the Adzuna job-search API. Adzuna credentials are optional for local development and must be configured on the backend:

```dotenv
ADZUNA_APP_ID=your-app-id
ADZUNA_APP_KEY=your-app-key
```

Register through [Adzuna's developer portal](https://developer.adzuna.com/overview). External listings identify their source and link to the original application page. Search coverage depends on the selected country and provider. There is no single API that exposes every job worldwide. LinkedIn, Internshala, and Naukri require approved APIs, partner feeds, or authorized data agreements; CareerIQ does not scrape those sites.

## Deployment

See [DEPLOYMENT.md](/Users/nagarajkalburgi/Downloads/ai%20resume%20analyzer/DEPLOYMENT.md) for Render, Docker, MySQL, CORS, frontend hosting, upload storage, and release verification instructions.

Never commit `.env` or credentials.
