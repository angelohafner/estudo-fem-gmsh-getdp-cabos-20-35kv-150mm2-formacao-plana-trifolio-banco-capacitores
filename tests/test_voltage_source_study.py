import pytest

from cable_fem.getdp_study import (
    GetdpCasePhasors,
    balanced_phase_voltages,
)
from cable_fem.voltage_source_study import (
    analyze_voltage_driven_case,
)
from scripts.run_getdp_voltage_source_study import (
    read_logged_elapsed_seconds,
)


def _pilot_case() -> GetdpCasePhasors:
    return GetdpCasePhasors(
        phase_voltage_gradients_v_per_m={
            "A": complex(
                0.006752036303994479,
                -0.0004464115938128977,
            ),
            "B": complex(
                -0.003247963696005524,
                -0.006219914285709156,
            ),
            "C": complex(
                -0.003247963696005524,
                0.005327091098083357,
            ),
        },
        screen_voltage_gradients_v_per_m={
            "A": 0.0j,
            "B": 0.0j,
            "C": 0.0j,
        },
        phase_currents_a={
            "A": complex(
                17.59269627478533,
                -12.67858668804932,
            ),
            "B": complex(
                -23.99184500896932,
                -12.4821188020491,
            ),
            "C": complex(
                6.39914873418399,
                25.16070549009841,
            ),
        },
        screen_currents_a={
            "A": 0.0j,
            "B": 0.0j,
            "C": 0.0j,
        },
        conductor_losses_w_per_m=0.3880092132794332,
        screen_losses_w_per_m=0.005248696849788913,
    )


def test_voltage_case_reconstructs_one_floating_star_voltage() -> None:
    metrics = analyze_voltage_driven_case(
        _pilot_case(),
        balanced_phase_voltages(1.0),
        length_m=150.0,
    )

    assert metrics.receiver_star_voltage_v == pytest.approx(
        complex(-0.01280544559917185, 0.06696173907193466)
    )
    assert metrics.receiver_star_spread_v < 1.0e-11
    assert metrics.kcl_residual_a == pytest.approx(0.0j, abs=2.0e-14)


def test_voltage_case_keeps_source_and_cable_ratios_distinct() -> None:
    metrics = analyze_voltage_driven_case(
        _pilot_case(),
        balanced_phase_voltages(1.0),
        length_m=150.0,
    )

    assert metrics.source_impedances_ohm["A"] == pytest.approx(
        complex(0.03741140698378295, 0.02696140257054097)
    )
    assert metrics.cable_impedances_ohm["A"] == pytest.approx(
        complex(0.03969585912458217, 0.02480152247170269)
    )
    assert metrics.source_impedances_ohm["C"] == pytest.approx(
        complex(0.02758153455065704, 0.02688709750895793)
    )
    assert metrics.cable_impedances_ohm["C"] == pytest.approx(
        complex(0.02520343903769124, 0.02577332776585033)
    )


def test_voltage_case_active_power_matches_joule_losses() -> None:
    metrics = analyze_voltage_driven_case(
        _pilot_case(),
        balanced_phase_voltages(1.0),
        length_m=150.0,
    )

    assert metrics.source_power_va.real == pytest.approx(
        metrics.joule_losses_w,
        rel=1.0e-12,
    )
    assert metrics.cable_power_va == pytest.approx(
        metrics.source_power_va,
        rel=1.0e-12,
    )
    assert metrics.positive_sequence_impedance_ohm == pytest.approx(
        complex(0.03197142757106537, 0.024572452366935977)
    )


def test_voltage_case_rejects_non_positive_length() -> None:
    with pytest.raises(ValueError, match="length"):
        analyze_voltage_driven_case(
            _pilot_case(),
            balanced_phase_voltages(1.0),
            length_m=0.0,
        )


def test_voltage_runner_recovers_solve_time_when_reusing_outputs(
    tmp_path,
) -> None:
    log_path = tmp_path / "getdp.log"
    log_path.write_text(
        "COMMAND: getdp\nEXIT_CODE: 0\nELAPSED_S: 4.070209\n",
        encoding="utf-8",
    )

    assert read_logged_elapsed_seconds(log_path) == pytest.approx(
        4.070209
    )
