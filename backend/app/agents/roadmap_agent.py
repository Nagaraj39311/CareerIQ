from app.agents.skill_gap_agent import ROLE_SKILLS


def generate(target_role: str, missing: list[str]) -> list[dict]:
    resources = [
        ("Official documentation", "Read the concept documentation and build a small example."),
        ("Hands-on practice", "Complete practical coding exercises for the selected topic."),
        ("Mini project", "Apply the topic in a repository that demonstrates the result."),
    ]
    topics = missing or sorted(ROLE_SKILLS.get(target_role.lower(), {"git", "sql"}))
    tasks = []
    for index, topic in enumerate(topics[:8], start=1):
        title, objective = resources[(index - 1) % len(resources)]
        tasks.append({
            "title": f"{topic.title()} — {title}",
            "description": objective,
            "week": (index - 1) // 2 + 1,
        })
    return tasks
