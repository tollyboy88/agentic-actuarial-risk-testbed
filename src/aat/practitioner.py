from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


FRAMEWORK_ROWS = [
    {
        "step": 1,
        "activity": "Map the workflow and intended use",
        "practitioner_question": "Which stages, tools, hand-offs and decisions can materially affect the actuarial output?",
        "evidence_to_capture": "Stage map; owners; inputs and outputs; intended users; materiality threshold",
        "testbed_artifact": "Stage definitions and resolved configuration",
        "tas100_link": "Risk identification; Documentation; Communications",
    },
    {
        "step": 2,
        "activity": "Define clean reference and invariants",
        "practitioner_question": "What must remain true if the workflow is operating correctly?",
        "evidence_to_capture": "Known truth or independently reviewed baseline; reconciliations; schema and unit rules",
        "testbed_artifact": "Same-world no-fault control and validation rules",
        "tas100_link": "Data; Models; Documentation",
    },
    {
        "step": 3,
        "activity": "Catalogue material fault mechanisms",
        "practitioner_question": "How could data, tools, judgement, hand-offs, context or untrusted content fail?",
        "evidence_to_capture": "Fault taxonomy; injection point; expected control; severity rationale",
        "testbed_artifact": "F1-F7 fault catalogue and injection log",
        "tas100_link": "Risk identification; Judgement",
    },
    {
        "step": 4,
        "activity": "Map controls and recovery actions",
        "practitioner_question": "Which control detects the fault, who owns the decision, and how is contaminated work reversed?",
        "evidence_to_capture": "Control location; decision rights; clean checkpoint; replay or correction procedure",
        "testbed_artifact": "Topology configuration, control events and replay state",
        "tas100_link": "Models; Documentation",
    },
    {
        "step": 5,
        "activity": "Run paired fault-injection tests",
        "practitioner_question": "What changes because of the injected fault rather than ordinary model variation?",
        "evidence_to_capture": "Faulty trajectory and matched clean trajectory under the same world and seed",
        "testbed_artifact": "Paired final error and stage-level trajectory",
        "tas100_link": "Models; Data",
    },
    {
        "step": 6,
        "activity": "Measure detection, unresolved error and recovery",
        "practitioner_question": "Was the fault found, was its effect removed, and what residual error remained?",
        "evidence_to_capture": "Detection stage; silent failure; unresolved material error; replay outcome",
        "testbed_artifact": "Run-level outcomes and component ablations",
        "tas100_link": "Models; Documentation",
    },
    {
        "step": 7,
        "activity": "Stress assumptions and remove controls",
        "practitioner_question": "Does the conclusion survive weaker control performance and removal of individual safeguards?",
        "evidence_to_capture": "Sensitivity ranges; ablation results; ranking stability; known gaps",
        "testbed_artifact": "Detection sensitivity, capital grid and ablation tables",
        "tas100_link": "Judgement; Models; Risk identification",
    },
    {
        "step": 8,
        "activity": "Document the decision and monitoring plan",
        "practitioner_question": "What evidence supports deployment, what remains scenario-based, and when must the control be retested?",
        "evidence_to_capture": "Decision record; limitations; assumptions; monitoring triggers; change-control and review schedule",
        "testbed_artifact": "Practitioner guide, manifest, event ledger and versioned outputs",
        "tas100_link": "Documentation; Communications; Models",
    },
]


def practitioner_framework() -> pd.DataFrame:
    """Return the eight-step practitioner framework used by the BAJ paper."""
    return pd.DataFrame(FRAMEWORK_ROWS)


def build_control_evidence_summary(runs: pd.DataFrame, materiality: float = 0.01) -> pd.DataFrame:
    """Summarise control evidence without treating scenario capital as production truth."""
    required = {"run_id", "fault_type", "topology", "detected", "silent_failure", "paired_final_error"}
    missing = required - set(runs.columns)
    if missing:
        raise ValueError(f"runs missing required columns: {sorted(missing)}")
    faults = runs.loc[runs["fault_type"] != "CONTROL"].copy()
    faults["unresolved_failure"] = faults["paired_final_error"].abs() >= materiality
    grouped = faults.groupby("topology", as_index=False)
    summary = grouped.agg(
        fault_runs=("run_id", "size"),
        detection_rate=("detected", "mean"),
        silent_failure_rate=("silent_failure", "mean"),
        unresolved_failure_rate=("unresolved_failure", "mean"),
        median_absolute_paired_error=("paired_final_error", lambda x: float(np.median(np.abs(x)))),
        p95_absolute_paired_error=("paired_final_error", lambda x: float(np.quantile(np.abs(x), 0.95))),
    )
    return summary.sort_values(
        ["unresolved_failure_rate", "silent_failure_rate", "topology"]
    ).reset_index(drop=True)


