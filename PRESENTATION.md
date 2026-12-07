# CareerIQ – Major Project Presentation Guide

## 1. Project Title

**CareerIQ – AI-Powered Career Intelligence Platform**

## 2. Problem Statement

Students often lack a unified platform that understands their skills, assesses their resume, identifies career gaps, recommends opportunities, and prepares them for interviews.

CareerIQ combines profile data, resume analysis, structured matching, learning plans, interview practice, project recommendations, and conversational career support.

## 3. Objectives

- Analyze resumes and identify verified technical skills
- Compare a student profile against target-role requirements
- Recommend opportunities with transparent compatibility scores
- Create personalized learning roadmaps
- Evaluate mock interview answers
- Recommend role-specific portfolio projects
- Preserve conversations and learning progress
- Provide role-based administration

## 4. Technology Stack

### Frontend

- HTML5
- CSS3
- Vanilla JavaScript
- Fetch API
- Chart.js
- Responsive design

### Backend

- Python
- FastAPI
- Pydantic
- SQLAlchemy
- JWT authentication
- PyMuPDF
- LangGraph StateGraph orchestration for career-assistant intents

### Database

- MySQL
- SQLite for local development
- SQLAlchemy relational models
- SQL schema and seed data

### AI

- Gemini or OpenAI provider abstraction
- Deterministic career matching
- Resume scoring
- Skill-gap analysis
- Mock interview evaluation
- Database-backed fallback responses

## 5. System Architecture

```text
Browser
  |
  | Fetch API / JSON / Multipart PDF
  v
FastAPI REST API
  |
  +-- Authentication and JWT Authorization
  +-- Student Profile and Skills
  +-- Resume Extraction and Analysis
  +-- Job Matching
  +-- Skill Gap and Roadmap Agents
  +-- Interview and Project Agents
  +-- Career Assistant Orchestrator
  |
  v
SQLAlchemy
  |
  v
MySQL / SQLite
```

## 6. Key Database Relationships

- One user has one student profile
- One user has multiple resumes
- One user has multiple student skills
- One user has multiple applications
- One user has multiple roadmaps and interview sessions
- One user has multiple conversations
- Jobs belong to companies
- Roadmaps contain roadmap tasks
- Interviews contain interview answers
- Project recommendations belong to users and projects

## 7. API Demonstration Sequence

1. Open `http://127.0.0.1:5500/register.html`
2. Register a student
3. Open the dashboard
4. Update the profile and target role
5. Upload a PDF resume
6. View the resume score and extracted skills
7. Open Skill Gap Analysis
8. Generate a roadmap
9. Mark roadmap tasks as complete
10. Start a mock interview
11. Submit answers and finish for a report
12. Generate project recommendations
13. Ask the AI career assistant
14. Track applications

## 8. Demo Script

### Introduction

"CareerIQ is an AI-powered career intelligence platform for engineering students and job seekers. It provides a unified workflow from resume analysis to interview preparation."

### Dashboard

"The dashboard summarizes career readiness, resume quality, recommended opportunities, applications, skills, and roadmap progress."

### Profile

"The profile module stores education, career interests, locations, target role, and structured skill proficiency."

### Resume Analysis

"The resume module validates the PDF, extracts text with PyMuPDF, identifies recognized technical skills, and calculates a transparent quality score."

### Job Matching

"Job matching compares required job skills with the student's stored skills and returns a transparent compatibility percentage plus matched and missing skills."

### Skill Gap and Roadmap

"The skill-gap agent compares profile skills with role requirements. The roadmap agent converts missing skills into weekly implementation tasks."

### Interview Studio

"The interview module generates role-specific questions and evaluates answer detail, providing feedback and a final performance report."

### Career Assistant

"The assistant uses profile, resume, target role, and skill context. It can use Gemini or OpenAI when configured and falls back to deterministic database-backed guidance."

## 9. Live API Demonstration

Open:

- `http://127.0.0.1:8000/docs`
- `http://127.0.0.1:8000/health`

Demonstrate registration, login, profile, resume, skill-gap, roadmap, interview, assistant, and admin endpoints.

## 10. Security Demonstration

- Passwords are hashed
- Authentication uses signed JWT access tokens
- Protected routes verify the token
- Student resources are user-specific
- Admin routes enforce role authorization
- Resume uploads are restricted to PDF files
- API secrets remain in environment variables
- Account deletion removes associated user data
- API requests are rate-limited

## 11. Testing Summary

Run:

```bash
cd backend
source .venv/bin/activate
pytest -q app/tests
```

Coverage includes:

- Health and API root
- Registration and login
- Authentication enforcement
- Job matching
- Skill-gap analysis
- Roadmap generation
- Interview evaluation
- AI provider fallback
- Complete student career workflow
- Administrator role enforcement

## 12. Presentation Slides

### Slide 1

CareerIQ – AI-Powered Career Intelligence Platform

### Slide 2

Problem and Motivation

### Slide 3

Objectives

### Slide 4

System Architecture

### Slide 5

Frontend and Technology Stack

### Slide 6

Database Design

### Slide 7

Resume Analysis Workflow

### Slide 8

Job Matching and Skill Gap Logic

### Slide 9

Roadmap and Interview Agents

### Slide 10

AI Career Assistant

### Slide 11

Security and Privacy

### Slide 12

Testing and Results

### Slide 13

Limitations and Future Enhancements

### Slide 14

Conclusion

## 13. Viva Questions and Answers

### Why FastAPI?

FastAPI provides typed request validation, automatic OpenAPI documentation, asynchronous support, and high performance.

### Why SQLAlchemy?

SQLAlchemy provides relational mappings, transactions, reusable queries, and database portability.

### How does resume analysis avoid inventing data?

The implementation only reports information that appears in or is meaningfully inferred from extracted text. Missing sections are explicitly identified as missing or unclear.

### How is job compatibility calculated?

The compatibility score is the number of matched required skills divided by the total required skills.

### Formula

```text
Compatibility = Matched Required Skills / Total Required Skills * 100
```

### How are interviews evaluated?

When Gemini or OpenAI is configured, interview answers receive provider-based evaluation against the question and target role. Without credentials, a transparent structured-answer heuristic is used and labeled in the result.

### Is LangGraph fully implemented?

Career assistant requests are routed through a LangGraph StateGraph to specialized resume, skills, jobs, interview, roadmap, projects, and career-guidance nodes. Conversation history remains persisted in SQLAlchemy tables.

### How is data isolated?

Database queries use the authenticated user's ID for profile, resume, roadmap, application, conversation, and recommendation resources.

### Why MySQL plus SQLite?

SQLite is convenient for local development and testing. MySQL is used for production relational deployment.

### What are future enhancements?

- Full LangGraph state checkpoints
- Semantic embeddings for skill similarity
- Verified external job feeds
- Refresh tokens
- Redis rate limiting
- Email/password recovery
- Real-time progress analytics
- Cloud PDF storage

## 14. Production Demo Notes

- Create the demo account before the presentation
- Add 3 to 5 representative job listings
- Upload a clean sample resume
- Configure the target role before the demo
- Avoid live external API dependency during demonstration
- Use the deterministic fallback if no API credential is available
- Keep `/docs` open for endpoint verification
