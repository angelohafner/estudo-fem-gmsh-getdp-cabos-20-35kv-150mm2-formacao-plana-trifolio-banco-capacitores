// Flat ABC formation for three Prysmian Voltalene 20/35 kV 1x150 mm2 cables.
// All dimensions are in metres.

SetFactory("Built-in");

DefineConstant[
  hMetal = {0.10e-3, Min 0.05e-3, Max 0.50e-3,
    Name "Mesh/Conductor and screen size [m]"},
  hCable = {0.25e-3, Min 0.10e-3, Max 3.00e-3,
    Name "Mesh/Insulation and sheath size [m]"},
  hAirNear = {0.50e-3, Min 0.25e-3, Max 10.0e-3,
    Name "Mesh/Near-air size [m]"},
  hAirFar = {55.0e-3, Min 10.0e-3, Max 100.0e-3,
    Name "Mesh/Far-air size [m]"},
  outerRadius = {1.0, Min 0.25, Max 2.0,
    Name "Geometry/Outer-domain radius [m]"}
];

cablePitch = 40.0e-3;
xA = -cablePitch;
yA = 0.0;
xB = 0.0;
yB = 0.0;
xC = cablePitch;
yC = 0.0;

Include "cable_geometry_common.geo";
