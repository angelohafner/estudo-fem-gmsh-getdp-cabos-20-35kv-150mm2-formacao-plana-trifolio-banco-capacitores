# Flat Cable Impedance Study Design

## Objective

Build and execute a reproducible two-dimensional magnetodynamic finite-element
study at 60 Hz for a three-phase circuit using cables with 20/35 kV insulation
rating in flat formation. Each phase uses one 150 mm2 aluminium cable and every
metallic screen is solidly bonded to earth at both ends.

## Catalogue Decision

The selected commercial product is the Prysmian Voltalene 20/35 kV
aluminium single-core cable, part number 46564537, with a nominal conductor
cross-section of 150 mm2. Three identical physical cables form the sequence
`A B C`, one cable per phase.

Catalogue values for each 150 mm2 cable:

| Quantity | Value |
|---|---:|
| Rated voltage | 20/35 kV |
| Conductor material | Aluminium |
| Conductor class | Class 2, round compacted |
| Nominal conductor area | 150 mm2 |
| Nominal conductor diameter | 14.0 mm |
| Nominal XLPE insulation thickness | 8.8 mm |
| Diameter over insulation | 33.1 mm |
| Nominal overall diameter | 39.0 mm |
| Metallic screen | 6 mm2 bare copper wires |
| DC resistance at 20 degC | 0.206 ohm/km |
| Approximate cable mass | 1500 kg/km |

Source:

- Prysmian, *Cabo Voltalene - Qualidade e confianca para instalacoes de
  media tensao*, document `MV_003_02_PT_Voltalene_XLPE_90`.
- Official URL:
  https://latam.prysmian.com/sites/latam.prysmian.com/files/media/documents/MV_003_02_PT_Voltalene_XLPE_90.pdf

## Geometry

The three cable centres lie on the horizontal axis. Adjacent outer sheaths have
a 1.0 mm clearance, so the centre-to-centre pitch is 40.0 mm.

Each cable is represented by concentric regions:

1. Equivalent compacted aluminium conductor: radius 7.00 mm.
2. XLPE and semiconductive layers up to radius 16.55 mm.
3. Equivalent copper-screen annulus.
4. PVC outer sheath up to radius 19.50 mm.
5. Surrounding air domain.

The copper-wire screen is represented by a 0.5 mm thick continuous annulus at
the catalogue screen radius. Its conductivity is reduced so that its total
axial conductance equals that of the catalogue 6 mm2 copper-wire screen. This
keeps the screen resistance and induced-current coupling while avoiding an
impractically thin mesh.

The outer magnetic boundary is circular and sufficiently far from the cables.
The default radius is 1.0 m. A convergence check shall compare at least two
outer-domain radii.

## Electromagnetic Formulation

The phasor convention is `exp(j omega t)` and the unknown magnetic vector
potential is axial:

`A = A_z(x, y) e_z`.

For each conducting region:

`J_z = sigma (C_k - j omega A_z)`.

The harmonic weak form is:

`integral(nu grad(A_z) . grad(w)) dOmega
 + j omega integral(sigma A_z w) dOmega
 - sum_k C_k integral(Omega_k, sigma w) dOmega = 0`.

One scalar longitudinal electric-field constant `C_k` is used for each phase.
The imposed balanced RMS currents are:

- `I_A = 1 angle 0 deg A`
- `I_B = 1 angle -120 deg A`
- `I_C = 1 angle +120 deg A`

Unit phase current is sufficient because the model is linear. The current
constraints are:

`integral(Omega_phase, J_z) dOmega = I_phase`.

For every screen, solid bonding at both ends is represented by zero
longitudinal voltage gradient, `C_screen = 0`. Its induced current is obtained
from the solved current density.

The aluminium conductivity at 20 degC is calibrated so that the modelled
conductor reproduces the catalogue DC resistance of 0.206 ohm/km despite the
geometric compacted diameter being larger than the nominal metallic area.
The 90 degC case uses an aluminium temperature coefficient of 0.00403 /degC.

## Outputs

The executable study shall generate:

- Gmsh mesh in MSH format.
- Geometry plot with phases, dimensions, and cable sequence.
- Magnetic flux-density magnitude plot.
- Current-density magnitude plot.
- Phase voltage gradients and positive-sequence impedance.
- `R`, `X`, and `Z` in ohm/m and ohm/km at 20 degC and 90 degC.
- Induced current and Joule loss in every metallic screen.
- CSV and JSON result files.
- A Portuguese Markdown engineering report.

## Validation

The implementation shall verify:

1. The generated mesh contains every conductor and screen region.
2. The solved conductor current equals each imposed phase current.
3. The three phase currents sum to zero.
4. The 0 Hz resistance matches the catalogue value of `0.206 ohm/km` within
   numerical tolerance.
5. The 60 Hz resistance is not lower than the corresponding DC resistance.
6. Mesh and outer-domain sensitivity are reported.
7. All automated tests pass before final results are accepted.

## Scope Limits

- This is a two-dimensional, infinitely long, straight-cable model.
- Terminations, cross-bonding sections, earth-return impedance, armour, and
  helical lay are outside the model.
- The screen is an axial-conductance-equivalent annulus, not discrete helical
  wires.
- The result is a series impedance for the balanced positive-sequence operating
  condition. A full zero-sequence earth-return study requires a soil and return
  path model.
