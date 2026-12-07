ROLE_SKILLS = {
    "python backend developer": {"python", "fastapi", "sql", "sqlalchemy", "docker", "git", "rest apis"},
    "java full stack developer": {"java", "spring", "javascript", "sql", "react", "git", "rest apis"},
    "software engineer": {"data structures", "algorithms", "git", "sql", "programming", "testing"},
    "ai/ml engineer": {"python", "machine learning", "pandas", "numpy", "pytorch", "data analysis", "git"},
    "data analyst": {"sql", "excel", "data analysis", "python", "tableau", "statistics"},
    "qa automation engineer": {"testing", "selenium", "python", "java", "git", "sql"},
}


def analyze(target_role: str, existing_skills: set[str]) -> dict:
    required = ROLE_SKILLS.get(target_role.lower(), {"git", "sql", "communication", "problem solving"})
    existing = {skill.lower() for skill in existing_skills}
    matched = sorted(required & existing)
    missing = sorted(required - existing)
    score = round(len(matched) / len(required) * 100, 1) if required else 0
    return {
        "target_role": target_role,
        "score": score,
        "matched": matched,
        "missing": missing,
        "priority": missing[:5],
        "practice_topics": missing[:8],
        "timeline": f"{max(2, len(missing) * 2)} weeks",
    }