def _write_table(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)
    frame.to_parquet(path.with_suffix(".parquet"), index=False)


def build_practitioner_pack(project_root: str | Path, output_dir: str | Path) -> Path:
    """Build BAJ-oriented practitioner artefacts from frozen experiment outputs."""
    root = Path(project_root).resolve()
    output = Path(output_dir).resolve()
    runs_path = output / "runs.parquet"
    if not runs_path.exists():
        raise FileNotFoundError(f"publication runs not found: {runs_path}")

    runs = pd.read_parquet(runs_path)
    checklist = practitioner_framework()
    summary = build_control_evidence_summary(runs)
    _write_table(checklist, output / "tables" / "practitioner_framework.csv")
    _write_table(summary, output / "tables" / "practitioner_control_summary.csv")

    reviewer = root / "outputs" / "reviewer_revision" / "tables"
    ablation_path = reviewer / "control_ablation.csv"
    ranking_path = reviewer / "ranking_stability.csv"
    audit_path = reviewer / "clrd_fault_audit.csv"

    evidence_lines: list[str] = []
    if ablation_path.exists():
        ablation = pd.read_csv(ablation_path)
        if {"scenario", "unresolved_failure_rate"}.issubset(ablation.columns):
            replay = ablation.loc[ablation["scenario"] == "without_replay_recovery"]
            baseline = ablation.loc[ablation["scenario"] == "validator_baseline"]
            if len(replay) and len(baseline):
                evidence_lines.append(
                    f"- Replay test: unresolved validator failure changes from "
                    f"{baseline.iloc[0]['unresolved_failure_rate']:.1%} to "
                    f"{replay.iloc[0]['unresolved_failure_rate']:.1%} when replay/recovery is removed."
                )

    if ranking_path.exists():
        ranking = pd.read_csv(ranking_path)
        share_col = "share_best_var" if "share_best_var" in ranking.columns else "share_best"
        if {"topology", share_col}.issubset(ranking.columns):
            top = ranking.sort_values(share_col, ascending=False).iloc[0]
            evidence_lines.append(
                f"- Sensitivity grid: no single reviewed architecture dominates; the most frequent "
                f"lowest-VaR topology is {top['topology']} in {top[share_col]:.1%} of scenarios."
            )

    if audit_path.exists():
        audit = pd.read_csv(audit_path)
        fault_col = "fault_type" if "fault_type" in audit.columns else "fault"
        unit = audit.loc[audit[fault_col] == "unit_x1000"] if fault_col in audit.columns else pd.DataFrame()
        if len(unit) and "detected" in unit.columns:
            evidence_lines.append(
                f"- Public-data unit stress: the enhanced local scale check detects "
                f"{unit['detected'].mean():.1%} of injected x1,000 faults; metadata and reconciliation "
                "controls remain necessary for the residual cases."
            )

    best = summary.iloc[0]
    evidence = (
        "\n".join(evidence_lines)
        if evidence_lines
        else "- Optional reviewer-revision tables were not found; see the core control summary."
    )
    framework_md = "\n".join(
        f"{int(row.step)}. **{row.activity}.** {row.practitioner_question}"
        for row in checklist.itertuples(index=False)
    )

    report = f"""# Practitioner guide: testing controls in automated actuarial workflows

This guide translates the testbed into an eight-step control-testing process for actuarial teams. It is a **testing and governance aid**, not a production failure-rate model or regulatory-capital model.

## Eight-step framework

{framework_md}

## Frozen demonstration evidence

The publication run contains {len(runs):,} runs across {runs['world_id'].nunique()} seeded worlds. On the unresolved-error metric used for practitioner comparison, the lowest observed rate in the frozen screening output is {best['unresolved_failure_rate']:.1%} for **{best['topology']}**. This is experimental evidence under the documented test design, not a universal ranking.

{evidence}

## Minimum evidence pack before relying on an automated workflow

- Versioned workflow map, tools, model versions and materiality definition.
- Input/output lineage and independently reviewable clean reference where feasible.
- Fault catalogue covering data, semantics, tool use, judgement, hand-offs, context and untrusted content.
- Control ownership, decision rights, clean checkpoints and tested recovery/replay procedure.
- Paired test results that distinguish detection from actual removal of financial contamination.
- Sensitivity and ablation evidence showing which conclusions depend on assumed control performance.
- Documented limitations and explicit identification of parameters that remain scenario assumptions.
- Monitoring and change-control triggers that require retesting after material workflow or model changes.

## Interpretation boundary

The framework is aligned with the practical intent of documenting model controls, testing, assumptions and limitations. It does not itself establish compliance with any professional or regulatory standard. Firms should map the evidence to their own governance, materiality and assurance requirements.
"""
    path = output / "PRACTITIONER_GUIDE.md"
    path.write_text(report, encoding="utf-8")
    return path
