Predictive Maintenance of Distribution Transformers.

## Backend (FastAPI)

Decision-support API that ranks distribution transformers by attention priority within a single active future horizon (`HORIZON_DAYS`, default `90` days). Outputs are advisory only and require human engineering review.

### Setup

1. Create and activate a virtual environment:

**Windows PowerShell:**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**bash (Linux/macOS/Git Bash):**
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Create your local `.env` from `.env.example` (never commit `.env`):

**Windows PowerShell:**
```powershell
Copy-Item .env.example .env
```

**bash:**
```bash
cp .env.example .env
```

### Run the API

Works on both PowerShell and bash:
```bash
uvicorn backend.main:app --reload
```

- Health check: `http://127.0.0.1:8000/health`
- Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`
- API Contract: see [docs/api-contract.md](docs/api-contract.md)

### Run Tests

Works on both PowerShell and bash:
```bash
python -m pytest backend/tests
```

### Swapping Stubs for Real DB & AI Modules

In `.env`:
- Set `USE_STUB_REPOSITORY=false` and wire Nidhi's SQLite repository inside `get_repository()` in `backend/services/repository.py`.
- Set `USE_STUB_PREDICTION=false` and wire Arohi's `predict_transformers(records)` inside `get_prediction_service()` in `backend/services/prediction_service.py`.
