# Milestone 4 — Delivery status

## Included in this repository
- [x] Milestone 3 application source carried forward
- [x] Dockerfile
- [x] `docker-compose.yml` with persistent volume, health check and conservative resource limits
- [x] Optional `docker-compose.gpu.yml` overlay
- [x] `entrypoint.sh`
- [x] `.env.example` (no real secret)
- [x] `requirements.txt` and `requirements-lite.txt`
- [x] Copilot question CSV files
- [x] Ubuntu/Docker setup instructions

## Must be completed and evidenced before final submission
- [ ] Run `docker compose up --build -d` on the evaluation VM and save terminal screenshot
- [ ] Admin → System Check: capture active hardware mode (FULL/LITE/OFF) and AI status
- [ ] Admin → Teach Copilot: teach/import questions until the live counter shows `200 / 200`; capture screenshot
- [ ] Ask freight questions and capture an answer showing citations/sources
- [ ] Admin → Copilot Insights: capture actual before/after answer-rate metrics
- [ ] Test only the hardware modes supported by the actual machine; document results honestly
- [ ] Add exactly 8 slides and save both `.pptx` and `.pdf` in `presentation/`
- [ ] Fill in all team members, roles/contributions, batch and mentor details
- [ ] Verify the GitHub repository contains no `.env`, database, logs, personal data or secrets

## Important current count
The archive includes 60 data rows in `taught_questions.csv` and 20 data rows in `additional_questions.csv`. That is 80 CSV rows total, not 200 verified taught questions. The required 200/200 must be confirmed in the live Admin counter.
