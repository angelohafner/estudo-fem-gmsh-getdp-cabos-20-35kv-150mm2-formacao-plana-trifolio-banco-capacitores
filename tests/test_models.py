from pathlib import Path

import pytest

from cable_fem.models import CableSpec, SystemSpec, load_system_spec


def make_cable_spec() -> CableSpec:
    return CableSpec(
        product_name="Prysmian Voltalene 20/35 kV 1x150 mm2 Al",
        part_number="46564537",
        conductor_area_m2=150.0e-6,
        conductor_diameter_m=14.0e-3,
        insulation_outer_diameter_m=33.1e-3,
        overall_diameter_m=39.0e-3,
        screen_area_m2=6.0e-6,
        dc_resistance_20_ohm_per_m=0.206 / 1000.0,
    )


def test_system_accepts_150_mm2_per_phase() -> None:
    system = SystemSpec(
        cable=make_cable_spec(),
        frequency_hz=60.0,
        parallel_cables_per_phase=1,
        phase_sequence=("A", "B", "C"),
        cable_clearance_m=1.0e-3,
        outer_domain_radius_m=1.0,
        screen_model_thickness_m=0.5e-3,
    )

    system.validate()

    assert system.phase_conductor_area_m2 == pytest.approx(150.0e-6)
    assert system.cable_pitch_m == pytest.approx(40.0e-3)


def test_system_rejects_wrong_phase_area() -> None:
    system = SystemSpec(
        cable=make_cable_spec(),
        frequency_hz=60.0,
        parallel_cables_per_phase=2,
        phase_sequence=("A", "B", "C", "A", "B", "C"),
        cable_clearance_m=1.0e-3,
        outer_domain_radius_m=1.0,
        screen_model_thickness_m=0.5e-3,
    )

    with pytest.raises(ValueError, match="150 mm2"):
        system.validate()


@pytest.mark.parametrize(
    ("field_name", "field_value", "message"),
    [
        ("frequency_hz", 0.0, "frequency"),
        ("cable_clearance_m", -1.0e-3, "clearance"),
        ("outer_domain_radius_m", 0.1, "outer domain"),
    ],
)
def test_system_rejects_invalid_dimensions(
    field_name: str,
    field_value: float,
    message: str,
) -> None:
    values = {
        "cable": make_cable_spec(),
        "frequency_hz": 60.0,
        "parallel_cables_per_phase": 1,
        "phase_sequence": ("A", "B", "C"),
        "cable_clearance_m": 1.0e-3,
        "outer_domain_radius_m": 1.0,
        "screen_model_thickness_m": 0.5e-3,
    }
    values[field_name] = field_value
    system = SystemSpec(**values)

    with pytest.raises(ValueError, match=message):
        system.validate()


def test_cable_rejects_non_nested_diameters() -> None:
    cable = make_cable_spec()
    cable = CableSpec(
        product_name=cable.product_name,
        part_number=cable.part_number,
        conductor_area_m2=cable.conductor_area_m2,
        conductor_diameter_m=34.0e-3,
        insulation_outer_diameter_m=33.1e-3,
        overall_diameter_m=cable.overall_diameter_m,
        screen_area_m2=cable.screen_area_m2,
        dc_resistance_20_ohm_per_m=cable.dc_resistance_20_ohm_per_m,
    )

    with pytest.raises(ValueError, match="nested"):
        cable.validate()


def test_load_system_spec_converts_catalogue_millimetres(tmp_path: Path) -> None:
    config_path = tmp_path / "case.yaml"
    config_path.write_text(
        """
cable:
  product_name: Test cable
  part_number: TEST-150
  conductor_area_mm2: 150.0
  conductor_diameter_mm: 14.0
  insulation_outer_diameter_mm: 33.1
  overall_diameter_mm: 39.0
  screen_area_mm2: 6.0
  dc_resistance_20_ohm_per_km: 0.206
system:
  frequency_hz: 60.0
  parallel_cables_per_phase: 1
  phase_sequence: [A, B, C]
  cable_clearance_mm: 1.0
  outer_domain_radius_m: 1.0
  screen_model_thickness_mm: 0.5
""".strip(),
        encoding="utf-8",
    )

    system = load_system_spec(config_path)

    assert system.cable.conductor_area_m2 == pytest.approx(150.0e-6)
    assert system.cable.overall_diameter_m == pytest.approx(39.0e-3)
    assert system.cable.dc_resistance_20_ohm_per_m == pytest.approx(2.06e-4)
