import json

from app.services.ai_provider import AIProviderError, configured_provider, generate_career_response

QUESTION_BANK = {
    "technical": "Explain a difficult technical problem you solved and how you validated the solution.",
    "hr": "Tell me about yourself and describe one strength with a real example.",
    "python": "Explain decorators in Python and provide a practical use case.",
    "java": "Explain object-oriented principles and their practical application.",
    "sql": "Explain JOIN types and when you would use each one.",
    "dsa": "Explain time and space complexity and compare two common sorting approaches.",
}


def create_questions(interview_type: str, target_role: str, difficulty: str) -> list[str]:
    first = QUESTION_BANK.get(interview_type.lower(), QUESTION_BANK["technical"])
    return [
        first,
        f"What would you build first when joining as a {target_role}, and how would you validate it?",
        f"At {difficulty} difficulty, how would you investigate a production issue relevant to {target_role}?",
        "Describe a project decision you made, the trade-offs you considered, and the result.",
    ]


async def generate_questions_with_ai(interview_type: str, target_role: str, difficulty: str) -> dict:
    fallback = create_questions(interview_type, target_role, difficulty)
    if not configured_provider():
        return {
            "questions": fallback,
            "ai_generated": False,
            "generation_notice": "AI provider is not configured; using the built-in role-specific question set.",
        }

    prompt = (
        "Generate four distinct, relevant questions for a mock interview. Return only a JSON array "
        "of four strings. Do not include answers or markdown.\n"
        f"Interview type: {interview_type}\nTarget role: {target_role}\nDifficulty: {difficulty}"
    )
    try:
        generated = await generate_career_response(prompt, json.dumps(fallback))
        questions = json.loads(generated)
        if (
            not isinstance(questions, list)
            or not 3 <= len(questions) <= 6
            or not all(isinstance(question, str) and question.strip() for question in questions)
        ):
            raise ValueError("AI returned an invalid question list")
        return {"questions": questions, "ai_generated": True, "generation_notice": None}
    except (AIProviderError, ValueError, TypeError, json.JSONDecodeError):
        return {
            "questions": fallback,
            "ai_generated": False,
            "generation_notice": "AI question generation was unavailable; using the built-in role-specific question set.",
        }


def evaluate(answer: str) -> dict:
    text = answer.strip()
    words = text.split()
    lower = text.lower()
    if not words:
        return {
            "score": 0.0,
            "feedback": "No answer was provided.",
            "improved_answer": "Answer the question directly, then explain your reasoning and give a relevant example.",
            "correctness": "Not assessed",
            "communication_quality": "No answer",
            "areas_for_improvement": ["Provide an answer to the question"],
            "recommended_topics": ["Review the interview question"],
            "evaluation_method": "deterministic",
        }

    score = 20
    if len(words) >= 20:
        score += 20
    if len(words) >= 50:
        score += 15
    if any(marker in lower for marker in ("for example", "for instance", "i built", "i implemented", "i measured")):
        score += 20
    if any(marker in lower for marker in ("because", "therefore", "first", "then", "finally")):
        score += 15
    if any(marker in lower for marker in ("test", "trade-off", "result", "impact", "metric")):
        score += 10
    score = min(100.0, float(score))
    feedback = (
        "Your answer includes useful detail and a clear example."
        if score >= 70
        else "Add relevant detail, explain your reasoning, and include a concrete example or outcome."
    )
    return {
        "score": score,
        "feedback": feedback,
        "improved_answer": "Structure your response as context, action, reasoning, and measurable result.",
        "correctness": "Requires technical review",
        "communication_quality": "Detailed" if len(words) >= 20 else "Too brief",
        "areas_for_improvement": ["Add a concrete example", "Explain validation and outcomes"],
        "recommended_topics": ["Core concepts", "Testing", "Communicating technical decisions"],
        "evaluation_method": "deterministic",
    }


async def evaluate_with_ai(question: str, answer: str, target_role: str) -> dict:
    fallback = evaluate(answer)
    if not configured_provider():
        fallback["evaluation_notice"] = "AI provider is not configured; feedback uses transparent answer-structure heuristics."
        return fallback

    prompt = (
        "Evaluate this mock-interview answer for a student. Be constructive and do not claim facts "
        "not supported by the response. Return only a JSON object with keys: score (number 0-100), "
        "feedback (string), improved_answer (string), correctness (string), "
        "communication_quality (string), areas_for_improvement (array of strings), "
        "recommended_topics (array of strings).\n"
        f"Target role: {target_role}\nQuestion: {question}\nAnswer: {answer}"
    )
    try:
        generated = await generate_career_response(prompt, json.dumps(fallback))
        result = json.loads(generated)
        required = (
            "score", "feedback", "improved_answer", "correctness",
            "communication_quality", "areas_for_improvement", "recommended_topics",
        )
        if any(key not in result for key in required):
            raise ValueError("AI response is missing evaluation fields")
        score = float(result["score"])
        if not 0 <= score <= 100:
            raise ValueError("AI response contains an invalid score")
        for key in required[1:5]:
            if not isinstance(result[key], str):
                raise ValueError("AI response contains an invalid text field")
        for key in required[5:]:
            if not isinstance(result[key], list) or not all(isinstance(item, str) for item in result[key]):
                raise ValueError("AI response contains an invalid list field")
        result["score"] = round(score, 1)
        result["evaluation_method"] = configured_provider()
        return result
    except (AIProviderError, ValueError, TypeError, json.JSONDecodeError):
        fallback["evaluation_notice"] = "AI evaluation was unavailable; feedback uses transparent answer-structure heuristics."
        return fallback
