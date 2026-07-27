# Cable Impedance Study: Gmsh/GetDP, SciPy FEM, and ATP

Repository:
`https://github.com/angelohafner/estudo-fem-gmsh-getdp-cabos-20-35kv-150mm2-formacao-plana-trifolio-banco-capacitores`

This project calculates the distributed impedance of three Prysmian Voltalene
20/35 kV aluminium single-core cables in flat and trefoil formations. Each
phase uses one 150 mm2 cable. The metallic screens are grounded at one end
only, with the remote end open for the screen-to-earth voltage assessment.

Three calculation paths are available:

- Native 2D magnetodynamic models in Gmsh/GetDP, including flat-versus-trefoil
  comparison, mesh convergence, domain sensitivity, and 150 m voltage drop.
- A 2D magnetodynamic finite-element model built with Gmsh and solved with
  sparse SciPy matrices.
- An ATP/EMTP `CABLE PARAMETERS` model solved as a full six-conductor system
  and post-processed for single-point screen bonding.

## Selected Cable

Prysmian Voltalene 20/35 kV aluminium cable, part `46564537`:

- Nominal conductor area: 150 mm2.
- Conductor diameter: 14.0 mm.
- Diameter over insulation: 33.1 mm.
- Overall diameter: 39.0 mm.
- Copper-wire screen area: 6 mm2.
- DC resistance at 20 C: 0.206 ohm/km.

The official catalogue is stored at
`docs/sources/prysmian_voltalene_20_35kv.pdf`. The selected row is on PDF page
7, and the screen construction is on page 3.

Additional official references used to validate reactance are:

- `docs/sources/prysmian_baltics_power_cables_2022.pdf`, with 50 Hz
  reactance and inductance for 1 x 150/25 mm2 aluminium cables in flat and
  trefoil formations.
- `docs/sources/nexans_morocco_medium_voltage_catalogue.pdf`, with the
  independent single-core cable formula
  `L = 0.05 + 0.46 log10(Dm/r) mH/km`.
- The Nexans La Triveneta online product data for the
  `ARG16H1R12 12/20(24) kV 1 x 150 mm2 Al`, which publishes flat and trefoil
  reactance at 50 Hz.

## Geometry

- Horizontal flat sequence: `A B C`.
- Equilateral trefoil with 40.0 mm centre spacing.
- One cable per phase.
- Adjacent cables separated by 1.0 mm between 39.0 mm outer sheaths.
- Adjacent centre spacing: 40.0 mm.
- Frequency: 60 Hz.
- Nominal electrical temperature: 90 C.
- Mesh targets: 0.10 mm in aluminium conductors and copper screens, 0.25 mm
  in insulation and sheath, and 0.50 mm in the near-cable air region.

## Run

Install the package and dependencies:

```powershell
python -m pip install -e ".[test]"
```

Run the FEM study:

```powershell
python scripts/run_study.py
```

Run the native Gmsh/GetDP flat-versus-trefoil comparison:

```powershell
python scripts/run_getdp_comparison.py
```

Extract the complete phase and sequence impedance matrices:

```powershell
python scripts/run_getdp_matrix_study.py
```

Run the consolidated 150 m complete-matrix and practical comparison:

```powershell
python scripts/run_getdp_formation_comparison.py
```

Build the Microsoft Word technical report from the validated CSV and figure
outputs:

```powershell
python scripts/build_word_report.py
```

Run the floating-Y circuit study with phase C solved by KCL:

```powershell
python scripts/run_getdp_y_sequence_study.py
```

Run the 150 m floating-Y study driven by balanced 1 V phase sources:

```powershell
python scripts/run_getdp_voltage_source_study.py
```

The official GetDP Windows snapshot used by the runner is stored under
`tools/getdp/runtime/`.

Run the independent ATP study:

```powershell
python scripts/run_atp_study.py --config config/cable_system.yaml
```

Run all automated tests:

```powershell
python -m pytest -v
```

## Main Results

