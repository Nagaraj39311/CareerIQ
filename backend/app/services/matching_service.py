import re


def parse_skills(raw: str | None) -> set[str]:
    if not raw:
        return set()
    return {item.strip().lower() for item in re.split(r"[,|]", raw) if item.strip()}


def match_skills(student_skills: set[str], required_skills: set[str]) -> dict:
    matched = sorted(student_skills & required_skills)
    missing = sorted(required_skills - student_skills)
    if not required_skills:
        score = 50.0
    else:
        score = round(len(matched) / len(required_skills) * 100, 1)
    return {"score": score, "matched": matched, "missing": missing}
