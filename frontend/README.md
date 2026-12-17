# RecallOps AI Frontend

Static HTML/CSS/JavaScript frontend foundation for the Incident Response Agent.

## Run locally
1. Open the repository folder in VS Code.
2. Install the VS Code **Live Server** extension.
3. Right-click `frontend/index.html` and choose **Open with Live Server**.

The dashboard runs in clearly labelled preview mode until a Flask API is available.

## API configuration
Edit `frontend/js/config.js` and set `API_BASE_URL` to the Flask server origin.

Dashboard integration contract currently expected by the UI:
- `GET /api/health`
- `GET /api/dashboard/stats`
- `GET /api/incidents`

These endpoints are a frontend integration contract. The current backend `backend/app.py` in the supplied project is empty, so they are not implemented yet. Backend team should confirm response fields and enable CORS for the frontend origin.

## Security
Do not put Groq, Hindsight, database credentials, Supabase service keys, or other secrets in frontend JavaScript. All provider calls and secrets must remain on the backend.

## Log Analyzer
The Log Analyzer supports local `.log`, `.txt`, `.json`, and `.csv` previews up to 2 MB, drag-and-drop, basic log-level detection, and filtering. The browser-side preview is not an ML prediction. The Analyze action submits:
`POST /api/logs/analyze` with `{ "logs": "...", "use_memory": true }`.
Expected response fields currently recognized by the UI: `incident_title` (or `title`), `category`, `severity`, `summary`, `probable_root_cause` (or `root_cause`), and `recommended_action` (or `recommendation`). Confirm this contract with the backend engineer before integration. Keep all model/API secrets on the server.


## Real-data integration (frontend)
- Dashboard and Incident Queue now read `GET /api/incidents/` and the health endpoint.
- Incident detail retrieves persisted logs from `GET /api/incidents/{uuid}/logs`.
- AI Investigation loads real incidents and posts incident evidence to `POST /api/incidents/{uuid}/analyze`.
- Analysis requests require an existing database incident UUID. Add incidents and logs through the backend API first.
- The Flask app must be running, PostgreSQL credentials must be configured in the backend environment, and the backend must allow the frontend origin through CORS.
- Memory and ML analytics remain dependent on actual module metrics/endpoints; no fabricated live metrics are displayed.
