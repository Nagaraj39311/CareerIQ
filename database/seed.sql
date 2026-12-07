INSERT INTO users (name, email, hashed_password, role, is_active)
VALUES ('CareerIQ Admin', 'admin@careeriq.local', '$2b$12$replace-after-running-seed', 'admin', 1);

INSERT INTO companies (name, website, description) VALUES
('TechNova Labs', 'https://example.com', 'Software and cloud engineering company'),
('DataVision AI', 'https://example.com', 'AI and analytics company');

INSERT INTO jobs (company_id, title, description, location, work_mode, experience_level, required_skills, application_url, source)
VALUES
(1, 'Python Backend Intern', 'Develop REST APIs and database-backed services.', 'Bangalore', 'hybrid', 'entry', 'python,fastapi,sql,git', 'https://example.com/jobs/python', 'CareerIQ Admin'),
(1, 'Software Engineering Intern', 'Contribute to product engineering and testing.', 'Remote', 'remote', 'entry', 'git,sql,testing,programming', 'https://example.com/jobs/software', 'CareerIQ Admin'),
(2, 'Data Analyst Trainee', 'Build dashboards and analyze business datasets.', 'Hyderabad', 'onsite', 'entry', 'sql,excel,data analysis,python', 'https://example.com/jobs/data', 'CareerIQ Admin');
