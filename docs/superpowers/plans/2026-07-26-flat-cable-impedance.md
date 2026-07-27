# Flat Cable Impedance Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use
> superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use
> checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and execute a traceable 2D harmonic FEM study for a 20/35 kV
three-phase cable installation with one 150 mm2 aluminium cable per phase and
solidly bonded screens.

**Architecture:** Python creates the concentric cable geometry and triangular
mesh through the Gmsh API, assembles first-order triangular finite elements
with SciPy, solves the coupled magnetic-vector-potential and phase-current
constraints, and writes engineering results and plots. Structured YAML input
keeps catalogue values and assumptions outside the solver.

**Tech Stack:** Python 3.13, Gmsh 4.15, NumPy, SciPy, pandas, Matplotlib,
Plotly, PyYAML, pytest.

## Global Constraints

- Frequency: 60 Hz.
- Installed aluminium area: 150 mm2 per phase.
- Cable sequence: `A B C`.
- Adjacent outer-sheath clearance: 1.0 mm.
- Screens: 6 mm2 copper, solidly bonded at both ends.
- Source dimensions: Prysmian Voltalene 20/35 kV part number 46564537.
- Phasor convention: `exp(j omega t)`.
- Code identifiers and comments: English.
- Results and visible report text: Portuguese.

---

### Task 1: Configuration and Catalogue Model

**Files:**

- Create: `pyproject.toml`
- Create: `config/cable_system.yaml`
- Create: `src/cable_fem/__init__.py`
- Create: `src/cable_fem/models.py`
- Test: `tests/test_models.py`

**Interfaces:**

- Produces: `CableSpec`, `SystemSpec`, and `load_system_spec(Path)`.

- [ ] Write tests that reject inconsistent radii, non-positive frequency, and
  a phase area different from 150 mm2.
- [ ] Run `python -m pytest tests/test_models.py -v` and confirm the tests fail
  because the configuration API does not exist.
- [ ] Implement typed dataclasses and YAML loading with explicit SI conversion.
- [ ] Run the tests and confirm they pass.

### Task 2: Geometry and Gmsh Mesh

**Files:**

- Create: `src/cable_fem/geometry.py`
- Create: `src/cable_fem/mesh.py`
- Test: `tests/test_geometry.py`

**Interfaces:**

- Consumes: `SystemSpec`.
- Produces: `build_geometry(SystemSpec, Path) -> GeometryMetadata` and
  `load_mesh(Path) -> MeshData`.

- [ ] Write tests for three centres, 40.0 mm pitch, `ABC` ordering,
  material-region counts, and positive triangle areas.
- [ ] Run `python -m pytest tests/test_geometry.py -v` and confirm the tests
  fail because geometry functions are missing.
- [ ] Implement concentric OCC surfaces, physical groups, local mesh fields,
  second-order-safe MSH 4.1 output, and a mesh reader using the Gmsh API.
- [ ] Run the tests and inspect the generated MSH file.

### Task 3: Harmonic FEM Assembly

**Files:**

- Create: `src/cable_fem/fem.py`
- Create: `src/cable_fem/materials.py`
- Test: `tests/test_fem.py`

**Interfaces:**

- Consumes: `MeshData`, `SystemSpec`, temperature, frequency, phase currents.
- Produces: `solve_harmonic_case(...) -> HarmonicSolution`.

- [ ] Write a one-conductor DC test with hand-derived
  `R = 1 / (sigma * area)` and a balanced-current conservation test.
- [ ] Run `python -m pytest tests/test_fem.py -v` and confirm the expected
  missing-function failures.
- [ ] Assemble P1 stiffness and conductivity matrices, enforce the far-boundary
  Dirichlet condition, append three phase-current constraints, and solve the
  sparse complex system.
- [ ] Recover element current density, phase currents, screen currents, losses,
  magnetic field, and phase voltage gradients.
- [ ] Run the FEM tests and confirm the DC resistance and current constraints
  pass.

### Task 4: Impedance Extraction and Validation

**Files:**

- Create: `src/cable_fem/results.py`
- Create: `src/cable_fem/validation.py`
- Test: `tests/test_results.py`

**Interfaces:**

- Consumes: `HarmonicSolution`.
- Produces: `CaseResults`, positive-sequence impedance, current-sharing tables,
  and `ValidationResult`.

- [ ] Write tests using literal balanced phasors to verify symmetrical-component
  extraction and complex-power impedance.
- [ ] Run `python -m pytest tests/test_results.py -v` and confirm the tests fail.
- [ ] Implement phase and positive-sequence impedance extraction, unit
  conversion, loss accounting, and numerical acceptance checks.
- [ ] Run all tests and confirm they pass.

### Task 5: Study Runner and Engineering Outputs

**Files:**

- Create: `src/cable_fem/plotting.py`
- Create: `src/cable_fem/reporting.py`
- Create: `scripts/run_study.py`
- Create: `scripts/run_validation.py`
- Create: `README.md`
- Create: `PROJECT_CONTEXT.md`
- Create: `docs/catalog_sources.md`

**Interfaces:**

- Consumes: configuration and solver interfaces from Tasks 1-4.
- Produces: `outputs/mesh`, `outputs/figures`, `outputs/data`, and
  `outputs/reports`.

- [ ] Add a CLI test that runs a coarse validation case in a temporary output
  directory and checks JSON/CSV result schemas.
- [ ] Run the CLI test and confirm it fails before the runner exists.
- [ ] Implement 20 degC and 90 degC runs, mesh/domain sensitivity cases,
  Matplotlib PNG figures, Plotly HTML figures, CSV/JSON exports, and the
  Portuguese Markdown report.
- [ ] Run `python scripts/run_study.py --config config/cable_system.yaml`.
- [ ] Run `python scripts/run_validation.py`.
- [ ] Run `python -m pytest -q`.
- [ ] Inspect every generated figure for labels, units, clipping, and phase
  order.
- [ ] Update README and PROJECT_CONTEXT with commands, results, limitations,
  and the exact validation status.
