from pathlib import Path

import numpy as np
import pytest

from cable_fem.getdp_study import (
    GetdpCasePhasors,
    PHASES,
    assemble_phase_impedance_matrix,
    balanced_phase_currents,
    balanced_phase_voltages,
    calculate_voltage_drop,
    floating_star_expected_current,
    operational_impedances,
    phase_to_sequence_impedance_matrix,
    parse_getdp_phasor,
    positive_sequence,
    reconstruct_phase_voltages,
    sequence_components,
    solve_voltage_driven_floating_star,
)


def test_parse_getdp_phasor_reads_real_and_imaginary_parts(
    tmp_path: Path,
) -> None:
    path = tmp_path / "voltage_A.txt"
    path.write_text(
        " 0 0.0002525247816536722 0.0001701604461748658\n",
        encoding="utf-8",
    )

    assert parse_getdp_phasor(path) == pytest.approx(
        complex(0.0002525247816536722, 0.0001701604461748658)
    )


def test_positive_sequence_recovers_balanced_impedance() -> None:
    currents = balanced_phase_currents(1.0)
    impedance = complex(0.21e-3, 0.16e-3)
    voltages = {
        phase: impedance * current
        for phase, current in currents.items()
    }

    assert positive_sequence(currents) == pytest.approx(1.0 + 0.0j)
    assert positive_sequence(voltages) == pytest.approx(impedance)


def test_voltage_drop_exact_matches_short_balanced_line_approximation() -> None:
    currents = balanced_phase_currents(1.0)
    impedance = complex(0.21e-3, 0.16e-3)
    voltage_gradients = {
        phase: impedance * current
        for phase, current in currents.items()
    }

    result = calculate_voltage_drop(
        voltage_gradients,
        length_m=150.0,
        current_a=300.0,
        power_factor=0.9,
        nominal_line_voltage_v=35_000.0,
    )

    assert result.average_line_drop_v == pytest.approx(
        result.approximate_line_drop_v,
        rel=2.0e-3,
    )
    assert result.average_line_drop_v > 0.0
    assert result.maximum_line_drop_v >= result.average_line_drop_v
    assert result.minimum_line_drop_v <= result.average_line_drop_v


def test_pure_capacitive_load_produces_voltage_rise() -> None:
    currents = balanced_phase_currents(1.0)
    impedance = complex(0.21e-3, 0.16e-3)
    voltage_gradients = {
        phase: impedance * current
        for phase, current in currents.items()
    }

    result = calculate_voltage_drop(
        voltage_gradients,
        length_m=150.0,
        current_a=300.0,
        power_factor=0.0,
        power_factor_mode="leading",
        nominal_line_voltage_v=35_000.0,
    )

    assert result.average_line_drop_v == pytest.approx(
        result.approximate_line_drop_v,
        rel=2.0e-3,
    )
    assert result.average_line_drop_v < 0.0
    assert result.approximate_line_drop_v < 0.0


def _basis_case(
    phase_impedance_matrix: list[list[complex]],
    excited_phase: str,
) -> GetdpCasePhasors:
    column = PHASES.index(excited_phase)
    currents = {
        phase: complex(1.0 if phase == excited_phase else 0.0)
        for phase in PHASES
    }
    voltages = {
        phase: phase_impedance_matrix[row][column]
        for row, phase in enumerate(PHASES)
    }
    return GetdpCasePhasors(
        phase_voltage_gradients_v_per_m=voltages,
        screen_voltage_gradients_v_per_m={phase: 0.0j for phase in PHASES},
        phase_currents_a=currents,
        screen_currents_a={phase: 0.0j for phase in PHASES},
        conductor_losses_w_per_m=0.0,
        screen_losses_w_per_m=0.0,
    )


def test_assemble_phase_impedance_matrix_uses_basis_cases_as_columns() -> None:
    expected = [
        [0.31e-3 + 0.42e-3j, 0.02e-3 + 0.11e-3j, 0.01e-3 + 0.08e-3j],
        [0.02e-3 + 0.11e-3j, 0.35e-3 + 0.44e-3j, 0.02e-3 + 0.11e-3j],
        [0.01e-3 + 0.08e-3j, 0.02e-3 + 0.11e-3j, 0.31e-3 + 0.42e-3j],
    ]
    basis_cases = {
        phase: _basis_case(expected, phase)
        for phase in PHASES
    }

    actual = assemble_phase_impedance_matrix(basis_cases)

    assert actual == pytest.approx(np.asarray(expected))


def test_phase_to_sequence_matrix_recovers_circulant_sequence_terms() -> None:
    z0 = complex(0.8e-3, 0.9e-3)
    z1 = complex(0.21e-3, 0.16e-3)
    z2 = complex(0.22e-3, 0.17e-3)
    operator = complex(-0.5, 3.0**0.5 / 2.0)
    transform = [
        [1.0, 1.0, 1.0],
        [1.0, operator**2, operator],
        [1.0, operator, operator**2],
    ]
    transform_array = np.asarray(transform, dtype=complex)
    expected_sequence = np.diag([z0, z1, z2])
    phase_matrix = (
        transform_array
        @ expected_sequence
        @ np.linalg.inv(transform_array)
    )

    actual = phase_to_sequence_impedance_matrix(phase_matrix)

    assert actual == pytest.approx(expected_sequence)


