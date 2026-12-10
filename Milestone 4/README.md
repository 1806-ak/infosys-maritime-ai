# FreightQuote AI — Milestone 4

Agentic maritime freight pricing, route optimization, fleet monitoring and AI Copilot.

This repository carries forward the Milestone 3 application and packages it for a reproducible Milestone 4 Docker demonstration.

## Project contents

- FastAPI application and server-driven web UI
- Freight quote workflow and specialist agents
- Five fleet monitoring watchers
- Copilot with exact-data/SQL, taught-answer and knowledge retrieval paths
- RAG knowledge base (FAISS/BM25 components in the source)
- SQLite persistence
- Dockerfile and Docker Compose deployment
- CPU-friendly default configuration for a constrained Ubuntu/VirtualBox VM

## Hardware profile and recommended run mode

The supplied Docker Compose configuration is intentionally conservative:

- 1 application worker
- 2 CPU limit
- 2.5 GB container memory limit
- `ENABLE_CPU_LLM=0` by default
- No model weights are downloaded by the default lightweight Docker build

For the current Ubuntu VirtualBox demonstration, use the standard CPU Compose file. Do not use the NVIDIA overlay unless `nvidia-smi` works inside the Ubuntu guest and NVIDIA Container Toolkit is installed there. A laptop having an RTX GPU does not automatically expose it to a VirtualBox guest.

## Quick start — Ubuntu

Install Docker Engine and the Docker Compose plugin first. Then, from this `Milestone4` directory:

```bash
cp .env.example .env
# Generate a private signing secret and place it in .env:
openssl rand -hex 32
nano .env
```

Set `JWT_SECRET_KEY` to the generated value. Never commit `.env`.

Build and start:

```bash
docker compose up --build -d
docker compose ps
curl -f http://127.0.0.1:8000/api/health
docker compose logs --tail=100 freightquote
```

Open:

- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/welcome`

Stop without deleting persistent demo data:

```bash
docker compose down
```

Do **not** use `docker compose down -v` unless you intentionally want to delete the named database volume and its contents.

## Configuration

The repository includes `.env.example`. Copy it to `.env` and set a unique `JWT_SECRET_KEY`.

The standard Compose file sets the application to the lightweight CPU-safe configuration. The optional `docker-compose.gpu.yml` is only for a supported native Linux Docker host with NVIDIA Container Toolkit.

## Application screenshots

The following screenshots show the Docker deployment, agent health, Copilot teaching workflow and Copilot responses. Select an image or its **View full screenshot** link to open the full-size evidence.

# Milestone 4 - Screenshots

# Milestone 4 - Project Screenshots

## 1. Docker Status

![Docker Status](https://raw.githubusercontent.com/1806-ak/infosys-maritime-ai/main/Milestone%204/Screenshot/Docker%20status.png)

---

## 2. Agent Health

![Agent Health](https://raw.githubusercontent.com/1806-ak/infosys-maritime-ai/main/Milestone%204/Screenshot/Agent%20Health.png)

---

## 3. Teach Copilot

![Teach Copilot](https://raw.githubusercontent.com/1806-ak/infosys-maritime-ai/main/Milestone%204/Screenshot/Teach%20copilot.png)

---

## 4. AI Copilot

![AI Copilot](https://raw.githubusercontent.com/1806-ak/infosys-maritime-ai/main/Milestone%204/Screenshot/Copilot%20AI.png)

## Milestone 4 completion evidence

The mentor's acceptance checklist requires evidence from the running application. The source package alone does not prove these runtime targets have passed.

| Requirement | Current package status |
|---|---|
| Dockerfile, Compose, entrypoint, environment example, requirements | Included |
| Lightweight CPU configuration | Included |
| Optional NVIDIA Compose overlay | Included; hardware-dependent |
| Teach Copilot 200+ unanswered questions | Not verified by this source archive; confirm Admin counter is `200 / 200` |
| Copilot answer with citations | Capture from the running app |
| Before/after Copilot Insights metrics | Capture actual measured metrics; do not invent values |
| FULL/LITE/OFF hardware-mode validation | Not verified; record only modes actually tested |
| Exactly 8 presentation slides (PPTX + PDF) | Add both files to `presentation/` |
| Required screenshots | Add the five screenshots listed in `screenshots/README.md` |

The supplied CSV files contain 60 rows in `taught_questions.csv` and 20 rows in `additional_questions.csv` (80 rows combined, excluding headers). This is not evidence that the application has reached the required 200/200 taught-question counter. Import/teach the remaining questions in the application and verify the displayed counter.

## Data and demonstration limitations

The project guide describes Open-Meteo as the external source for live weather and marine conditions. Vessel positions, shipment records, freight rates and related demonstration records are simulated until real operational feeds are connected. Do not describe all report data as live real-world data.

## Repository layout

```text
Milestone4/
├── Dockerfile
├── docker-compose.yml
├── docker-compose.gpu.yml
├── entrypoint.sh
├── .env.example
├── .dockerignore
├── requirements.txt
├── requirements-lite.txt
├── README.md
├── README_Milestone4.md
├── GITHUB_SUBMISSION_CHECKLIST.md
├── screenshots/
└── static/
```

## Team and mentor

- Project: FreightQuote AI — Agentic AI for Maritime Freight Pricing and Route Optimization
- Mentor: Mohamedsipli M
- Team Members: Anshu Bauskar, Bhargav Srikar Chegu, Md Shahabuddin, Ankit Kumar, Sahana NS
