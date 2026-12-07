# CareerIQ Final Handoff

## Project Location

```text
/Users/nagarajkalburgi/Downloads/ai resume analyzer
```

## Local Services

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

```bash
cd frontend
python3 -m http.server 5500
```

## URLs

- Frontend: http://127.0.0.1:5500
- API root: http://127.0.0.1:8000
- API docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health
- Readiness: http://127.0.0.1:8000/ready

## Main Files

- Backend entry: `backend/app/main.py`
- Database models: `backend/app/models/models.py`
- Authentication: `backend/app/routes/auth.py`
- AI assistant: `backend/app/routes/assistant.py`
- Frontend API: `frontend/js/api.js`
- Database schema: `database/schema.sql`
- Deployment: `DEPLOYMENT.md`
- Presentation: `PRESENTATION.md`
- Demo: `DEMO_CHECKLIST.md`

## Tests

```bash
cd backend
source .venv/bin/activate
pytest -q app/tests
```

## Before a Public Release

- Replace development JWT secret
- Configure a hosted MySQL database
- Set production CORS origins
- Configure real Gemini/OpenAI credentials only in server environment variables
- Replace placeholder application URLs
- Seed the administrator with the secure script
- Run migrations
- Configure persistent PDF storage
- Deploy behind HTTPS
- Remove test accounts and seed data when appropriate
