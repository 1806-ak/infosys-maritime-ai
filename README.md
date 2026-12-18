 FreightQuote AI
Agentic AI for Maritime Freight Pricing and Route Optimization
FreightQuote AI is an AI-powered maritime logistics and freight management platform designed to simplify freight pricing, optimize shipping routes, monitor weather conditions, evaluate carriers, and support operational decision-making.

The platform combines Agentic AI, Machine Learning, Large Language Models (LLMs), Retrieval-Augmented Generation (RAG), and Digital Twin Simulation to provide intelligent insights and data-driven recommendations for maritime logistics.

🎯 Project Objectives
Automate maritime freight pricing and quotation generation.
Identify optimized sea routes while considering geographical constraints.
Analyze carrier performance and compare shipping options.
Monitor weather conditions and identify potential shipping risks.
Assist with customs documentation and compliance.
Simulate different operational scenarios to evaluate their impact.
Provide AI-powered insights through an intelligent Copilot.
Improve operational efficiency through automated monitoring and decision support.
✨ Key Features
1. 🗺️ Intelligent Sea Route Optimization
Identifies feasible maritime routes between ports.
Uses geographical constraints to avoid land regions.
Supports alternative route identification.
Considers weather conditions and shipping restrictions.
Evaluates route distance and estimated operational impact.
2. 💰 AI-Powered Freight Pricing
Generates freight quotations based on shipment parameters.
Evaluates different pricing components.
Considers fuel costs, carrier rates, exchange rates, and discounts.
Provides cost analysis to support pricing decisions.
3. 🚢 Carrier Intelligence
Evaluates available shipping carriers.
Supports carrier comparison and performance analysis.
Helps identify suitable carriers for freight operations.
4. 🌦️ Weather Intelligence
Monitors weather conditions affecting maritime routes.
Identifies weather-related shipping risks.
Supports storm simulation and route reassessment.
5. 📋 Customs & Documentation Management
Analyzes customs requirements.
Supports documentation checks.
Identifies potential customs-related delays and operational risks.
6. 🤖 Agentic AI System
The platform uses specialized AI agents to support different operational activities.

The agents work together to:

Analyze operational data.
Identify potential risks.
Generate recommendations.
Create actionable tasks.
Support automated decision-making workflows.
7. 🧠 AI Copilot
Allows users to interact with the platform using natural language.
Answers questions using operational data.
Provides business insights and analytical responses.
Supports data-driven queries through SQL-based retrieval.
Uses LLMs to generate contextual explanations.
8. 📚 Retrieval-Augmented Generation (RAG)
Retrieves relevant information from the knowledge base.
Combines keyword-based and dense-vector retrieval.
Uses Reciprocal Rank Fusion (RRF).
Supports document-based question answering.
Uses a reranking mechanism to improve retrieval relevance.
9. 🔬 Digital Twin & Scenario Simulation
Creates simulated operational scenarios.
Evaluates the impact of changes in operational parameters.
Supports scenario comparison.
Uses Monte Carlo simulation for uncertainty analysis.
Helps evaluate potential business outcomes before implementing decisions.
10. 📊 Analytics & Reporting
Displays operational KPIs and analytical visualizations.
Generates PDF reports.
Supports CSV exports.
Provides insights into freight operations and performance.
11. 🔐 Authentication & Role-Based Access Control
User registration and login.
Password hashing.
JWT-based authentication.
Account lockout mechanisms.
Role-Based Access Control (RBAC).
Permission-based access to platform functionality.
12. 🌐 Multilingual Support
Uses the NLLB-200 translation model.
Supports multilingual communication.
Includes language detection and translation functionality.
🛠️ Technology Stack
Category	Technologies
Programming Language	Python
Backend Framework	FastAPI
Frontend	HTML, CSS, JavaScript
Database	SQLite
Machine Learning	Scikit-learn, NumPy, Pandas
Deep Learning	PyTorch, Transformers
Large Language Model	Qwen2.5
Translation Model	NLLB-200
RAG	BM25, Sentence Transformers, RRF
AI Framework	LangGraph
Data Visualization	Matplotlib, ECharts
Simulation	Monte Carlo Simulation
Authentication	JWT, PBKDF2
Deployment	Docker, Docker Compose
GPU Acceleration	CUDA, NVIDIA GPU
🏗️ System Architecture
The platform follows a modular architecture consisting of multiple layers.

