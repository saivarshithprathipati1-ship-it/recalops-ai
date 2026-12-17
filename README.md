<<<<<<< HEAD
# recalops-ai
=======
# RecallOPS AI — incident intelligence

An integrated Flask dashboard, incident database, four trained scikit-learn models, verified learning, telemetry, and optional Groq + Hindsight Cloud. The archive contains your original training data, four model artifacts, evaluation and anomaly-tuning reports, existing tests, and the integrated frontend.

## Quick start — Windows / VS Code

Extract the ZIP into a **new** directory (do not overwrite your existing Git working tree). Open the extracted `RecallOPS-AI` folder in VS Code. In PowerShell, run:

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

This command applies the script execution policy only to that new PowerShell process, creates `.venv`, installs the pinned requirements, creates a private `.env` only if missing, initializes the database and starts Flask on `http://127.0.0.1:5000`. Open the URL in your browser. No external API keys are required in demo mode.

Alternatively, run each command manually (no activation required):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe setup_local.py
.\.venv\Scripts\python.exe -m backend.database
.\.venv\Scripts\python.exe -m backend.app
```

Tested dependencies use Python 3.12 / 3.13 and scikit-learn 1.9.1. Keep the pinned scikit-learn version with these model artifacts. Never load untrusted joblib files.

## Modes

| | Demo (default) | Cloud |
|---|---|---|
| Incidents, logs, predictions, resolutions | SQLite on your computer | Supabase PostgreSQL |
| Four ML models | Bundled trained models | Same bundled trained models |
| Diagnostic analysis | Explicitly labeled deterministic local rules | Groq LLM |
| Experience recall / retain | Explicitly labeled persistent local text matching | Hindsight Cloud |
| Telemetry | Host measurements; incomplete fields stay null | Host measurements; incomplete fields stay null |

Demo mode uses real persisted records, not mock frontend data. It is **not** Groq AI or Hindsight Cloud. The local rule-based summary is not a confirmed root cause. The ML models are trained/evaluated on synthetic data; their performance is not established for production incidents. The original human-verified feedback workflow supports synthetic outcomes only.

## Cloud configuration

First run `setup_local.py` to generate a private .env. Open `.env` in VS Code and change the following entries. The database port and name have defaults in `.env.example`; enter your own Supabase host and username or copy your private working .env locally.

- `RECALLOPS_MODE=cloud`
- `DB_HOST`, `DB_PORT`, `DB_DATABASE`, `DB_USER`: use the **Session pooler** connection info from your Supabase project.
- `DB_PASSWORD`: PostgreSQL database password set/reset in Supabase database settings; not a publishable or secret API key. Quote if it contains spaces or # characters.
- `GROQ_API_KEY`: your Groq key; `GROQ_MODEL`: an available JSON-capable model for your account.
- `HINDSIGHT_API_URL`, `HINDSIGHT_API_KEY`, `HINDSIGHT_BANK_ID`: the URL, private key and actual bank ID for your Hindsight Cloud account. Use a dedicated synthetic-test bank.
- Keep generated `SECRET_KEY`, `FEEDBACK_VERIFICATION_TOKEN`, and `TELEMETRY_AUTH_TOKEN` private.
- Cloud mode and demo mode intentionally use separate DB/memory stores. Local demo records are not automatically copied to Supabase.
- Supabase publishable/secret API keys are not required for the direct SQL connection. Rotate any keys that were previously shared or committed.

Run the live provider preflight **on your computer** (Groq sends only a fixed synthetic connectivity prompt; Hindsight only recalls, and no feedback is retained):

```powershell
.\.venv\Scripts\python.exe check_cloud.py
```

If all three checks pass, run the additive schema initialization and start:

```powershell
.\.venv\Scripts\python.exe -m backend.database
.\.venv\Scripts\python.exe -m backend.app
```

Schema initialization creates missing tables only; it does not drop tables or migrate incompatible pre-existing schemas. Verify your cloud tables and back up existing data before migrations. The included learning-record migration can be run separately if necessary. Cloud connection/LLM/retain service calls must be validated using your own credentials; they were not executed against the live account during packaging.

## Full application workflow

1. In **Settings**, copy the verification and telemetry/memory tokens from your private .env to the session fields. Tokens stay in the current browser session, not source code. Click the connection check.
2. **Incidents**: create an incident, view/edit its status and severity, add logs, list persisted analyses and resolutions, or delete an incident.
3. **Log analyzer**: select/create an incident and submit an error log. To run anomaly and severity models, provide all 8 current measurements. For future failure prediction, supply 10–1440 chronological one-minute observations, with timezone-aware timestamp, and confirm there is no ongoing failure. Do not invent telemetry. The engine reports skipped/error modules separately.
4. **AI investigation**: select an incident, analyze it, then record a verified synthetic resolution. Select whether it succeeded and learn from that saved resolution. Repeated identical feedback returns the stored result; conflicting or concurrent feedback is blocked.
5. **Memory explorer**: search retained experience in the configured memory provider. Local memory is a demo substitute, not the Hindsight service.
6. **ML observability**: view real saved-model evaluation, download the JSON, run predictions for supplied historical metrics, and inspect/acknowledge alerts.
7. **Command center**: inspect actual stored incidents and collect real host telemetry. Missing application metrics are reported as unavailable.

All frontend pages are served by Flask on the same origin. Do not open HTML via file:// or a separate static server. CORS is disabled unless explicitly configured.

## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -q
.\.venv\Scripts\python.exe -m backend.ml.evaluation
.\.venv\Scripts\python.exe -m backend.ml.model_manifest
```

