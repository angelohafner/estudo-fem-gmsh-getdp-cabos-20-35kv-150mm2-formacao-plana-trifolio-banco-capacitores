# Project Context

Public repository:
`https://github.com/angelohafner/estudo-fem-gmsh-getdp-cabos-20-35kv-150mm2-formacao-plana-trifolio-banco-capacitores`

## Objective

Find the distributed impedance of a three-phase circuit made from three
20/35 kV aluminium single-core cables in flat and trefoil formations, with one
150 mm2 cable per phase and metallic screens grounded at both ends. Compare
the voltage drop over 150 m.

The user corrected the original conductor area from 1500 mm2 to 150 mm2.

## Cable Selection

The selected real cable is Prysmian Voltalene 20/35 kV aluminium, part
`46564537`.

Official source:

`https://latam.prysmian.com/sites/latam.prysmian.com/files/media/documents/MV_003_02_PT_Voltalene_XLPE_90.pdf`

The local copy is `docs/sources/prysmian_voltalene_20_35kv.pdf`.

Additional official reactance references:

- Prysmian Group Baltics, `Power Cables` (2022), local copy
  `docs/sources/prysmian_baltics_power_cables_2022.pdf`. The
  `AXQJ-TT Pure TSLI 12/20(24) kV 1 x 150/25 Al` row publishes
  `X = 0.20 ohm/km` for flat formation at 70 mm centre spacing and
  `X = 0.11 ohm/km` for trefoil at 50 Hz.
- Nexans Morocco medium-voltage technical catalogue, local copy
  `docs/sources/nexans_morocco_medium_voltage_catalogue.pdf`. It publishes
  `L = 0.05 + 0.46 log10(Dm/r) mH/km` for unarmoured single-core cables,
  with `Dm = 1.26D` in flat formation and `Dm = D` in trefoil.
- Nexans La Triveneta `ARG16H1R12 12/20(24) kV 1 x 150 mm2 Al` online
  product data publishes `X = 0.17/0.11 ohm/km` at 50 Hz for
  flat/trefoil. Its centre spacing and screen bonding are not specified.

## Modeling Decisions

### Native Gmsh/GetDP FEM

- Gmsh creates a conformal 2D mesh with conductor, XLPE, equivalent screen,
  sheath, air, and a circular outer boundary.
- The harmonic unknown is the axial magnetic vector potential `Az`.
- Phase current constraints use one longitudinal electric-field constant per
  conductor.
- Both-end screen bonding is represented by zero longitudinal voltage gradient
  in each screen.
- The 6 mm2 copper-wire screen is homogenized as a 0.5 mm annulus with
  conductance-preserving conductivity.
- Aluminium conductivity reproduces the catalogue DC resistance.
- The nominal air-domain radius is 1.0 m.
- Metal targets are 0.1 mm; insulation and sheath use 1.0 mm.
- GetDP 4.0.0-git-8850e98c solves the native `.geo`/`.pro` cases.

### Legacy SciPy FEM

- The earlier Gmsh/SciPy implementation remains available for an independent
  numerical comparison.

### ATP

- ATP/EMTP `CABLE PARAMETERS` provides an independent line-constant model.
- Three cores and three screens are solved as a full 6x6 system.
- Grounded screens are obtained directly and checked against Kron reduction.
- Homogeneous earth resistivity is assumed as 100 ohm.m.
- Cable-centre depth is assumed as 1.0 m.

## Verified Results

Native GetDP results at 60 Hz and 20 C:

- Flat: `Z1 = 0.210029 + j0.167002 ohm/km`.
- Trefoil: `Z1 = 0.208648 + j0.149824 ohm/km`.
- Nominal-to-fine mesh delta: `0.001092%` maximum.
- Radius 1.0 m to 1.5 m delta: `0.015006%` maximum.
- At 300 A, power factor 0 leading, and 150 m, the signed changes
  `Vsend - Vreceive` are `-13.012600 V` (flat) and `-11.673878 V`
  (trefoil). These values represent receiving-end rises of `13.012600 V`
  and `11.673878 V`.

The consolidated complete-matrix comparison uses trefoil as the percentage
reference:

- Flat `R1` is `0.662023%` higher.
- Flat `X1` is `11.464831%` higher.
- Flat `|Z1|` is `4.462682%` higher.
- Flat receiving-end voltage rise is `11.467667%` higher, but the absolute
  difference is only `1.338721 V`.
