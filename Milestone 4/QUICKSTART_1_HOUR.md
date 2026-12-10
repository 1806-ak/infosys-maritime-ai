# FreightQuote AI — one-hour demo runbook

This is a local source export of the supplied Milestone 3 notebook, with a conservative Milestone 4 Docker scaffold. It is not a claim that the full 200-question target or Docker acceptance tests have already passed.

## Recommended demo path: native Ubuntu (fastest)

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip unzip
cd ~/Desktop
unzip -o FreightQuote_M3_Local.zip -d FreightQuote_M3_Local
cd FreightQuote_M3_Local
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-lite.txt
export APP_KIND=Freight ENABLE_CPU_LLM=0 COPILOT_GENERAL_PROVIDER=local DEMO_MODE=1
export PERSIST_DIR="$PWD/runtime_data"
python -m uvicorn integrated_m3_entry:app --host 0.0.0.0 --port 8000
```

Open `http://127.0.0.1:8000/` in the Ubuntu browser. Landing page: `http://127.0.0.1:8000/welcome`.

Demo admin credentials from the app's demo configuration: `admin@infosys.com` / `Admin@123`. Change this before any non-demo deployment. The application is for a controlled demo; do not expose port 8000 to the public internet.

In a second terminal:

```bash
cd ~/Desktop/FreightQuote_M3_Local
. .venv/bin/activate
python - <<'PY'
import urllib.request, json
r=urllib.request.urlopen('http://127.0.0.1:8000/api/health',timeout=5)
print('HTTP',r.status)
print(json.dumps(json.loads(r.read()),indent=2)[:2000])
PY
```

## Docker path (only if Docker is already installed)

```bash
cd ~/Desktop/FreightQuote_M3_Local
cp .env.example .env
# Edit .env and replace JWT_SECRET_KEY before sharing the demo.
docker compose up --build -d
docker compose ps
curl -f http://127.0.0.1:8000/api/health
docker compose logs --tail=80 freightquote
```

Stop Docker: `docker compose down` (persistent data volume remains). To delete demo data too: `docker compose down -v`.

## Hardware note

The VM reports 4 GB RAM, 4 vCPUs and no confirmed CUDA device. Keep `ENABLE_CPU_LLM=0`; do not install PyTorch/Transformers or download LLM weights for this one-hour demo. The app's non-LLM SQL/RAG/taught-answer paths are the intended demonstration path. VirtualBox GPU passthrough is not assumed.

## Claims to make accurately

- The Milestone 3 application source is being carried forward into a local Ubuntu runtime.
- Docker Compose files and a resource-limited LITE/OFF scaffold are included.
- The current export contains 60 rows in `taught_questions.csv` and 20 in `additional_questions.csv` (80 total), not the Milestone 4 target of 200.
- Do not claim 200/200 taught, a measured 90% answer rate, or Docker FULL/LITE/OFF validation unless those have been completed and screenshots captured.
