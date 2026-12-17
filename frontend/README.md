# Integrated frontend

Start Flask from the project root and open http://127.0.0.1:5000.
All seven pages share the existing RecallOPS navigation and use the same-origin
API client in `js/live.js`. The individual legacy preview scripts were removed
because they displayed illustrative records rather than the backend's stored
records. The application shows real records, labels demo/cloud mode, handles
errors, and requires the configured session tokens for sensitive operations.