- Flat total conductor-plus-screen Joule losses are `55.943 W` or `0.662023%`
  higher at 300 A over 150 m.
- The maximum screen-current ratio is `3.690513%` in flat formation and
  `2.266045%` in trefoil.

The relative percentage between the two small voltage rises is visible, but
the absolute difference is only `1.338721 V`, or `0.003824919%` of 35 kV.
Therefore, trefoil is not imperative for this 150 m section on voltage
behavior alone, although it does materially change positive-sequence
reactance, screen currents, and phase-to-phase voltage-change balance.
Thermal, mechanical, ampacity, and installation checks remain outside this
magnetodynamic conclusion.

The Nexans analytical formula was evaluated with the exact FEM geometry at
60 Hz:

- Flat: `X_FEM = 0.167001534 ohm/km`,
  `X_analytical = 0.167519936 ohm/km`, difference `-0.309456%`.
- Trefoil: `X_FEM = 0.149824418 ohm/km`,
  `X_analytical = 0.150118805 ohm/km`, difference `-0.196103%`.

This independent agreement below 0.31% is the primary reactance validation.
The raw catalogue comparisons are secondary because the catalogue cable
construction, voltage class, diameter, screen, spacing, and bonding conditions
are not all identical to the FEM case.

For balanced 300 A phase currents, the phasor sum is numerically zero. A
Biot-Savart superposition confirms rapid far-field cancellation: near 0.5 m
from the bundle centre, the balanced field is about 16.75 microtesla for flat
and 11.77 microtesla for trefoil, versus about 120 microtesla for one isolated
300 A conductor at the same distance. Consequently, an identical adjacent
three-phase circuit tends to produce little magnetic interference in normal
balanced operation. This is a strong cancellation, not an exactly zero field;
close or long parallel runs, unbalance, harmonics, faults, and sensitive
auxiliary circuits require separate assessment.

The flat phase operational impedances for balanced excitation differ because
the geometry is not cyclically symmetric:

- A: `0.252525 + j0.170160 ohm/km`.
- B: `0.212688 + j0.148597 ohm/km`.
- C: `0.164874 + j0.182247 ohm/km`.

These are `Vphase/Iphase` values, not three positive-sequence impedances.
Positive-sequence impedance is the single quantity `Z1 = V1/I1`.

Independent 1 A basis excitations were subsequently added to recover the
complete phase matrix. At the nominal 1.0 m boundary, the flat diagonal terms
are:

- `ZAA = 0.268773 + j0.376195 ohm/km`.
- `ZBB = 0.276248 + j0.373895 ohm/km`.
- `ZCC = 0.268775 + j0.376201 ohm/km`.

The `ZAA` versus `ZCC` error is `0.001301%`, confirming that the two external
positions have equal self impedance within numerical precision. Matrix
reciprocity and balanced-voltage reconstruction also pass within `0.1%`.

The absolute phase-matrix elements are not domain-independent without an
explicit earth or reference return path. Their maximum nominal-to-1.5 m
change is `13.3864%` for the flat formation and `10.8053%` for trefoil.
The corresponding `Z1` changes are only `0.022162%` and `0.012486%`.
Therefore, use this full matrix as boundary-referenced evidence of symmetry;
do not use its `Z0` or common-mode terms for grounding studies.

A floating-Y circuit mode was then added directly to the GetDP formulation.
The receiving ends of A, B, and C share a floating star node. Two ideal current
sources impose only:

- `IA = 1 angle 0 deg A`.
- `IB = 1 angle -120 deg A`.

The sending end of C is connected to the source reference through a zero
voltage return branch. GetDP solves `IC`; the runner never sends a phase-C
current parameter. All six formation/domain cases returned
`IC = 1 angle 120 deg A`, with maximum KCL residual `3.331e-16 A`.

For the nominal cases, the area-averaged local longitudinal field satisfies
`Ez_average / I = 0.206007 ohm/km`. This is the internal resistive field.
The terminal gradient `G = -U` includes induced and mutual effects, so
operational impedance is calculated as `G/I`. The sequence-positive result is
the unique value `Z1 = G1/I1`, not three separate phase quantities.

A second floating-Y mode uses balanced voltage sources and leaves all phase
currents unconstrained. For a 150 m cable, the source branches impose the
per-unit-length gradients `Vk/150`. The source neutral is the voltage
reference, while the receiving star remains floating. The solved nominal flat
case is:

- `IA = 17.592696 - j12.678587 A`
  (`21.685237 angle -35.779286 deg A`).
