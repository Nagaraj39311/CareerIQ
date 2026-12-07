import os

from sqlalchemy import select

from app.core.security import hash_password
from app.database import Base, SessionLocal, engine
from app.models.models import Company, Job, Skill, StudentProfile, StudentSkill, User


def ensure_demo_data() -> dict:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        admin_email = os.getenv("ADMIN_EMAIL", "admin@careeriq.example.com").strip().lower()
        admin_password = os.getenv("ADMIN_PASSWORD")

        if not admin_password:
            return {
                "seeded": False,
                "reason": "Set ADMIN_PASSWORD before creating demo administration data",
            }

        admin = db.scalar(select(User).where(User.email == admin_email))
        if not admin:
            admin = User(
                name="CareerIQ Admin",
                email=admin_email,
                hashed_password=hash_password(admin_password),
                role="admin",
                is_active=True,
            )
            db.add(admin)
            db.flush()

        student_email = os.getenv(
            "DEMO_STUDENT_EMAIL",
            "demo.student@careeriq.example.com",
        ).strip().lower()
        student_password = os.getenv(
            "DEMO_STUDENT_PASSWORD",
            "DemoStudent123",
        )

        student = db.scalar(select(User).where(User.email == student_email))
        if not student:
            student = User(
                name="Aarav Sharma",
                email=student_email,
                hashed_password=hash_password(student_password),
                role="student",
                is_active=True,
            )
            db.add(student)
            db.flush()
        profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == student.id))
        if not profile:
            db.add(
                StudentProfile(
                    user_id=student.id,
                    education="B.Tech Computer Science",
                    graduation_year=2027,
                    college_name="Engineering College",
                    career_interests="Backend development and AI",
                    preferred_roles="Python Backend Developer",
                    preferred_locations="Bangalore, Remote",
                    target_role="Python Backend Developer",
                )
            )

        demo_skills = {"Python": 4, "SQL": 3, "Git": 3, "FastAPI": 2}
        for skill_name, proficiency in demo_skills.items():
            skill = db.scalar(select(Skill).where(Skill.name == skill_name))
            if not skill:
                skill = Skill(name=skill_name, category="technical")
                db.add(skill)
                db.flush()
            student_skill = db.scalar(
                select(StudentSkill).where(
                    StudentSkill.user_id == student.id,
                    StudentSkill.skill_id == skill.id,
                )
            )
            if not student_skill:
                db.add(
                    StudentSkill(
                        user_id=student.id,
                        skill_id=skill.id,
                        proficiency=proficiency,
                    )
                )

        companies = {
            "TechNova Labs": "https://example.com",
            "DataVision AI": "https://example.com",
            "CloudAxis Systems": "https://example.com",
        }

        company_rows = {}
        for name, website in companies.items():
            company = db.scalar(select(Company).where(Company.name == name))
            if not company:
                company = Company(name=name, website=website)
                db.add(company)
                db.flush()
            company_rows[name] = company

        listings = [
            {
                "company": "TechNova Labs",
                "title": "Python Backend Intern",
                "description": "Build REST APIs, relational database workflows, and tested backend services.",
                "location": "Bangalore",
                "work_mode": "hybrid",
                "experience_level": "entry",
                "required_skills": "python,fastapi,sql,git",
                "application_url": "https://example.com/jobs/python-backend",
            },
            {
                "company": "CloudAxis Systems",
                "title": "Software Engineering Intern",
                "description": "Contribute to application features, testing, and cloud deployments.",
                "location": "Remote",
                "work_mode": "remote",
                "experience_level": "entry",
                "required_skills": "git,sql,testing,python",
                "application_url": "https://example.com/jobs/software-engineering",
            },
            {
                "company": "DataVision AI",
                "title": "Data Analyst Trainee",
                "description": "Analyze datasets, create reports, and present decision-ready insights.",
                "location": "Hyderabad",
                "work_mode": "onsite",
                "experience_level": "entry",
                "required_skills": "sql,excel,data analysis,python",
                "application_url": "https://example.com/jobs/data-analyst",
            },
        ]

        created_jobs = 0
        for listing in listings:
            exists = db.scalar(
                select(Job).where(
                    Job.title == listing["title"],
                    Job.location == listing["location"],
                )
            )
            if exists:
                continue
            db.add(
                Job(
                    company_id=company_rows[listing["company"]].id,
                    title=listing["title"],
                    description=listing["description"],
                    location=listing["location"],
                    work_mode=listing["work_mode"],
                    experience_level=listing["experience_level"],
                    required_skills=listing["required_skills"],
                    application_url=listing["application_url"],
                    source="CareerIQ Demo Seed",
                    active=True,
                )
            )
            created_jobs += 1

        db.commit()
        return {
            "seeded": True,
            "admin": admin_email,
            "demo_student": student_email,
            "demo_skills": len(demo_skills),
            "created_jobs": created_jobs,
        }
    finally:
        db.close()


if __name__ == "__main__":
    print(ensure_demo_data())
