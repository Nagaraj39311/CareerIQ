import os
import tempfile

import pytest


db_file = tempfile.NamedTemporaryFile(prefix="careeriq-test-", suffix=".db", delete=False)
db_file.close()
os.environ["DATABASE_URL"] = f"sqlite:///{db_file.name}"
os.environ["AI_PROVIDER"] = "none"
os.environ["GEMINI_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""
os.environ["ADZUNA_APP_ID"] = ""
os.environ["ADZUNA_APP_KEY"] = ""

from app.database import engine, Base
from app.models import models


Base.metadata.create_all(bind=engine)


@pytest.fixture(scope="session", autouse=True)
def isolated_test_database():
    yield
    engine.dispose()
    if os.path.exists(db_file.name):
        os.unlink(db_file.name)
