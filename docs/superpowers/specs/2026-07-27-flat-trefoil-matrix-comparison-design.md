# Flat versus Trefoil Matrix Comparison Design

## Objective

Compare the complete reduced `3 x 3` phase impedance matrices of the same
Prysmian 20/35 kV 150 mm2 aluminium cable in flat and trefoil formations.
Report distributed values and the matrices for a 150 m section, then quantify
the practical effect at 35 kV, 300 A, and power factor 0 leading for an
ideal purely capacitive bank.

## Sources and Modeling Scope

The native Gmsh/GetDP matrix and direct balanced-current runners remain the
sources of numerical results. Both formations use 60 Hz, 20 degC, 40 mm centre
spacing, a 1.0 m nominal domain, 0.1 mm metal targets, 1.0 mm cable-layer
targets, and zero longitudinal screen voltage gradient.

Manufacturer comparisons are limited to the values present in the official
Prysmian catalogue: part number, voltage class, conductor material and area,
diameters, screen area, and 20 degC DC resistance. The catalogue is not a
source for mutual reactances or sequence matrices.

## Calculation

The comparison runner will:

1. Optionally execute the native matrix and direct comparison runners.
2. Read the nominal flat and trefoil `Zabc` matrices.
3. Transform each matrix to `Z012`.
4. Multiply each matrix by `0.15 km` for the 150 m values.
5. Calculate exact phase-domain signed voltage changes at 300 A and power
   factor 0 leading. Interpret negative `Vsend - Vreceive` as receiving-end
   voltage rise.
6. Calculate total balanced-current losses as
   `3 I^2 Re(Z1) length_km`.
7. Compare all practical quantities using trefoil as the percentage reference.

## Outputs

- Per-element matrix comparison CSV.
- Complete 150 m phase and sequence matrix CSV.
- Practical 150 m comparison CSV.
- Manufacturer comparison CSV.
- Magnitude heatmaps and a practical-comparison figure.
- Portuguese Markdown report referencing native mesh, magnetic-field, and
  current-density figures.

## Interpretation

The report must separate relative changes in impedance or cable drop from the
change relative to the 35 kV system voltage. Absolute `Zabc` and `Z0` values
remain identified as boundary-referenced because the FEM has no explicit soil
return. No thermal or ampacity conclusion is permitted.
