from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.agents.project_agent import recommend as recommend_projects
from app.agents.roadmap_agent import generate as generate_roadmap
from app.agents.skill_gap_agent import analyze as analyze_skill_gap
from app.services.matching_service import match_skills, parse_skills


class CareerState(TypedDict, total=False):
    message: str
    context: dict
    intent: str
    response: str


def _classify(state: CareerState) -> CareerState:
    message = state["message"].lower()
    if any(term in message for term in ("resume", "cv")):
        intent = "resume"
    elif any(term in message for term in ("interview", "mock interview")):
        intent = "interview"
    elif any(term in message for term in ("internship", "job", "opportunit", "vacanc")):
        intent = "jobs"
    elif any(term in message for term in ("project", "portfolio")):
        intent = "projects"
    elif any(term in message for term in ("roadmap", "study plan", "learning plan")):
        intent = "roadmap"
    elif any(term in message for term in ("skill", "learn next", "learn first", "gap")):
        intent = "skills"
    else:
        intent = "career_guidance"
    return {"intent": intent}


def _resume_agent(state: CareerState) -> CareerState:
    resume = state["context"].get("resume")
    if not resume:
        response = "Upload your resume first. I can then summarize its score, detected skills, and missing sections."
    else:
        missing = ", ".join(resume.get("missing_sections", [])) or "none identified"
        skills = ", ".join(resume.get("extracted_skills", [])) or "none detected"
        response = (
            f"Your latest resume score is {resume.get('score', 'not available')}/100. "
            f"Detected skills: {skills}. Sections to review: {missing}."
        )
    return {"response": response}


def _skill_gap_agent(state: CareerState) -> CareerState:
    context = state["context"]
    role = context.get("target_role", "Software Engineer")
    gap = analyze_skill_gap(role, set(context.get("skills", [])))
    priorities = ", ".join(gap["priority"]) or "continue practicing your current skills"
    return {
        "response": (
            f"For {role}, your current structured skill match is {gap['score']}%. "
            f"Prioritize learning: {priorities}."
        )
    }


def _job_matching_agent(state: CareerState) -> CareerState:
    context = state["context"]
    jobs = context.get("jobs", [])
    skills = {skill.lower() for skill in context.get("skills", [])}
    ranked = []
    for job in jobs:
        match = match_skills(skills, parse_skills(job.get("required_skills")))
        ranked.append((match["score"], job, match))
    ranked.sort(key=lambda result: result[0], reverse=True)
    if not ranked:
        return {"response": "No active listings are available right now. Try Job Explorer with another location or check back later."}
    score, job, match = ranked[0]
    missing = ", ".join(match["missing"]) or "none"
    return {
        "response": (
            f"Your strongest current match is {job['title']} at {job['company']} "
            f"({score}% skill match). Missing required skills: {missing}. "
            "Open Job Explorer to review the source listing and apply."
        )
    }


def _interview_agent(state: CareerState) -> CareerState:
    role = state["context"].get("target_role", "your target role")
    return {
        "response": (
            f"Interview Studio can prepare a practice session for {role}. "
            "Choose a technical or HR interview and submit each answer to receive feedback."
        )
    }


def _project_agent(state: CareerState) -> CareerState:
    context = state["context"]
    role = context.get("target_role", "Software Engineer")
    gap = analyze_skill_gap(role, set(context.get("skills", [])))
    project = recommend_projects(role, "entry", gap["missing"])[0]
    return {
        "response": (
            f"Project idea for {role}: {project['title']}. "
            f"Build it with {project['technology_stack']}. "
            f"It targets these skills: {project['skills_gained']}."
        )
    }


def _roadmap_agent(state: CareerState) -> CareerState:
    context = state["context"]
    role = context.get("target_role", "Software Engineer")
    gap = analyze_skill_gap(role, set(context.get("skills", [])))
    tasks = generate_roadmap(role, gap["missing"])
    topics = ", ".join(task["title"] for task in tasks[:4])
    return {
        "response": (
            f"Your {role} learning path starts with: {topics}. "
            "Open Learning Roadmap to generate and track the complete plan."
        )
    }


def _career_guidance_agent(state: CareerState) -> CareerState:
    context = state["context"]
    role = context.get("target_role", "your target role")
    skills = ", ".join(context.get("skills", [])) or "no skills recorded yet"
    return {
        "response": (
            f"For {role}, keep your profile current ({skills}), build a project that demonstrates "
            "your skills, and practice explaining your decisions with measurable examples."
        )
    }


_builder = StateGraph(CareerState)
_builder.add_node("classify", _classify)
_builder.add_node("resume", _resume_agent)
_builder.add_node("skills", _skill_gap_agent)
_builder.add_node("jobs", _job_matching_agent)
_builder.add_node("interview", _interview_agent)
_builder.add_node("projects", _project_agent)
_builder.add_node("roadmap", _roadmap_agent)
_builder.add_node("career_guidance", _career_guidance_agent)
_builder.add_edge(START, "classify")
_builder.add_conditional_edges(
    "classify",
    lambda state: state["intent"],
    {
        "resume": "resume",
        "skills": "skills",
        "jobs": "jobs",
        "interview": "interview",
        "projects": "projects",
        "roadmap": "roadmap",
        "career_guidance": "career_guidance",
    },
)
for _node in ("resume", "skills", "jobs", "interview", "projects", "roadmap", "career_guidance"):
    _builder.add_edge(_node, END)

career_graph = _builder.compile()


def route_message(message: str, context: dict) -> tuple[str, str]:
    result = career_graph.invoke({"message": message, "context": context})
    return result["intent"], result["response"]
