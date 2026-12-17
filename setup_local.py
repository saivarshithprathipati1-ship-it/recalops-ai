"""Create a private .env without overwriting existing credentials."""
from pathlib import Path
import secrets

root = Path(__file__).resolve().parent
path = root / ".env"
if path.exists():
    print(".env already exists; preserved. Review its RECALLOPS_MODE and tokens.")
else:
    contents = (root / ".env.example").read_text(encoding="utf-8")
    for name in ("SECRET_KEY", "FEEDBACK_VERIFICATION_TOKEN", "TELEMETRY_AUTH_TOKEN"):
        contents = contents.replace(name + "=\n", name + "=" + secrets.token_hex(32) + "\n")
    with path.open("x", encoding="utf-8") as file:
        file.write(contents)
    try:
        path.chmod(0o600)
    except OSError:
        pass
    print("Created private .env (demo mode). Open in VS Code to access local verification tokens.")
