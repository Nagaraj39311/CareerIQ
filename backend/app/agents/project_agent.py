def recommend(target_role: str, experience_level: str, missing_skills: list[str]) -> list[dict]:
    stack = ", ".join(missing_skills[:4]) if missing_skills else "Python, FastAPI, SQL"
    return [{
        "title": f"Career Intelligence {target_role.title()} Platform",
        "problem_statement": f"Create a verifiable portfolio project that demonstrates {target_role} capabilities.",
        "description": "Build an end-to-end application with authenticated users, relational data, role-based access, and measurable career insights.",
        "technology_stack": stack,
        "difficulty": "intermediate" if experience_level != "beginner" else "beginner",
        "core_features": "User authentication, dashboard, CRUD workflows, analytics, automated tests",
        "skills_gained": ", ".join(missing_skills[:5]) if missing_skills else target_role,
        "roadmap": "Week 1: requirements and schema. Week 2: core features. Week 3: tests and deployment.",
        "reason": "This project maps directly to your target role and closes identified skill gaps.",
    }]
