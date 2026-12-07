from app.services.matching_service import match_skills


def match(student_skills: set[str], required_skills: set[str]) -> dict:
    return match_skills(student_skills, required_skills)
