"""Reproducibility metadata for persisted ML artifacts."""

import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone

import sklearn


MODEL_DIR = Path(__file__).resolve().parent / "saved_models"


def fingerprint(path):
    path = Path(path)
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_manifest(model_dir=MODEL_DIR):
    model_dir = Path(model_dir)
    models = {}
    for path in sorted(model_dir.glob("*.joblib")):
        models[path.name] = {
            "sha256": fingerprint(path),
            "bytes": path.stat().st_size,
        }
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scikit_learn_version": sklearn.__version__,
        "models": models,
        "production_validated": False,
    }


def write_manifest(output, model_dir=MODEL_DIR):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(build_manifest(model_dir), indent=2) + "\n", encoding="utf-8")
    return output


if __name__ == "__main__":
    write_manifest(Path(__file__).resolve().parents[2] / "reports" / "model_manifest.json")