For the nominal native GetDP cases at 60 Hz and 90 C, with conductor
resistivity corrected to operating temperature and screens grounded at one
end only:

| Formation | Z1 (ohm/km) |
|---|---:|
| Flat | 0.265023 + j0.167384 |
| Trefoil | 0.265035 + j0.150071 |

At 300 A, power factor 0 leading (an ideal purely capacitive bank), and
150 m, the signed changes `Vsend - Vreceive` are -13.040142 V (flat) and
-11.690800 V (trefoil). The negative signs represent receiving-end voltage
rise. Expressed positively, the rises are 13.040142 V and 11.690800 V, so the
flat formation adds only 1.349342 V, or 0.003855263% of 35 kV. Relative to
trefoil, the flat formation has 11.536% higher X1 and 2.916% higher |Z1|,
while R1 and conductor losses are practically unchanged. For this 150 m
section, trefoil is therefore not imperative on voltage-regulation grounds
alone; thermal, mechanical, ampacity, installation, and induced screen-voltage
limits remain separate design criteria.

With the screen grounded only at the sending end, the FEM imposes zero
longitudinal screen current and integrates the induced screen voltage to the
open end. The maximum FEM open-end screen-to-earth voltage is 4.582 V in the
flat formation and 2.936 V in trefoil. The ATP full 6x6 model gives 4.635 V
and 2.987 V, respectively; ATP remains within 1.77% of FEM across all three
screens and both formations. The profile from grounded end to open end is
stored in `outputs/figures/screen_voltage_to_ground_profile.png`.

The independent Nexans analytical formula gives:

| Formation | FEM X1 at 60 Hz (ohm/km) | Analytical X at 60 Hz (ohm/km) | FEM difference |
|---|---:|---:|---:|
| Flat | 0.167384 | 0.167520 | -0.081% |
| Trefoil | 0.150071 | 0.150119 | -0.032% |

The sub-0.09% agreement validates the GetDP reactance independently. Published
50 Hz values are 0.20/0.11 ohm/km in the Prysmian Baltics catalogue and
0.17/0.11 ohm/km on the Nexans La Triveneta product page for flat/trefoil.
These catalogue values are indicative rather than one-to-one validation
because their voltage class, cable diameter, screen, spacing, and bonding
conditions do not all match the modeled cable.

For a balanced 300 A circuit, `IA + IB + IC` is numerically zero and the
external magnetic fields cancel strongly away from the bundle. An identical
three-phase circuit installed beside it therefore tends to experience little
magnetic interference under normal balanced operation. The field is not
mathematically zero; close or long parallel circuits, unbalance, harmonics,
faults, and sensitive auxiliary wiring still require a project-specific
assessment.

The independent basis excitations confirm the expected flat-formation
symmetry. At the nominal 1.0 m boundary:

| Element | Value (ohm/km) |
|---|---:|
| ZAA | 0.264949 + j0.392219 |
| ZBB | 0.265183 + j0.392382 |
| ZCC | 0.264949 + j0.392214 |

The relative difference between `ZAA` and `ZCC` is 0.000900%. The complete
phase matrix is boundary-referenced: its elements change by as much as 13.82%
between the nominal and 1.5 m domains. Positive-sequence impedance changes by
only 0.0204% for the flat formation and remains the robust result of the model
without explicit earth return.

The floating-Y network imposes only `IA = 1 angle 0 deg A` and
`IB = 1 angle -120 deg A`. GetDP solves phase C as
`IC = 1 angle 120 deg A`, with a maximum KCL residual of
`3.331e-16 A`. The local area-averaged electric field gives
`Ez_average / I = 0.206007 ohm/km`, while the terminal gradient gives the
complete operational impedance including mutual and inductive effects.

The voltage-driven floating-Y case imposes balanced 1 V phase-to-neutral
sources over 150 m and solves all currents:

| Phase | Current (A) |
|---|---:|
| A | 21.685237 angle -35.779286 deg |
| B | 27.044628 angle -152.513615 deg |
| C | 25.961707 angle 75.730442 deg |

