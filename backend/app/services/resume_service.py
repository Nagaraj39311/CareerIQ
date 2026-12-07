import re
import os
from typing import BinaryIO

import fitz

MAX_RESUME_SIZE_BYTES = 10 * 1024 * 1024
PDF_HEADER = b"%PDF-"


class ResumeUploadError(ValueError):
    pass


class ResumeTooLargeError(ResumeUploadError):
    pass


class InvalidResumePDFError(ResumeUploadError):
    pass


SKILLS = [
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C", "Go", "Rust",
    "React", "Angular", "Vue", "FastAPI", "Django", "Flask", "Spring",
    "SQL", "MySQL", "PostgreSQL", "MongoDB", "Redis", "Docker", "Kubernetes",
    "AWS", "Azure", "GCP", "Git", "Linux", "HTML", "CSS", "Machine Learning",
    "Deep Learning", "TensorFlow", "PyTorch", "Pandas", "NumPy", "Data Analysis",
]


def store_pdf_upload(source: BinaryIO, path: str, max_bytes: int = MAX_RESUME_SIZE_BYTES) -> None:
    size = 0
    header = bytearray()
    created = False
    completed = False

    try:
        with open(path, "xb") as target:
            created = True
            while chunk := source.read(64 * 1024):
                size += len(chunk)
                if size > max_bytes:
                    raise ResumeTooLargeError
                if len(header) < 1024:
                    header.extend(chunk[:1024 - len(header)])
                target.write(chunk)

        if PDF_HEADER not in header:
            raise InvalidResumePDFError
        completed = True
    finally:
        if created and not completed and os.path.exists(path):
            os.remove(path)


def extract_pdf_text(path: str) -> str:
    try:
        with fitz.open(path) as document:
            return "\n".join(page.get_text() for page in document)
    except (fitz.FileDataError, fitz.EmptyFileError, RuntimeError, ValueError) as exc:
        raise InvalidResumePDFError from exc


def extract_skills(text: str) -> list[str]:
    lowered = text.lower()
    return sorted({skill for skill in SKILLS if re.search(r"\b" + re.escape(skill.lower()) + r"\b", lowered)})


def analyze_resume_text(text: str) -> dict:
    skills = extract_skills(text)
    lowered = text.lower()
    sections = {
        "education": any(word in lowered for word in ("education", "degree", "bachelor", "college", "university")),
        "projects": "project" in lowered,
        "experience": any(word in lowered for word in ("experience", "internship", "employment")),
        "skills": "skill" in lowered,
    }
    missing = [name.title() for name, present in sections.items() if not present]
    score = 35
    score += 15 if sections["education"] else 0
    score += 15 if sections["projects"] else 0
    score += 15 if sections["experience"] else 0
    score += 10 if sections["skills"] else 0
    score += min(10, len(skills))
    return {
        "score": min(score, 100),
        "extracted_skills": skills,
        "education": "Detected" if sections["education"] else "Not clearly detected",
        "projects": "Detected" if sections["projects"] else "Not clearly detected",
        "experience": "Detected" if sections["experience"] else "Not clearly detected",
        "missing_sections": missing,
        "strengths": [f"{len(skills)} technical skills detected"] if skills else ["Resume text was extracted successfully"],
        "weaknesses": ["Missing or unclear sections: " + ", ".join(missing)] if missing else ["No major section omission detected"],
        "suggestions": [
            "Quantify achievements with measurable outcomes.",
            "Keep the document concise and add relevant technical keywords.",
            "Ensure education, projects, skills, and experience are clearly labeled.",
        ],
    }