Existing tests and new real SQLite/HTTP/ML/learning integration tests use isolated test databases and synthetic feedback. ML evaluation reports contain synthetic holdout scores and model fingerprints. No cloud credentials are required for tests.

To collect telemetry independently every minute (optional, enable TELEMETRY_COLLECTION_ENABLED in .env):
```powershell
.\.venv\Scripts\python.exe -m backend.telemetry.worker
```
The standalone worker has no Flask request context; application-specific metrics are unavailable unless measured by a configured integration. Do not interpret active HTTP requests as database connections.

## Safety and scope

This is a local, single-user hackathon application, not a production multi-tenant incident platform. Do not expose Flask on the public Internet. Full user authentication/authorization, monitoring hardening, deployment, load testing, real incident labels and production evaluation remain necessary before public deployment. No recommended command is executed automatically. The existing feedback reconciliation workflow requires manual confirmation of external writes after failures. Deleting a local incident deletes its relational records, but retained experience is historical and remains in the memory store; use a dedicated demo bank for testing.

Keep `.env`, local databases, caches, model candidates and coverage files out of Git. Avoid force-pushing your main branch.

## Final release: quality verification

This release replaces the inactive legacy page styling with a single responsive interface, fixes alert connection cleanup and concurrent duplicate creation, and adds request validation, provider-client cleanup, telemetry correctness and regression tests. It does not retrain or replace the four supplied models.

### Upgrade from an older ZIP

Extract to a separate directory. Copy your private, working `.env` locally into the new project; never commit or share it. Back up existing databases first. If you use demo mode and want to preserve local records, copy the existing SQLite database while both versions are stopped. Cloud stores remain in Supabase and Hindsight. Review Hindsight's base URL (`https://api.hindsight.ai`) and bank ID.

### Full synthetic workflow

```powershell
python verify_workflow.py
python -m pytest tests/ --cov=backend --cov-report=term-missing --cov-report=html -q
```

The first command uses disposable local demo data even if your .env is configured for cloud; no live providers are invoked. For a real cloud end-to-end test, first set up a dedicated test Supabase project/database and Hindsight bank, configure their credentials in .env, initialize the schema, and run:

```powershell
python check_cloud.py
python verify_workflow.py --cloud --confirm-test-resources
```

This sends only synthetic test content, incurs provider usage, and creates and then removes a relational test incident. The synthetic retained experience remains in the dedicated memory bank; do not run this against real operational records. Recall may require indexing time. Check the separate provider preflight and workflow output; don't infer cloud correctness from demo tests.

### Browser smoke test (optional)
In a disposable demo workspace, set `RECALLOPS_MODE=demo`, `TELEMETRY_AUTH_TOKEN=browser-test` and `FEEDBACK_VERIFICATION_TOKEN=browser-verify`, then start Flask. Run these commands in a second terminal:

```powershell
python -m pip install playwright
python -m playwright install chromium
python experiments/browser_smoke.py
```

The smoke test creates synthetic demo records, checks incident creation/search, log saving, AI analysis, verified feedback, memory retrieval, seven page renders and mobile layout overflow. Screenshots are written to ignored `reports/browser-smoke/`. For a demo presentation, follow DEMO_GUIDE.md.
>>>>>>> e289f94 (feat: integrate complete RecallOPS AI final hackathon release)
