# 🚢 FreightQuote AI

### Agentic AI for Maritime Freight Pricing and Route Optimization

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)

---

## 📖 Project Overview

**FreightQuote AI** is an AI-powered maritime logistics and freight
management platform designed to simplify freight pricing, optimize
shipping routes, monitor weather conditions, evaluate carriers,
and support operational decision-making.

The platform integrates **Agentic AI, Machine Learning (ML),
Large Language Models (LLMs), Retrieval-Augmented Generation (RAG),
and Digital Twin Simulation** to deliver intelligent recommendations
and data-driven insights for maritime logistics.

Developed as part of the **Infosys Springboard** project experience.

---

## 📑 Table of Contents

- [Project Objectives](#-project-objectives)
- [Key Features](#-key-features)
- [Technology Stack](#-technology-stack)
- [System Architecture](#-system-architecture)
- [Project Structure](#-project-structure)
- [Docker Deployment](#-docker-deployment)
- [Project Demo](#-project-demo)
- [Application Screenshots](#-application-screenshots)
- [Future Enhancements](#-future-enhancements)
- [Project Information](#-project-information)
- [Acknowledgements](#-acknowledgements)

---

## 🎯 Project Objectives

- Automate maritime freight pricing and quotation generation.
- Identify optimized sea routes while considering geographical constraints.
- Analyze carrier performance and compare shipping options.
- Monitor weather conditions and identify potential shipping risks.
- Assist with customs documentation and compliance.
- Simulate operational scenarios and evaluate their impact.
- Provide AI-powered insights through an intelligent Copilot.
- Improve operational efficiency through automated monitoring and decision support.

---

## ✨ Key Features

### 1. 🗺️ Intelligent Sea Route Optimization

- Identifies feasible maritime routes between ports.
- Uses geographical constraints to avoid land regions.
- Supports alternative route identification.
- Considers weather conditions and shipping restrictions.
- Evaluates route distance and operational impact.

### 2. 💰 AI-Powered Freight Pricing

- Generates freight quotations based on shipment parameters.
- Evaluates individual pricing components.
- Considers fuel costs, carrier rates, exchange rates, and discounts.
- Provides detailed cost analysis to support pricing decisions.

### 3. 🚢 Carrier Intelligence

- Evaluates available shipping carriers.
- Supports carrier comparison and performance analysis.
- Helps identify suitable carriers for freight operations.

### 4. 🌦️ Weather Intelligence

- Monitors weather conditions affecting maritime routes.
- Identifies weather-related shipping risks.
- Supports storm simulation and route reassessment.

### 5. 📋 Customs and Documentation Management

- Analyzes customs requirements.
- Supports shipping documentation checks.
- Identifies potential customs delays and operational risks.

### 6. 🤖 Agentic AI System

The platform uses specialized AI agents that collaborate to
support different maritime logistics operations.

The agents work together to:

- Analyze operational data.
- Identify potential risks.
- Generate recommendations.
- Create actionable tasks.
- Support automated decision-making workflows.

### 7. 🧠 AI Copilot

- Enables natural language interaction with the platform.
- Answers questions using operational data.
- Provides business insights and analytical responses.
- Supports SQL-based data retrieval.
- Uses LLMs to generate contextual explanations.

### 8. 📚 Retrieval-Augmented Generation (RAG)

- Retrieves relevant information from the knowledge base.
- Combines keyword-based and dense-vector retrieval.
- Uses Reciprocal Rank Fusion (RRF).
- Supports document-based question answering.
- Uses reranking to improve retrieval relevance.

#### RAG Workflow

```mermaid
flowchart TD
    A[User Query] --> B[BM25 Keyword Search]
    A --> C[Dense Vector Search]
    B --> D[Reciprocal Rank Fusion]
    C --> D
    D --> E[Reranking]
    E --> F[Relevant Context]
    F --> G[Qwen2.5 LLM]
    G --> H[Contextual Response]
```

### 9. 🔬 Digital Twin and Scenario Simulation

- Creates simulated operational scenarios.
- Evaluates changes in operational parameters.
- Supports scenario comparison.
- Uses Monte Carlo simulation for uncertainty analysis.
- Helps evaluate potential business outcomes before implementing decisions.

### 10. 📊 Analytics and Reporting

- Displays operational Key Performance Indicators (KPIs).
- Provides interactive analytical visualizations.
- Generates PDF reports.
- Supports CSV exports.
- Provides insights into freight operations and performance.

### 11. 🔐 Authentication and Role-Based Access Control

- User registration and login.
- Password hashing using PBKDF2.
- JWT-based authentication.
- Account lockout mechanisms.
- Role-Based Access Control (RBAC).
- Permission-based access to platform functionality.

### 12. 🌐 Multilingual Support

- Uses the NLLB-200 translation model.
- Supports multilingual communication.
- Includes language detection and translation functionality.

---

## 🛠️ Technology Stack

| Category | Technologies |
|----------|--------------|
| Programming Language | Python |
| Backend Framework | FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Database | SQLite |
| Machine Learning | Scikit-learn, NumPy, Pandas |
| Deep Learning | PyTorch, Transformers |
| Large Language Model | Qwen2.5 |
| Translation Model | NLLB-200 |
| RAG | BM25, Sentence Transformers, RRF |
| AI Framework | LangGraph |
| Data Visualization | Matplotlib, ECharts |
| Simulation | Monte Carlo Simulation |
| Authentication | JWT, PBKDF2 |
| Authorization | RBAC |
| Deployment | Docker, Docker Compose |
| GPU Acceleration | CUDA, NVIDIA GPU |

---

## 🏗️ System Architecture

FreightQuote AI follows a modular architecture that separates
application logic, data management, AI processing, simulation,
and infrastructure.

```mermaid
flowchart TD
    A[User] --> B[Frontend Dashboard]
    B --> C[FastAPI Backend]
    C --> D[Authentication and RBAC]
    C <--> E[SQLite Database]
    C --> F[AI Agents and ML Models]
    C --> G[RAG Knowledge Base]
    C --> H[Digital Twin Simulation]
    F --> I[Analysis and Recommendations]
    G --> I
    H --> I
    I --> J[Quotes and Reports]
    J --> B
```

### Architecture Layers

| Layer | Description |
|-------|-------------|
| Frontend Layer | Provides the user interface and interactive dashboards. |
| Backend Layer | Handles API requests, authentication, and application logic. |
| Data Layer | Stores shipment details and operational information using SQLite. |
| Intelligence Layer | Contains machine learning models, AI agents, and freight analysis modules. |
| RAG Layer | Retrieves relevant information from the knowledge base. |
| Simulation Layer | Evaluates operational scenarios using Digital Twin and Monte Carlo simulation. |
| Infrastructure Layer | Supports containerized deployment using Docker and Docker Compose. |

### Application Workflow

1. The user enters shipment details.
2. FastAPI receives and processes the request.
3. Relevant operational data is retrieved.
4. AI agents and machine learning models analyze the shipment.
5. The system evaluates pricing, routes, carriers, and potential risks.
6. Recommendations and results are displayed on the dashboard.

---

## 📂 Project Structure

```text
FreightQuote-AI/
│
├── Milestone4/
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── docker-compose.gpu.yml
│   ├── entrypoint.sh
│   ├── requirements.txt
│   ├── .env.example
│   ├── taught_questions.csv
│   ├── README.md
│   │
│   ├── Presentation/
│   │   ├── Milestone4_Presentation.pptx
│   │   └── Milestone4_Presentation.pdf
│   │
│   └── Screenshots/
│
├── FreightQuote_AI.ipynb
└── README.md
```

> **Note:** The structure above highlights the main project
> files and Milestone 4 deliverables. Application modules are
> generated and organized through the Jupyter Notebook.

### Project Resources

- [Jupyter Notebook](FreightQuote_AI.ipynb)
- [Milestone 4](Milestone4/)
- [Project Presentation (PPTX)](Milestone4/Presentation/Milestone4_Presentation.pptx)
- [Project Presentation (PDF)](Milestone4/Presentation/Milestone4_Presentation.pdf)
- [Application Screenshots](Milestone4/Screenshots/)

---

## 🐳 Docker Deployment

FreightQuote AI supports containerized deployment using Docker
and Docker Compose.

### Prerequisites

- Git
- Docker
- Docker Compose
- NVIDIA GPU and compatible drivers (optional for GPU deployment)

### Deployment Components

| File | Purpose |
|------|---------|
| `Dockerfile` | Defines the application image and dependencies. |
| `docker-compose.yml` | Manages application services. |
| `docker-compose.gpu.yml` | Provides GPU-enabled deployment configuration. |
| `entrypoint.sh` | Handles application startup. |
| `.env.example` | Provides the environment configuration template. |
| `requirements.txt` | Lists required Python dependencies. |

### Step 1 — Clone the Repository

```bash
git clone https://github.com/codewithharika/infosys-maritime-ai.git
```

### Step 2 — Navigate to the Project Directory

```bash
cd infosys-maritime-ai/Milestone4
```

### Step 3 — Configure Environment Variables

```bash
cp .env.example .env
```

Open the `.env` file and configure the required environment
variables before starting the application.

### Step 4 — Build and Start the Application

```bash
docker compose up -d --build
```

### Step 5 — Check Running Containers

```bash
docker compose ps
```

### Step 6 — View Application Logs

```bash
docker compose logs -f
```

### Step 7 — Stop the Application

```bash
docker compose down
```

> [!IMPORTANT]
> Configure the required environment variables before deployment.
> GPU deployment requires compatible NVIDIA hardware, drivers,
> and container runtime support.
> Never commit sensitive credentials or the `.env` file.

---

## 🎥 Project Demo

Watch the complete demonstration of **FreightQuote AI —
Agentic AI for Maritime Freight Pricing and Route Optimization**.

<!-- Replace YOUR_VIDEO_ID with your actual YouTube video ID. -->

[![Watch Project Demo](https://img.youtube.com/vi/YOUR_VIDEO_ID/maxresdefault.jpg)](https://www.youtube.com/watch?v=YOUR_VIDEO_ID)

### [▶ Watch Project Demo on YouTube](https://www.youtube.com/watch?v=YOUR_VIDEO_ID)

The demonstration covers the following modules:

- Application interface and dashboard
- Freight quotation generation
- Intelligent sea route optimization
- Carrier intelligence
- Weather and customs analysis
- AI Copilot
- Digital Twin and scenario simulation
- Analytics and reporting

---

## 📸 Application Screenshots

### Dashboard

![Dashboard](Milestone4/Screenshots/dashboard.png)

### Sea Route Optimization

![Route Optimization](Milestone4/Screenshots/routes.png)

### Freight Quotation

![Freight Quotation](Milestone4/Screenshots/quotation.png)

### Carrier Intelligence

![Carrier Intelligence](Milestone4/Screenshots/carriers.png)

### AI Copilot

![AI Copilot](Milestone4/Screenshots/copilot.png)

### Digital Twin Simulation

![Digital Twin](Milestone4/Screenshots/simulation.png)

---

## 🔮 Future Enhancements

- [ ] Integrate additional real-time maritime data sources.
- [ ] Improve freight price prediction using larger historical datasets.
- [ ] Enhance route optimization algorithms.
- [ ] Integrate additional shipping and logistics APIs.
- [ ] Improve collaboration between AI agents.
- [ ] Develop advanced predictive analytics and risk assessment.
- [ ] Expand multilingual capabilities.

---

## 📌 Project Information

| Attribute | Details |
|-----------|---------|
| Project Name | FreightQuote AI |
| Project Title | Agentic AI for Maritime Freight Pricing and Route Optimization |
| Domain | Artificial Intelligence, Machine Learning and Maritime Logistics |
| Project Type | Agentic AI-Based Application |
| Program | Infosys Springboard |
| Mentor | Mohamedsipli M. |
| Programming Language | Python |
| Deployment | Docker |
| Repository | [Infosys Maritime AI](https://github.com/codewithharika/infosys-maritime-ai) |

---

## 🙏 Acknowledgements

We sincerely express our gratitude to our project mentor,
**Mohamedsipli M.**, for his continuous guidance, valuable
feedback, encouragement, and support throughout the development
of FreightQuote AI.

We also thank **Infosys Springboard** for providing us with
the opportunity to gain practical experience, enhance our
technical skills, and apply artificial intelligence techniques
to real-world maritime logistics challenges.

---

<div align="center">

### 🚢 Building Smarter Maritime Logistics with Agentic AI

**FreightQuote AI | Infosys Springboard**

⭐ If you find this project useful, consider starring the repository.

</div>
