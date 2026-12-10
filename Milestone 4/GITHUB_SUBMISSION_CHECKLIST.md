# GitHub submission checklist — Milestone 4

## 1. Folder to upload

Commit the complete `Milestone4/` folder containing the application source, Docker files, environment template, requirements, README files, question CSV files and static assets.

## 2. Files expected by the mentor

- `Dockerfile`
- `docker-compose.yml`
- `docker-compose.gpu.yml`
- `entrypoint.sh`
- `.env.example`
- `requirements.txt`
- `requirements-lite.txt`
- `README.md`
- `README_Milestone4.md`
- `taught_questions.csv`
- `presentation/` containing the 8-slide `.pptx` and `.pdf`
- `screenshots/` containing the five evidence screenshots

## 3. Required screenshots for README

1. **Docker startup:** Terminal showing `docker compose up --build -d` completed and `docker compose ps` shows the service healthy.
2. **System Check:** Admin → System Check showing the active hardware mode (FULL/LITE/OFF) and AI/model status.
3. **Teach Copilot:** Admin → Teach Copilot showing the verified `200 / 200` counter.
4. **Copilot with citations:** A freight-related question and its answer with visible citations/source references.
5. **Copilot Insights:** Before-versus-after answer-rate comparison from the actual tuning/evaluation run.

Save screenshots as PNG or JPG with clear names:
- `01-docker-startup.png`
- `02-admin-system-check.png`
- `03-teach-copilot-200.png`
- `04-copilot-citations.png`
- `05-copilot-insights-before-after.png`

Do not create mock screenshots or edit counters/metrics. Capture the real running application. Hide passwords, tokens, private emails and personal data.

## 4. Eight-slide presentation structure

1. Title
2. Problem Statement
3. Our Solution
4. Tech Stack
5. AI Copilot
6. AI Agents
7. Challenges & Future Implementation
8. Thank You

Keep both PPTX and PDF versions in `presentation/`.

## 5. GitHub commands

From the parent directory of `Milestone4/`:

```bash
git init
git add Milestone4
git status
git commit -m "Milestone 4: Docker deployment and AI Copilot improvements"
git branch -M main
git remote add origin https://github.com/<YOUR-USERNAME>/<YOUR-REPOSITORY>.git
git push -u origin main
```

Before `git commit`, inspect `git status` and confirm `.env`, database files, logs and local runtime data are not staged.
