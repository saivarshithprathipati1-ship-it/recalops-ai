from backend.ml.model_manifest import build_manifest


def test_model_manifest_fingerprints_artifacts(tmp_path):
    artifact = tmp_path / "model.joblib"
    artifact.write_bytes(b"test-artifact")
    manifest = build_manifest(tmp_path)
    assert manifest["production_validated"] is False
    assert manifest["models"]["model.joblib"]["bytes"] == 13
    assert len(manifest["models"]["model.joblib"]["sha256"]) == 64
