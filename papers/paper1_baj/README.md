# Paper 1 - British Actuarial Journal contributed-paper route

## Positioning

The paper is framed as a **practitioner control-testing and governance framework** for automated actuarial workflows. The experimental testbed supplies demonstration evidence; it is not presented as a new general statistical estimator, a production language-model failure-rate model, or a regulatory-capital model.

Working title:

**A practical fault-injection framework for testing controls in automated actuarial workflows**

## Reproduction

From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[test]"
.venv\Scripts\python scripts\reproduce_baj.py
.venv\Scripts\python -m pytest
```

The BAJ reproduction script regenerates the frozen screening experiment, robustness analyses, practitioner evidence pack and high-resolution publication figures.

## Practitioner contribution

The BAJ version leads with an eight-step framework:

1. map the workflow and intended use;
2. define the clean reference and invariants;
3. catalogue material fault mechanisms;
4. map controls and recovery actions;
5. run paired fault-injection tests;
6. measure detection, unresolved error and recovery;
7. stress assumptions and remove controls; and
8. document the decision and monitoring plan.

The main governance lesson is that **detection and recovery are different claims**. A detector is not treated as a successful control if material paired error remains after detection.

## Submission artefacts

The manuscript is prepared as a BAJ **Contributed Paper** with UK English, numbered sections/subsections/paragraphs, a 100-200 word abstract, explicit declarations, separate figures and a practitioner-focused discussion.

Run `scripts/build_baj_figures.py` to generate `Figure_1.tiff` to `Figure_7.tiff` at 900 dpi in this folder's `figures/` directory.

## Evidence boundary

All monetary outputs remain scenario conditioned. Production fault incidence, review effectiveness, economic conversion, remediation cost and cross-firm dependence require firm evidence before operational-risk or capital use.
