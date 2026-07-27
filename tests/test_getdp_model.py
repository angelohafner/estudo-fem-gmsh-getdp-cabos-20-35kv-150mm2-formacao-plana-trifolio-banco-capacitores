from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "cable_magnetodynamic.pro"
FLAT_GEO_PATH = ROOT / "models" / "flat_formation.geo"
TREFOIL_GEO_PATH = ROOT / "models" / "trefoil_formation.geo"
MATRIX_SCRIPT_PATH = ROOT / "scripts" / "run_getdp_matrix_study.py"
Y_SCRIPT_PATH = ROOT / "scripts" / "run_getdp_y_sequence_study.py"
VOLTAGE_SCRIPT_PATH = (
    ROOT / "scripts" / "run_getdp_voltage_source_study.py"
)


def test_getdp_model_exposes_complex_phase_current_parameters() -> None:
    model = MODEL_PATH.read_text(encoding="utf-8")

    for parameter in (
        "IAReal",
        "IAImag",
        "IBReal",
        "IBImag",
        "ICReal",
        "ICImag",
    ):
        assert f"{parameter} =" in model

    assert "Complex[IAReal, IAImag]" in model
    assert "Complex[IBReal, IBImag]" in model
    assert "Complex[ICReal, ICImag]" in model


def test_getdp_model_keeps_positive_sequence_as_default() -> None:
    model = MODEL_PATH.read_text(encoding="utf-8")

    assert "IAReal = {1.0," in model
    assert "IAImag = {0.0," in model
    assert "IBReal = {-0.5," in model
    assert "IBImag = {-0.8660254037844386," in model
    assert "ICReal = {-0.5," in model
    assert "ICImag = {0.8660254037844386," in model


def test_matrix_report_headers_do_not_contain_markdown_pipes() -> None:
    script = MATRIX_SCRIPT_PATH.read_text(encoding="utf-8")

    assert '"Modulo Zop (ohm/km)"' in script
    assert '"Maior modulo Iblind (A/A)"' in script
    assert '"|Zop| (ohm/km)"' not in script
    assert '"Maior |Iblind| (A/A)"' not in script


def test_getdp_model_contains_floating_y_network() -> None:
    model = MODEL_PATH.read_text(encoding="utf-8")

    assert "YCircuitMode = {0," in model
    assert "CurrentSourceA = Region[601]" in model
    assert "CurrentSourceB = Region[602]" in model
    assert "ReturnC = Region[603]" in model
    assert "{ Region CurrentSourceA; Branch {0, 1}; }" in model
    assert "{ Region CurrentSourceB; Branch {0, 2}; }" in model
    assert "{ Region ReturnC; Branch {0, 3}; }" in model
    assert "{ Region ConductorA; Branch {1, 4}; }" in model
    assert "{ Region ConductorB; Branch {2, 4}; }" in model
    assert "{ Region ConductorC; Branch {3, 4}; }" in model
    assert "CurrentSourceC" not in model


def test_getdp_circuit_modes_leave_phase_currents_unconstrained() -> None:
    model = MODEL_PATH.read_text(encoding="utf-8")

    marker_start = model.index("{ Name Current_2D;")
    marker_end = model.index("{ Name Voltage_2D;", marker_start)
    current_constraint = model[marker_start:marker_end]

    assert "If(!YCircuitMode && !VoltageSourceMode)" in current_constraint
    assert "Complex[ICReal, ICImag]" in current_constraint
    assert current_constraint.index(
        "If(!YCircuitMode && !VoltageSourceMode)"
    ) < (
        current_constraint.index("Complex[ICReal, ICImag]")
    )


def test_getdp_y_sources_have_zero_constitutive_global_term() -> None:
    model = MODEL_PATH.read_text(encoding="utf-8")

    assert (
        "GlobalTerm { [0.0 * Dof{Iz}, {Iz}]; "
        "In CircuitElements; }"
    ) in model


def test_getdp_model_exports_longitudinal_electric_field() -> None:
    model = MODEL_PATH.read_text(encoding="utf-8")

    assert "{ Name electricField;" in model
    assert "[-(Dt[{a}] + {ur})]" in model
    assert 'Print[electricField, OnElementsOf Conductors,' in model
    assert 'StrCat[outputPath, "e.pos"]' in model


def test_getdp_model_supports_open_screens_for_single_end_bonding() -> None:
    model = MODEL_PATH.read_text(encoding="utf-8")

    assert "ScreenOpenMode = {0," in model
    assert "If(ScreenOpenMode)" in model
    assert "{ Region ScreenA; Value 0.0; }" in model
    assert "If(!ScreenOpenMode)" in model
    assert 'StrCat[outputPath, "voltage_screen_A.txt"]' in model
    assert 'StrCat[outputPath, "voltage_screen_B.txt"]' in model
    assert 'StrCat[outputPath, "voltage_screen_C.txt"]' in model


def test_geo_defaults_match_requested_mesh_sizes() -> None:
    for path in (FLAT_GEO_PATH, TREFOIL_GEO_PATH):
        geo = path.read_text(encoding="utf-8")
        assert "hCable = {0.25e-3" in geo
        assert "hAirNear = {0.50e-3" in geo


def test_y_study_runner_never_sets_phase_c_current() -> None:
    script = Y_SCRIPT_PATH.read_text(encoding="utf-8")

    assert '"YCircuitMode"' in script
    assert '"IAReal"' in script
    assert '"IBReal"' in script
    assert "ICReal" not in script
    assert "ICImag" not in script


def test_y_report_headers_do_not_contain_markdown_pipes() -> None:
    script = Y_SCRIPT_PATH.read_text(encoding="utf-8")

    assert '"Modulo I (A)"' in script
    assert '"|I| A"' not in script


def test_getdp_model_contains_voltage_driven_floating_y_mode() -> None:
    model = MODEL_PATH.read_text(encoding="utf-8")

    assert "VoltageSourceMode = {0," in model
    assert "CableLength = {150.0," in model
    for parameter in (
        "VAReal",
        "VAImag",
        "VBReal",
        "VBImag",
        "VCReal",
        "VCImag",
    ):
        assert f"{parameter} =" in model
    assert "If(VoltageSourceMode)" in model
    assert "Complex[VAReal / CableLength, VAImag / CableLength]" in model
    assert "Complex[VBReal / CableLength, VBImag / CableLength]" in model
    assert "Complex[VCReal / CableLength, VCImag / CableLength]" in model


def test_voltage_study_runner_sets_voltages_but_not_phase_currents() -> None:
    script = VOLTAGE_SCRIPT_PATH.read_text(encoding="utf-8")

    assert '"VoltageSourceMode"' in script
    assert '"CableLength"' in script
    for parameter in (
        '"VAReal"',
        '"VAImag"',
        '"VBReal"',
        '"VBImag"',
        '"VCReal"',
        '"VCImag"',
    ):
        assert parameter in script
    for parameter in (
        '"IAReal"',
        '"IAImag"',
        '"IBReal"',
        '"IBImag"',
        '"ICReal"',
        '"ICImag"',
    ):
        assert parameter not in script
