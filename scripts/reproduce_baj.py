from __future__ import annotations

import hashlib
import json
from pathlib import Path

from aat.config import load_config
from aat.experiment import run_experiment
from aat.reporting import build_report
from aat.robustness import build_reviewer_revision
from aat.practitioner import build_practitioner_pack
from build_baj_figures import main as build_baj_figures


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    """Reproduce the frozen Paper 1 experiment and build the BAJ practitioner pack."""
    config_path = ROOT / "configs" / "baj_final.yaml"
    config = load_config(config_path)

    run_experiment(config)
    build_report(config)
    build_reviewer_revision(config_path)
    practitioner_path = build_practitioner_pack(ROOT, config.output_dir)
    build_baj_figures()

    manifest = {}
    for path in sorted(config.output_dir.rglob("*")):
        if path.is_file():
            manifest[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    (config.output_dir / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(practitioner_path)


if __name__ == "__main__":
    main()