def test_reconstruct_phase_voltages_matches_matrix_vector_product() -> None:
    matrix = [
        [0.31e-3 + 0.42e-3j, 0.02e-3 + 0.11e-3j, 0.01e-3 + 0.08e-3j],
        [0.02e-3 + 0.11e-3j, 0.35e-3 + 0.44e-3j, 0.02e-3 + 0.11e-3j],
        [0.01e-3 + 0.08e-3j, 0.02e-3 + 0.11e-3j, 0.31e-3 + 0.42e-3j],
    ]
    currents = balanced_phase_currents(1.0)

    actual = reconstruct_phase_voltages(matrix, currents)

    expected_a = sum(
        matrix[0][index] * currents[phase]
        for index, phase in enumerate(PHASES)
    )
    assert actual["A"] == pytest.approx(expected_a)
    assert set(actual) == set(PHASES)


def test_floating_star_expected_current_closes_kcl() -> None:
    operator = complex(-0.5, 3.0**0.5 / 2.0)
    current_a = 1.0 + 0.0j
    current_b = operator**2

    current_c = floating_star_expected_current(current_a, current_b)

    assert current_c == pytest.approx(operator)
    assert current_a + current_b + current_c == pytest.approx(0.0j)


def test_sequence_components_identify_positive_sequence() -> None:
    currents = balanced_phase_currents(1.0)

    components = sequence_components(currents)

    assert components["0"] == pytest.approx(0.0j, abs=1.0e-12)
    assert components["1"] == pytest.approx(1.0 + 0.0j)
    assert components["2"] == pytest.approx(0.0j, abs=1.0e-12)


def test_operational_impedances_and_z1_are_distinct_quantities() -> None:
    currents = balanced_phase_currents(1.0)
    expected_operational = {
        "A": complex(0.25e-3, 0.17e-3),
        "B": complex(0.21e-3, 0.15e-3),
        "C": complex(0.17e-3, 0.18e-3),
    }
    gradients = {
        phase: expected_operational[phase] * currents[phase]
        for phase in PHASES
    }

    actual = operational_impedances(gradients, currents)
    gradient_sequence = sequence_components(gradients)
    current_sequence = sequence_components(currents)
    z1 = gradient_sequence["1"] / current_sequence["1"]

    assert actual == pytest.approx(expected_operational)
    assert z1 == pytest.approx(
        sum(expected_operational.values()) / 3.0
    )


def test_balanced_phase_voltages_follow_positive_sequence() -> None:
    actual = balanced_phase_voltages(1.0)

    assert actual["A"] == pytest.approx(1.0 + 0.0j)
    assert actual["B"] == pytest.approx(
        complex(-0.5, -0.8660254037844386)
    )
    assert actual["C"] == pytest.approx(
        complex(-0.5, 0.8660254037844386)
    )


def test_voltage_driven_floating_star_solves_balanced_diagonal_line() -> None:
    phase_impedance = np.diag(
        [
            complex(0.1, 0.2),
            complex(0.1, 0.2),
            complex(0.1, 0.2),
        ]
    )
    source_voltages = balanced_phase_voltages(1.0)

    result = solve_voltage_driven_floating_star(
        phase_impedance,
        source_voltages,
        length_m=10.0,
    )

    expected_current_a = 1.0 / complex(1.0, 2.0)
    assert result.phase_currents_a["A"] == pytest.approx(
        expected_current_a
    )
    assert result.phase_currents_a["B"] == pytest.approx(
        expected_current_a * complex(-0.5, -0.8660254037844386)
    )
    assert result.phase_currents_a["C"] == pytest.approx(
        expected_current_a * complex(-0.5, 0.8660254037844386)
    )
    assert result.receiver_star_voltage_v == pytest.approx(0.0j, abs=1.0e-12)
    assert result.cable_voltage_drops_v == pytest.approx(source_voltages)


def test_voltage_driven_floating_star_matches_untransposed_reference() -> None:
    phase_impedance_ohm_per_km = np.asarray(
        [
            [
                complex(0.2687731690353189, 0.3761950183943038),
                complex(0.06356088626915538, 0.2252965734689274),
                complex(0.0565860192351865, 0.17469174689107722),
            ],
            [
                complex(0.06356088626915536, 0.2252965734689275),
                complex(0.2762478754011695, 0.3738953391546834),
                complex(0.06356159199185486, 0.2252982578606217),
            ],
            [
                complex(0.05658601923518653, 0.1746917468910773),
                complex(0.06356159199185486, 0.2252982578606218),
                complex(0.268774745108765, 0.3762008236631584),
            ],
        ],
        dtype=complex,
    )

    result = solve_voltage_driven_floating_star(
        phase_impedance_ohm_per_km / 1000.0,
        balanced_phase_voltages(1.0),
        length_m=150.0,
    )

    assert result.phase_currents_a["A"] == pytest.approx(
        complex(17.592696274788675, -12.67858668804289)
    )
    assert result.phase_currents_a["B"] == pytest.approx(
        complex(-23.991845008972987, -12.482118802060603)
    )
    assert result.phase_currents_a["C"] == pytest.approx(
        complex(6.399148734184311, 25.160705490103492)
    )
    assert result.receiver_star_voltage_v == pytest.approx(
        complex(-0.012805445598491007, 0.06696173907082341)
    )
    assert sum(result.phase_currents_a.values()) == pytest.approx(
        0.0j,
        abs=1.0e-12,
    )


def test_voltage_driven_floating_star_rejects_invalid_inputs() -> None:
    source_voltages = balanced_phase_voltages(1.0)

    with pytest.raises(ValueError, match="shape"):
        solve_voltage_driven_floating_star(
            np.eye(2, dtype=complex),
            source_voltages,
            length_m=150.0,
        )
    with pytest.raises(ValueError, match="length"):
        solve_voltage_driven_floating_star(
            np.eye(3, dtype=complex),
            source_voltages,
            length_m=0.0,
        )
