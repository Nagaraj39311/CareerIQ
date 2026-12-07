# CareerIQ Demo Checklist

## Before the Presentation

- [ ] Start the FastAPI server
- [ ] Start the frontend server
- [ ] Verify `/health`
- [ ] Verify `/ready`
- [ ] Verify `/docs`
- [ ] Register or prepare a demo student account
- [ ] Add a college, target role, and preferred location
- [ ] Add several structured skills
- [ ] Prepare a PDF resume
- [ ] Add at least three admin job listings
- [ ] Generate a roadmap
- [ ] Complete one or two roadmap tasks
- [ ] Start a mock interview
- [ ] Generate a project recommendation

## Opening Sequence

1. Open the landing page
2. Register or log in
3. Open the student dashboard
4. Open profile and demonstrate saved data
5. Open resume analyzer and upload the PDF
6. Explain the resume score and detected missing sections
7. Open skill-gap analysis
8. Generate a roadmap
9. Open interview studio
10. Submit an answer
11. Finish and show the report
12. Open projects and assistant
13. Open Swagger documentation

## Demo Accounts

Create demo data safely from the backend directory:

```bash
export ADMIN_EMAIL=admin@careeriq.example.com
export ADMIN_PASSWORD='replace-with-a-strong-admin-password'
export DEMO_STUDENT_EMAIL=demo.student@careeriq.example.com
export DEMO_STUDENT_PASSWORD='replace-with-a-demo-password'
python seed_demo.py
```

Do not place real passwords in the repository or presentation slides.
