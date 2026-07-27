# Flat versus Trefoil Matrix Comparison Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce a reproducible 150 m comparison of the complete flat and trefoil cable impedance matrices with manufacturer references and practical percentage conclusions.

**Architecture:** Keep the existing Gmsh/GetDP runners as numerical sources. Add a tested Python domain module for formation metrics and a dedicated orchestration/report runner that regenerates or reuses the native outputs.

**Tech Stack:** Python 3.13, NumPy, pandas, Matplotlib, pytest, Gmsh, GetDP 4.0.

## Global Constraints

- Frequency: 60 Hz.
- Temperature: 20 degC.
- Length: 150 m.
- Current: 300 A RMS.
- Power factor: 0 leading, representing an ideal purely capacitive bank.
- Nominal line voltage: 35 kV.
- Trefoil is the denominator for practical percentage comparisons.
- Do not interpret boundary-referenced `Z0` as a soil-return result.

---

### Task 1: Formation comparison domain calculations

**Files:**
- Create: `tests/test_formation_comparison.py`
- Create: `src/cable_fem/formation_comparison.py`

**Interfaces:**
- Consumes: `Zabc` in ohm/km and practical operating conditions.
- Produces: `FormationMetrics` and percentage comparison dictionaries.

- [ ] Add failing tests for matrix scaling, balanced loss, positive-sequence extraction, and trefoil-reference percentages.
- [ ] Run `pytest tests/test_formation_comparison.py -q` and observe the missing-module failure.
- [ ] Implement the minimum domain API.
- [ ] Re-run the focused tests and confirm they pass.

### Task 2: Consolidated native runner and report

**Files:**
- Create: `tests/test_formation_comparison_runner.py`
- Create: `scripts/run_getdp_formation_comparison.py`

**Interfaces:**
- Consumes: native phase-matrix CSVs, nominal direct-case CSV, catalogue values, and native figures.
- Produces: matrix, practical, manufacturer, and validation CSVs; two new figures; one Portuguese report.

- [ ] Add failing tests for required output labels, matrix row generation, and practical conclusion fields.
- [ ] Implement native-run orchestration, CSV generation, plots, report, and validation.
- [ ] Run focused tests until green.

### Task 3: Native execution and durable documentation

**Files:**
- Modify: `README.md`
- Modify: `PROJECT_CONTEXT.md`

**Interfaces:**
- Consumes: freshly regenerated GetDP outputs.
- Produces: final verified artifacts and handoff instructions.

- [ ] Execute `python scripts/run_getdp_formation_comparison.py`.
- [ ] Inspect all new figures and confirm all validation rows pass.
- [ ] Update README and project context with commands, results, and limits.
- [ ] Run `python -m compileall -q src scripts tests`.
- [ ] Run `python -m pytest -q`.