The receiving-star voltage is
`-0.012805 + j0.066962 V`. KCL closes to `8.882e-16 A`, and direct GetDP
currents agree with the independent `Zabc` augmented solve within
`4.5e-11%`. The flat untransposed geometry produces
`I2/I1 = 12.884108%` despite a purely positive-sequence source. The
operating-point ratio is
`V1/I1 = 0.213143 + j0.163816 ohm/km`.

## Outputs

FEM:

- `outputs/mesh/flat_cables.msh`
- `outputs/data/results_summary.csv`
- `outputs/data/phase_results.csv`
- `outputs/data/screen_results.csv`
- `outputs/data/sensitivity.csv`
- `outputs/data/validation.csv`
- `outputs/data/fem_study_results.json`
- `outputs/data/fem_atp_comparison.csv`
- `outputs/figures/geometry.png`
- `outputs/figures/magnetic_flux_density_20c.png`
- `outputs/figures/current_density_20c.png`
- `outputs/figures/impedance_summary.html`
- `outputs/reports/engineering_report.md`

Native Gmsh/GetDP comparison:

- `models/flat_formation.geo`
- `models/trefoil_formation.geo`
- `models/cable_geometry_common.geo`
- `models/cable_magnetodynamic.pro`
- `outputs/mesh/flat_formation.msh`
- `outputs/mesh/trefoil_formation.msh`
- `outputs/data/getdp_case_results.csv`
- `outputs/data/getdp_phase_operational_impedance.csv`
- `outputs/data/getdp_convergence.csv`
- `outputs/data/voltage_drop_comparison.csv`
- `outputs/reports/flat_vs_trefoil_report.md`
- `outputs/data/getdp_phase_impedance_matrix_flat.csv`
- `outputs/data/getdp_phase_impedance_matrix_trefoil.csv`
- `outputs/data/getdp_sequence_impedance_matrix_flat.csv`
- `outputs/data/getdp_sequence_impedance_matrix_trefoil.csv`
- `outputs/data/getdp_matrix_symmetry_validation.csv`
- `outputs/data/getdp_matrix_domain_sensitivity.csv`
- `outputs/data/getdp_basis_screen_currents.csv`
- `outputs/figures/getdp_rabc_heatmaps.png`
- `outputs/figures/getdp_xabc_heatmaps.png`
- `outputs/figures/getdp_zabc_magnitude_heatmaps.png`
- `outputs/figures/getdp_formation_practical_comparison.png`
- `outputs/reports/phase_impedance_matrix_report.md`
- `outputs/data/getdp_formation_matrix_comparison.csv`
- `outputs/data/getdp_formation_sequence_comparison.csv`
- `outputs/data/getdp_formation_practical_comparison.csv`
- `outputs/data/getdp_manufacturer_comparison.csv`
- `outputs/data/getdp_formation_comparison_validation.csv`
- `outputs/data/getdp_reactance_analytical_validation.csv`
- `outputs/data/getdp_reactance_catalogue_comparison.csv`
- `outputs/data/getdp_screen_voltage_profile.csv`
- `outputs/data/getdp_single_point_open_end_summary.csv`
- `outputs/data/single_point_open_end_summary.csv`
- `outputs/data/fem_atp_single_point_comparison.csv`
- `outputs/data/getdp_balanced_external_field_profile.csv`
- `outputs/figures/getdp_reactance_validation.png`
- `outputs/figures/getdp_balanced_external_field.png`
- `outputs/figures/screen_voltage_to_ground_profile.png`
- `outputs/reports/flat_vs_trefoil_matrix_150m_report.md`
- `outputs/reports/flat_vs_trefoil_matrix_150m_report.docx`
- `outputs/data/getdp_y_phase_currents.csv`
- `outputs/data/getdp_y_electric_field_summary.csv`
- `outputs/data/getdp_y_operational_impedances.csv`
- `outputs/data/getdp_y_sequence_results.csv`
- `outputs/data/getdp_y_validation.csv`
- `outputs/figures/getdp_y_electric_field_flat.png`
- `outputs/figures/getdp_y_electric_field_trefoil.png`
- `outputs/figures/getdp_y_resistance_heatmap.png`
- `outputs/figures/getdp_y_reactance_heatmap.png`
- `outputs/figures/getdp_y_impedance_magnitude_heatmap.png`
- `outputs/figures/getdp_y_z1_comparison.png`
- `outputs/reports/y_connected_positive_sequence_report.md`
- `outputs/data/getdp_voltage_source_phase_results.csv`
- `outputs/data/getdp_voltage_source_sequence_results.csv`
- `outputs/data/getdp_voltage_source_power_balance.csv`
- `outputs/data/getdp_voltage_source_validation.csv`
- `outputs/figures/getdp_voltage_source_currents.png`
- `outputs/reports/voltage_source_y_report.md`
- `outputs/getdp/voltage_source_y/flat_150m/`