Frontend Layer: Provides the user interface and interactive dashboards.
Backend Layer: FastAPI handles API requests, authentication, and application logic.
Data Layer: SQLite stores operational information, shipment details, and application data.
Intelligence Layer: Contains machine learning models, AI agents, and freight analysis modules.
RAG Layer: Retrieves relevant information from the knowledge base.
Simulation Layer: Digital Twin and Monte Carlo modules evaluate different scenarios.
Infrastructure Layer: Docker and Docker Compose support containerized deployment.
Application Workflow
User Input → FastAPI Backend → Data Processing → AI Agents / ML Models → Analysis & Recommendations → Interactive Dashboard

📂 Project Structure
The project contains the following major modules:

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
└── FreightQuote_AI.ipynb
*The structure above highlights the main project and Milestone 4 deliverables. Application modules are generated and organized through the notebo

🐳 Docker Deployment
FreightQuote AI supports containerized deployment using Docker.

Deployment Components
Dockerfile: Defines the application image and dependencies.
Docker Compose: Manages application services.
GPU Docker Compose: Provides GPU-enabled deployment configuration.
Entrypoint: Handles application startup.
Environment Configuration: Uses .env.example as a template for environment variables.
Run Using Docker Compose
Clone the repository:

git clone https://github.com/codewithharika/infosys-maritime-ai.git
Navigate to the project directory:

cd infosys-maritime-ai/Milestone4
Configure the environment:

cp .env.example .env
Build and start the application:

docker compose up -d --build
Check running containers:

docker compose ps
View application logs:

docker compose logs -f
To stop the application:

docker compose down
Note: Configure the required environment variables before deployment. GPU deployment requires compatible NVIDIA hardware, drivers, and container runtime support.

##🎥 Project Demo

Watch the complete demonstration of FreightQuote AI – Agentic AI for Maritime Freight Pricing and Route Optimization.

▶ Watch Project Demo on YouTube

The video demonstrates the application's interface, major functionalities, AI-powered modules, and overall workflow.

The demonstration covers:

Application interface and dashboard.
Freight quotation generation.
Sea route optimization.
Carrier intelligence.
Weather and customs analysis.
AI Copilot.
Digital Twin and scenario simulation.
Analytics and reporting.
📸 Application Screenshots
Add screenshots of the major application modules below.

Module	Screenshot
Dashboard	Add dashboard screenshot
Route Optimization	Add route screenshot
Freight Quotation	Add quotation screenshot
Carrier Intelligence	Add carrier screenshot
AI Copilot	Add Copilot screenshot
Digital Twin	Add simulation screenshot
🔮 Future Enhancements
Integration with additional real-time maritime data sources.
Improved freight price prediction using larger historical datasets.
Enhanced route optimization algorithms.
Integration with additional shipping and logistics APIs.
Improved AI agent collaboration.
Advanced predictive analytics and risk assessment.

📌 Project Information
Project Name: FreightQuote AI
Domain: Artificial Intelligence, Machine Learning, and Maritime Logistics
Project Type: Agentic AI-Based Application
GitHub Repository: Infosys Maritime AI
🙏 Acknowledgements
We sincerely express our gratitude to our project mentor, Mohamedsipli M., for his continuous guidance, valuable feedback, encouragement, and support throughout the development of FreightQuote AI.

We also thank Infosys Springboard for providing us with this opportunity to gain practical experience and enhance our technical skills through real-world project development.

Building Smarter Maritime Logistics with Agentic AI 🚢
