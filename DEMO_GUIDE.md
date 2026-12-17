# RecallOPS AI | Hackathon demonstration

## The problem
Incident responders repeatedly investigate similar outages. Logs, telemetry and past resolutions often live in different systems, slowing triage and losing institutional knowledge.

## The solution
RecallOPS AI brings the workflow together: create an incident, combine four ML model outputs with optional Groq diagnosis and Hindsight retrieval, review proposed actions, and preserve a verified synthetic outcome so the next investigation can retrieve useful experience.

## Three-minute walkthrough

1. **Command center:** Show the real incident counts, severity chart and configured providers. Explain that these are database-backed, not fabricated data.
2. **Incidents:** Create a clearly labeled synthetic PostgreSQL timeout incident. Explain the persistent record.
3. **Log analyzer:** Submit the synthetic log. Explain which modules succeeded or were skipped. Optional telemetry must be explicitly synthetic for demonstrations; don't represent invented values as system measurements. Use the scripted verification workflow for the full four-model test.
4. **AI investigation:** Discuss the probable cause as a hypothesis and the diagnostic suggestions as human-reviewed actions, not automatic remediations.
5. **Verified feedback:** Save a synthetic verified resolution, then learn from it. Show duplicate prevention by repeating the learning request.
6. **Memory explorer:** Retrieve the synthetic experience. Cloud mode uses real Hindsight; demo mode uses a local deterministic substitute.
7. **ML observability:** Show evaluation metrics and confusion matrices, and explain the synthetic holdout limitation honestly.

## Architecture
Browser dashboard → Flask JSON endpoints → SQLAlchemy / SQLite or PostgreSQL → incident, log, prediction and resolution records.

Flask analytical engine → four pre-trained scikit-learn models + optional Groq analysis and Hindsight retrieval. Human-verified synthetic feedback → learning record → optional Hindsight retain → later retrieval.

Separate host telemetry worker → SQLite measurements and alerts. Missing inputs stay unavailable, never fabricated.

## Judge Q&A
- **What makes this different?** It combines analysis with a verified feedback and retrieval loop instead of only summarizing logs.
- **Is this automatic remediation?** No. A human reviews the report. No commands are executed.
- **Does it work offline?** Core workflow, persisted records, fitted model inference and local demo memory do; Groq and Hindsight require network and credentials.
- **How accurate are the models?** The included results come from synthetic holdout data; production performance remains unknown. No production performance guarantee is claimed.
- **How is it tested?** See VERIFICATION.md, automated tests and the repeatable synthetic workflow. Live cloud writes require dedicated test resources.

## Before presenting
Run the full tests, `python check_cloud.py` in cloud mode and the dedicated test workflow in the intended environment. Keep a demo-mode fallback in case network access fails. Never display your .env, API keys or database password on the projector.