- `IB = -23.991845 - j12.482119 A`
  (`27.044628 angle -152.513615 deg A`).
- `IC = 6.399149 + j25.160705 A`
  (`25.961707 angle 75.730442 deg A`).
- `VN = -0.012805 + j0.066962 V`.
- `I2/I1 = 12.884108%`; `I0` is numerically zero.
- Operating-point `V1/I1 = 0.213143 + j0.163816 ohm/km`.

The requested `Vsource,k/Ik` ratios in ohm/km are:

- A: `0.249409 + j0.179743`.
- B: `0.207870 + j0.132497`.
- C: `0.183877 + j0.179247`.

Because the receiving star is displaced, the cable-drop ratios
`(Vsource,k - VN)/Ik` are different:

- A: `0.264639 + j0.165343 ohm/km`.
- B: `0.212688 + j0.148597 ohm/km`.
- C: `0.168023 + j0.171822 ohm/km`.

These are operating-point terminal ratios, not three positive-sequence
impedances. The direct GetDP currents agree with the independent augmented
`Zabc` solution within `4.5e-11%`. The KCL residual is `8.882e-16 A`, and
the 58.988687 W source active power matches the 150 m conductor-plus-screen
Joule losses within `1.97e-11%`.

Earlier independent results at 60 Hz and 20 C:

- FEM: `Z1 = 0.210025 + j0.167187 ohm/km`.
- ATP: `Z1 = 0.209476 + j0.167431 ohm/km`.
- FEM maximum screen current: 3.69456% of phase current.
- FEM mesh sensitivity in `|Z1|`: 0.032700%.
- FEM outer-boundary sensitivity in `|Z1|`: 0.036366%.

At 60 Hz and 90 C, FEM gives:

- `Z1 = 0.267273 + j0.167282 ohm/km`.

## Commands

```powershell
python scripts/run_study.py
python scripts/run_getdp_comparison.py
python scripts/run_getdp_matrix_study.py
python scripts/run_getdp_formation_comparison.py
python scripts/build_word_report.py
python scripts/run_getdp_y_sequence_study.py
python scripts/run_getdp_voltage_source_study.py
python scripts/run_atp_study.py --config config/cable_system.yaml
python -m pytest -v
```

## Validation Status

- Catalogue values were checked in the official Prysmian PDF.
- Native Gmsh and GetDP cases solve successfully for both formations.
- Metal/cable mesh targets are checked from generated element edge lengths.
- Mesh and outer-domain sensitivity pass with wide margin.
- Exact phase-domain signed voltage change agrees with the balanced
  approximation for the purely capacitive operating point.
- Three independent basis excitations reconstruct the direct balanced
  voltages and `Z1` within numerical precision.
- Flat and trefoil matrix-symmetry checks pass with maximum error
  `0.001427%`.
- The consolidated 150 m comparison passes 13 checks for reciprocity,
  external-phase symmetry, trefoil uniformity, direct-versus-matrix `Z1`,
  section scaling, manufacturer-source availability, and FEM-versus-analytical
  reactance.
- A 17-page Microsoft Word report is generated reproducibly at
  `outputs/reports/flat_vs_trefoil_matrix_150m_report.docx`. Its 18 data
  tables have fixed Word geometry, its 12 figures are embedded inline, all
  accessibility checks pass, and every page was reviewed from the
  LibreOffice/Poppler render.
- Full-matrix domain sensitivity is documented as a return-path limitation.
- The floating-Y circuit solves phase C through the GetDP network equation;
  all KCL, sequence-content, angle, magnitude, and `Z1` checks pass.
- The voltage-driven floating-Y circuit solves all three phase currents; KCL,
  star-voltage, matrix-current, source-balance, and power checks all pass.
- Complex `Ez` maps and area-weighted conductor averages are exported for
  both nominal formations.
- FEM DC resistance matches 0.206 ohm/km.
- FEM current constraints, residual, loss balance, mesh sensitivity, and outer
  boundary sensitivity pass.
- ATP grounded-screen matrix matches the Kron reduction of its full 6x6 matrix.
- FEM and ATP positive-sequence results agree closely.

## Pending Engineering Refinements

- Replace assumed soil resistivity and burial depth with project data.
- Add soil and explicit return paths to the FEM for zero-sequence studies.
- Use screen wire count, diameter, and lay length if detailed manufacturer data
  becomes available.
- Replace the homogenized screen annulus with explicit wires if wire count,
  diameter, and lay length become available.
