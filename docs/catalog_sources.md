# Catalog Sources

## Selected Cable

The selected cable is Prysmian Voltalene, aluminium, single-core, 20/35 kV,
150 mm2, part number `46564537`.

Source:

- Prysmian Group, `MV_003_02_PT_Voltalene_XLPE_90.pdf`,
  `https://latam.prysmian.com/sites/latam.prysmian.com/files/media/documents/MV_003_02_PT_Voltalene_XLPE_90.pdf`

Catalog values used in `config/cable_system.yaml`:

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

## Modeling Assumptions

- The FEM model represents the 6 mm2 screen as a 0.5 mm annulus whose
  conductivity preserves the catalogue axial copper conductance.
- The FEM aluminium conductivity reproduces the catalogue DC resistance and
  uses a 0.00403 /degC temperature coefficient.
- The 6 mm2 copper-wire screen is represented in ATP as a continuous annulus
  with the same axial copper area.
- The aluminium resistivity in ATP is calibrated so the compact circular
  conductor reproduces the catalog DC resistance.
- The ATP study assumes 1.0 m burial depth and 100 ohm.m homogeneous earth
  resistivity because these values were not provided in the request.
