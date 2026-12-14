# GridGuard AI

GridGuard AI ranks fictional distribution transformers for engineer review. FastAPI reads five local synthetic CSVs and saves maintenance reviews to the plans CSV. The React workspace displays fleet analytics, ranking evidence, and the maintenance workflow.

## Run the packaged demo on Windows

The release ZIP includes the built frontend. Use Python 3.11 or newer. The first Python dependency installation requires PyPI access or a compatible package mirror. Node.js is only needed when building or testing frontend source.

From the directory containing the release ZIP, use PowerShell:

```powershell
Expand-Archive -LiteralPath .\GridGuard_AI_Reviewed.zip -DestinationPath .\GridGuard_Demo
Set-Location .\GridGuard_Demo\GridGuard_AI
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -e .\backend
& .\.venv\Scripts\python.exe -m uvicorn gridguard.main:app --host 127.0.0.1 --port 8000
```

Open [GridGuard AI](http://127.0.0.1:8000/) or [API documentation](http://127.0.0.1:8000/docs). Keep the data folder writable and use a single Uvicorn worker. Plan updates require a reviewer name.

## Run from a fresh source clone

From the clone root, first follow **Rebuild the frontend** below. The source checkout excludes generated frontend assets. After the build, create the virtual environment, install the backend and start Uvicorn using the last three commands in **Run the packaged demo on Windows**.

## Run the backend and AI tests

From the project root, create .venv using the command above if you have not already done so.

```powershell
& .\.venv\Scripts\python.exe -m pip install -e .\ai -e '.\backend[test]'
& .\.venv\Scripts\python.exe -m pytest -q backend/tests
```

## Rebuild the frontend

Use Node.js 20.19+ or 22.12+ with npm. From the project root:

```powershell
Push-Location .\frontend
npm.cmd ci
npm.cmd test
npm.cmd run build
Pop-Location
```

The build writes frontend/dist. Start or restart Uvicorn after building so it loads the generated assets. For frontend development, leave Uvicorn running and use npm.cmd run dev from frontend, then open [the Vite server](http://127.0.0.1:5173/). The development proxy targets the local API on port 8000.

## Regenerate synthetic data

From the project root, with a .venv already created:

```powershell
& .\.venv\Scripts\python.exe -m pip install -e .\ai
& .\.venv\Scripts\python.exe -m scripts.synthetic_generator --output-dir .\generated_demo --seed 2027 --count 150
```

This writes an independent dataset. To replace the active snapshot, stop Uvicorn and rerun with --output-dir .\demo_data. Regeneration recreates all five CSVs and the model report, including resetting reviewed plans to Pending. The release snapshot contains 150 transformers, 900 loading observations, 640 maintenance records, 150 predictions, and 150 plans.

## Verify the running application

In a second PowerShell window at the project root:

```powershell
& .\.venv\Scripts\python.exe -m scripts.smoke_test
```

The smoke test checks API payloads, the eight page entry points and their assets, and all five CSV downloads. Use --update-plan on a disposable extracted copy to approve one pending plan, verify the change through the API and CSV export, and check that invalid and stale transitions return HTTP 409. For visual integration, open all eight pages in the browser with the production server running.

## Technical documentation

- [Architecture and model](docs/ARCHITECTURE.md)
- [API contracts](docs/API_CONTRACTS.md)
- [Data contracts](docs/DATA_CONTRACTS.md)
- [Verification results and limits](docs/VERIFICATION.md)
