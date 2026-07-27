from pathlib import Path

import numpy as np
import pytest

from cable_fem.atp import (
    AtpSettings,
    build_cable_parameters_deck,
    compact_atp_float,
    parse_total_impedance_matrix,
    sequence_impedance_matrix,
)
from cable_fem.models import load_system_spec


CONFIG_PATH = Path("config/cable_system.yaml")


def test_compact_atp_float_uses_ten_columns() -> None:
    assert len(compact_atp_float(0.016607599)) == 10
    assert compact_atp_float(0.016607599).strip() == "1.66076E-2"


def test_build_cable_parameters_deck_grounds_three_screens() -> None:
    system = load_system_spec(CONFIG_PATH)
    settings = AtpSettings(
        earth_resistivity_ohm_m=100.0,
        burial_depth_m=1.0,
        insulation_relative_permittivity=2.3,
        jacket_relative_permittivity=3.5,
        copper_resistivity_20_ohm_m=1.7241e-8,
        model_length_m=1.0,
        screen_grounding="both_ends",
    )

    deck = build_cable_parameters_deck(system, settings, grounded_screens=True)

    assert "CABLE PARAMETERS" in deck
    assert "    2   -1    3         1    0              3    0    0" in deck
    assert "4.00000E-2" in deck


def test_parse_total_impedance_matrix(tmp_path: Path) -> None:
    listing = tmp_path / "case.lis"
    listing.write_text(
        """
            Total impedance [Zc], in ohm/m
  5.84139E-04  3.82733E-04  3.72691E-04
  5.74789E-04  4.17676E-04  3.72564E-04  Core 1

  3.82733E-04  5.98283E-04  3.82733E-04
  4.17676E-04  5.60625E-04  4.17676E-04  Core 2

  3.72691E-04  3.82733E-04  5.84139E-04
  3.72564E-04  4.17676E-04  5.74789E-04  Core 3
""".strip(),
        encoding="utf-8",
    )

    matrix = parse_total_impedance_matrix(listing)

    assert matrix.shape == (3, 3)
    assert matrix[0, 0] == pytest.approx(5.84139e-4 + 5.74789e-4j)


def test_sequence_impedance_matrix_positive_sequence_entry() -> None:
    matrix = np.asarray(
        [
            [5.84139e-4 + 5.74789e-4j, 3.82733e-4 + 4.17676e-4j, 3.72691e-4 + 3.72564e-4j],
            [3.82733e-4 + 4.17676e-4j, 5.98283e-4 + 5.60625e-4j, 3.82733e-4 + 4.17676e-4j],
            [3.72691e-4 + 3.72564e-4j, 3.82733e-4 + 4.17676e-4j, 5.84139e-4 + 5.74789e-4j],
        ],
        dtype=np.complex128,
    )

    sequence = sequence_impedance_matrix(matrix) * 1000.0

    assert sequence[1, 1].real == pytest.approx(0.209468)
    assert sequence[1, 1].imag == pytest.approx(0.167429)
