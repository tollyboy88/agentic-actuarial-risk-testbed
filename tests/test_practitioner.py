import pandas as pd

from aat.practitioner import build_control_evidence_summary, practitioner_framework


def test_practitioner_framework_has_eight_steps():
    frame = practitioner_framework()
    assert frame["step"].tolist() == list(range(1, 9))
    assert frame["activity"].notna().all()
    assert frame["evidence_to_capture"].notna().all()


def test_control_summary_separates_detection_from_unresolved_error():
    runs = pd.DataFrame([
        {"run_id": "a", "fault_type": "F1_DATA", "topology": "T2_VALIDATOR", "detected": True, "silent_failure": False, "paired_final_error": 0.0},
        {"run_id": "b", "fault_type": "F1_DATA", "topology": "T2_VALIDATOR", "detected": True, "silent_failure": False, "paired_final_error": 0.02},
        {"run_id": "c", "fault_type": "F1_DATA", "topology": "T1_LINEAR", "detected": False, "silent_failure": True, "paired_final_error": 0.03},
        {"run_id": "d", "fault_type": "CONTROL", "topology": "T1_LINEAR", "detected": False, "silent_failure": False, "paired_final_error": 0.0},
    ])
    summary = build_control_evidence_summary(runs)
    validator = summary.loc[summary.topology == "T2_VALIDATOR"].iloc[0]
    linear = summary.loc[summary.topology == "T1_LINEAR"].iloc[0]
    assert validator.detection_rate == 1.0
    assert validator.unresolved_failure_rate == 0.5
    assert linear.silent_failure_rate == 1.0
    assert linear.unresolved_failure_rate == 1.0
