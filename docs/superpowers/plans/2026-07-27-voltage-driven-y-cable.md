# Voltage-Driven Floating-Y Cable Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Solve the 150 m flat cable case from balanced 1 V Y-connected voltage sources and report the resulting currents and operational voltage/current ratios.

**Architecture:** Add a voltage-source mode to the existing GetDP network while preserving both current modes. Add a small tested augmented-matrix solver to the Python domain layer, then use a dedicated runner to execute, validate, and report the direct GetDP case.

**Tech Stack:** Python 3.13, NumPy, pandas, Matplotlib, pytest, Gmsh, GetDP 4.0.

## Global Constraints

- Frequency is 60 Hz and temperature is 20 degC.
- Cable length is 150 m.
- Source voltages are 1 V RMS at 0, -120, and +120 degrees.
- Receiving star is floating; screen voltage gradients are zero.
- Flat geometry, nominal 1 m domain, and existing 0.1 mm/1.0 mm mesh are reused.
- No phase current is imposed in voltage-source mode.

---

### Task 1: Augmented floating-star matrix solver

**Files:**
- Modify: `tests/test_getdp_study.py`
- Modify: `src/cable_fem/getdp_study.py`

**Interfaces:**
- Consumes: a complex `3 x 3` phase impedance matrix in ohm/m, phase source voltages in volts, and length in metres.
- Produces: `VoltageDrivenStarResult` from `solve_voltage_driven_floating_star(...)`.

- [ ] Add tests for a diagonal balanced matrix, an untransposed matrix, invalid dimensions, and non-positive length.
- [ ] Run `pytest tests/test_getdp_study.py -q` and confirm the new tests fail because the API is absent.
- [ ] Implement the augmented KCL solve and balanced phase-voltage helper.
- [ ] Run `pytest tests/test_getdp_study.py -q` and confirm all tests pass.

### Task 2: GetDP voltage-source circuit mode

**Files:**
- Modify: `tests/test_getdp_model.py`
- Modify: `models/cable_magnetodynamic.pro`

**Interfaces:**
- Consumes: `VoltageSourceMode`, `CableLength`, and six source-voltage real/imaginary parameters.
- Produces: unconstrained conductor currents and existing scalar GetDP output files.

- [ ] Add static tests proving voltage mode constrains all three circuit-source voltages and does not constrain conductor currents.
- [ ] Run `pytest tests/test_getdp_model.py -q` and confirm the tests fail for the missing mode.
- [ ] Add the voltage parameters, conditional constraints, and circuit activation to the `.pro` model.
- [ ] Run `pytest tests/test_getdp_model.py -q` and confirm all tests pass.
- [ ] Run a direct GetDP pilot on the nominal flat mesh and verify that all expected scalar files are produced.

### Task 3: Reproducible voltage-driven study

**Files:**
- Create: `tests/test_voltage_source_study.py`
- Create: `scripts/run_getdp_voltage_source_study.py`

**Interfaces:**
- Consumes: nominal flat mesh, voltage-mode GetDP outputs, and nominal `Zabc` CSV.
- Produces: phase, sequence, power, and validation CSVs plus a Markdown report and current-phasor figure.

- [ ] Add tests for source/cable ratio calculation, receiving-neutral reconstruction, and report labels.
- [ ] Run `pytest tests/test_voltage_source_study.py -q` and confirm failure because the runner is absent.
- [ ] Implement GetDP execution, result processing, matrix validation, power checks, CSV export, plotting, and report generation.
- [ ] Run the focused tests and then execute `python scripts/run_getdp_voltage_source_study.py`.
- [ ] Confirm every validation row passes.

### Task 4: Documentation and regression

**Files:**
- Modify: `README.md`
- Modify: `PROJECT_CONTEXT.md`

**Interfaces:**
- Consumes: verified output values and commands.
- Produces: durable project handoff documentation.

- [ ] Document the voltage-driven circuit, commands, outputs, interpretation, and limits.
- [ ] Run `python -m compileall src scripts tests`.
- [ ] Run `python -m pytest -q`.
- [ ] Re-run both GetDP voltage and current modes as smoke tests.
- [ ] Record final validation results and note that this workspace is not a Git repository, so no commit is possible.

