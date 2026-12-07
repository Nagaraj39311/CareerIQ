from app.services.resume_service import analyze_resume_text


def analyze(text: str) -> dict:
    return analyze_resume_text(text)