ATP:

- `outputs/atp/flat_cables_20_35kv_150al_grounded_screens.dat`
- `outputs/atp/flat_cables_20_35kv_150al_grounded_screens.lis`
- `outputs/atp/flat_cables_20_35kv_150al_90c_full_6x6.dat`
- `outputs/atp/flat_cables_20_35kv_150al_90c_full_6x6.lis`
- `outputs/atp/flat_cables_20_35kv_150al_90c_grounded_screens.dat`
- `outputs/atp/flat_cables_20_35kv_150al_90c_grounded_screens.lis`
- `outputs/atp/trefoil_cables_20_35kv_150al_90c_full_6x6.dat`
- `outputs/atp/trefoil_cables_20_35kv_150al_90c_full_6x6.lis`
- `outputs/atp/trefoil_cables_20_35kv_150al_90c_grounded_screens.dat`
- `outputs/atp/trefoil_cables_20_35kv_150al_90c_grounded_screens.lis`
- `outputs/data/phase_impedance_matrix_grounded_screens.csv`
- `outputs/data/sequence_impedance_matrix_grounded_screens.csv`
- `outputs/data/atp_phase_impedance_matrix_single_end_flat.csv`
- `outputs/data/atp_phase_impedance_matrix_single_end_trefoil.csv`
- `outputs/data/atp_sequence_impedance_matrix_single_end_flat.csv`
- `outputs/data/atp_sequence_impedance_matrix_single_end_trefoil.csv`
- `outputs/data/atp_screen_voltage_profile.csv`
- `outputs/data/atp_single_point_open_end_summary.csv`
- `outputs/data/screen_currents_grounded_screens.csv`
- `outputs/data/study_results.json`
- `outputs/reports/flat_cable_impedance_report.md`

## Validation

The native runner checks three metal mesh targets (0.15, 0.10, and 0.075 mm)
and outer-domain radii of 0.75, 1.0, and 1.5 m. The nominal differences against
the finest/largest references are 0.001183% and 0.011102%, respectively.
It also checks the availability of all three official catalogue PDFs and
requires the FEM-to-analytical reactance difference to remain below 1% for
both formations.

The floating-Y runner checks KCL, the solved phase-C magnitude and angle,
zero- and negative-sequence current content, and agreement of `Z1` with the
direct balanced-current reference. Phase C is not set by the runner.

The voltage-source runner checks KCL, receiving-star consistency, balanced
source voltages, active-power balance, complete complex-power balance, and
agreement of every phase current with the augmented `Zabc` solution. No phase
current is imposed in this mode.

The SciPy FEM runner checks catalogue DC resistance, imposed-current recovery,
linear-system residual, loss-based resistance, mesh sensitivity, and outer
boundary sensitivity. The ATP runner checks the directly grounded matrix
against the Kron reduction of the full six-conductor matrix and exports the
single-point-bonding screen voltage profile for comparison with FEM.
