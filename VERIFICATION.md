# Final release verification

## Verified in the release workspace
- Python 3.12.16, pinned requirements including scikit-learn 1.9.1.
- 191 automated tests passed (previous archive: 131). Zero failures and no warnings reported in the strict run with ResourceWarning and PytestUnraisableExceptionWarning treated as errors. The test-only environment's unrelated global pytest plugin autoload was disabled.
- Backend statement coverage: 1,581 / 2,296 statements = 68.9% (previous Windows report: 58%). Non-ML backend modules: 82.9%. This is not 90% full runtime coverage, nor proof of zero bugs. Mixed training/inference modules, alternate error paths and standalone generators remain partially tested.
- Alert connections checked explicitly for closure; concurrent duplicate creation tested. SQLite test engine disposed and static-file test responses explicitly closed.
- Independent synthetic demo workflow passed persisted incident creation, logs, all four fitted ML modules, AI local rules, local memory retrieval, verified retention, duplicate suppression, status update and relational cleanup.
- Real Chromium browser smoke test: all seven pages, desktop/mobile rendering, no horizontal page overflow at 390px, no uncaught JS errors, incident creation/filtering, log save, local investigation, verified learning and memory search. This is not exhaustive accessibility or cross-browser certification.
- Original model artifacts and synthetic training data retained; evaluation tests loaded all four artifacts. Previous synthetic evaluation F1 scores: incident classification 100%, anomaly detection 87.9%, severity prediction 100%, failure prediction 97.11%. These are not real-world performance scores.
- Correct Hindsight cloud URL is prefilled; user-specific database host and username have been removed from the template. Use your original private working .env locally.

## Still requires user-side verification
- Actual PostgreSQL/Groq/Hindsight connectivity previously passed on the user's laptop, but live cloud writes were not performed in this release workspace. Run check_cloud.py and the optional dedicated cloud workflow before presenting. No cloud credentials are packaged.
- Python 3.13 Windows strict warning rerun is recommended; the strict release run was on Python 3.12 Linux. Full live-provider errors, load testing, real production labels, comprehensive authentication/authorization and deployment hardening are not established. This remains a local single-user hackathon application.
- No claim of a guaranteed judging score, bug-free implementation or production certification is made.

Run: `python -m pytest tests/ --cov=backend --cov-report=term-missing -q -W error::ResourceWarning -W error::pytest.PytestUnraisableExceptionWarning`.
