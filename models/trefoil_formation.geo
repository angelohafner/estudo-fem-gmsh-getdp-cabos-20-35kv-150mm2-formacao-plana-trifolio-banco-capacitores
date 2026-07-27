// Trefoil ABC formation for three Prysmian Voltalene 20/35 kV 1x150 mm2 cables.
// All dimensions are in metres.

SetFactory("Built-in");

DefineConstant[
  hMetal = {0.10e-3, Min 0.05e-3, Max 0.50e-3,
    Name "Mesh/Conductor and screen size [m]"},
  hCable = {1.00e-3, Min 0.25e-3, Max 3.00e-3,
    Name "Mesh/Insulation and sheath size [m]"},
  hAirNear = {2.00e-3, Min 0.50e-3, Max 10.0e-3,
    Name "Mesh/Near-air size [m]"},
  hAirFar = {55.0e-3, Min 10.0e-3, Max 100.0e-3,
    Name "Mesh/Far-air size [m]"},
  outerRadius = {1.0, Min 0.25, Max 2.0,
    Name "Geometry/Outer-domain radius [m]"}
];

cablePitch = 40.0e-3;
triangleHeight = Sqrt(3.0) * cablePitch / 2.0;
xA = -cablePitch / 2.0;
yA = -triangleHeight / 3.0;
xB = cablePitch / 2.0;
yB = -triangleHeight / 3.0;
xC = 0.0;
yC = 2.0 * triangleHeight / 3.0;

Include "cable_geometry_common.geo";
