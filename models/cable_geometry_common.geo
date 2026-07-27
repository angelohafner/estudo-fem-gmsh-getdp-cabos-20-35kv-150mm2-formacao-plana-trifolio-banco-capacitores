// Shared conformal geometry and mesh fields.
// Required inputs: xA, yA, xB, yB, xC, yC, hMetal, hCable,
// hAirNear, hAirFar and outerRadius.

conductorRadius = 7.00e-3;
insulationRadius = 16.55e-3;
screenRadius = 17.05e-3;
sheathRadius = 19.50e-3;

// Cable A.
Point(1000) = {xA, yA, 0};
Point(1001) = {xA + conductorRadius, yA, 0};
Point(1002) = {xA, yA + conductorRadius, 0};
Point(1003) = {xA - conductorRadius, yA, 0};
Point(1004) = {xA, yA - conductorRadius, 0};
Circle(1101) = {1001, 1000, 1002};
Circle(1102) = {1002, 1000, 1003};
Circle(1103) = {1003, 1000, 1004};
Circle(1104) = {1004, 1000, 1001};
Curve Loop(1100) = {1101, 1102, 1103, 1104};

Point(1011) = {xA + insulationRadius, yA, 0};
Point(1012) = {xA, yA + insulationRadius, 0};
Point(1013) = {xA - insulationRadius, yA, 0};
Point(1014) = {xA, yA - insulationRadius, 0};
Circle(1111) = {1011, 1000, 1012};
Circle(1112) = {1012, 1000, 1013};
Circle(1113) = {1013, 1000, 1014};
Circle(1114) = {1014, 1000, 1011};
Curve Loop(1110) = {1111, 1112, 1113, 1114};

Point(1021) = {xA + screenRadius, yA, 0};
Point(1022) = {xA, yA + screenRadius, 0};
Point(1023) = {xA - screenRadius, yA, 0};
Point(1024) = {xA, yA - screenRadius, 0};
Circle(1121) = {1021, 1000, 1022};
Circle(1122) = {1022, 1000, 1023};
Circle(1123) = {1023, 1000, 1024};
Circle(1124) = {1024, 1000, 1021};
Curve Loop(1120) = {1121, 1122, 1123, 1124};

Point(1031) = {xA + sheathRadius, yA, 0};
Point(1032) = {xA, yA + sheathRadius, 0};
Point(1033) = {xA - sheathRadius, yA, 0};
Point(1034) = {xA, yA - sheathRadius, 0};
Circle(1131) = {1031, 1000, 1032};
Circle(1132) = {1032, 1000, 1033};
Circle(1133) = {1033, 1000, 1034};
Circle(1134) = {1034, 1000, 1031};
Curve Loop(1130) = {1131, 1132, 1133, 1134};

Plane Surface(201) = {1100};
Plane Surface(301) = {1110, 1100};
Plane Surface(401) = {1120, 1110};
Plane Surface(501) = {1130, 1120};

// Cable B.
Point(2000) = {xB, yB, 0};
Point(2001) = {xB + conductorRadius, yB, 0};
Point(2002) = {xB, yB + conductorRadius, 0};
Point(2003) = {xB - conductorRadius, yB, 0};
Point(2004) = {xB, yB - conductorRadius, 0};
Circle(2101) = {2001, 2000, 2002};
Circle(2102) = {2002, 2000, 2003};
Circle(2103) = {2003, 2000, 2004};
Circle(2104) = {2004, 2000, 2001};
Curve Loop(2100) = {2101, 2102, 2103, 2104};

Point(2011) = {xB + insulationRadius, yB, 0};
Point(2012) = {xB, yB + insulationRadius, 0};
Point(2013) = {xB - insulationRadius, yB, 0};
Point(2014) = {xB, yB - insulationRadius, 0};
Circle(2111) = {2011, 2000, 2012};
Circle(2112) = {2012, 2000, 2013};
Circle(2113) = {2013, 2000, 2014};
Circle(2114) = {2014, 2000, 2011};
Curve Loop(2110) = {2111, 2112, 2113, 2114};

Point(2021) = {xB + screenRadius, yB, 0};
Point(2022) = {xB, yB + screenRadius, 0};
Point(2023) = {xB - screenRadius, yB, 0};
Point(2024) = {xB, yB - screenRadius, 0};
Circle(2121) = {2021, 2000, 2022};
Circle(2122) = {2022, 2000, 2023};
Circle(2123) = {2023, 2000, 2024};
Circle(2124) = {2024, 2000, 2021};
Curve Loop(2120) = {2121, 2122, 2123, 2124};

Point(2031) = {xB + sheathRadius, yB, 0};
Point(2032) = {xB, yB + sheathRadius, 0};
Point(2033) = {xB - sheathRadius, yB, 0};
Point(2034) = {xB, yB - sheathRadius, 0};
Circle(2131) = {2031, 2000, 2032};
Circle(2132) = {2032, 2000, 2033};
Circle(2133) = {2033, 2000, 2034};
Circle(2134) = {2034, 2000, 2031};
Curve Loop(2130) = {2131, 2132, 2133, 2134};

Plane Surface(202) = {2100};
Plane Surface(302) = {2110, 2100};
Plane Surface(402) = {2120, 2110};
Plane Surface(502) = {2130, 2120};

// Cable C.
Point(3000) = {xC, yC, 0};
Point(3001) = {xC + conductorRadius, yC, 0};
Point(3002) = {xC, yC + conductorRadius, 0};
Point(3003) = {xC - conductorRadius, yC, 0};
Point(3004) = {xC, yC - conductorRadius, 0};
Circle(3101) = {3001, 3000, 3002};
Circle(3102) = {3002, 3000, 3003};
Circle(3103) = {3003, 3000, 3004};
Circle(3104) = {3004, 3000, 3001};
Curve Loop(3100) = {3101, 3102, 3103, 3104};

Point(3011) = {xC + insulationRadius, yC, 0};
Point(3012) = {xC, yC + insulationRadius, 0};
Point(3013) = {xC - insulationRadius, yC, 0};
Point(3014) = {xC, yC - insulationRadius, 0};
Circle(3111) = {3011, 3000, 3012};
Circle(3112) = {3012, 3000, 3013};
Circle(3113) = {3013, 3000, 3014};
Circle(3114) = {3014, 3000, 3011};
Curve Loop(3110) = {3111, 3112, 3113, 3114};

Point(3021) = {xC + screenRadius, yC, 0};
Point(3022) = {xC, yC + screenRadius, 0};
Point(3023) = {xC - screenRadius, yC, 0};
Point(3024) = {xC, yC - screenRadius, 0};
Circle(3121) = {3021, 3000, 3022};
Circle(3122) = {3022, 3000, 3023};
Circle(3123) = {3023, 3000, 3024};
Circle(3124) = {3024, 3000, 3021};
Curve Loop(3120) = {3121, 3122, 3123, 3124};

Point(3031) = {xC + sheathRadius, yC, 0};
Point(3032) = {xC, yC + sheathRadius, 0};
Point(3033) = {xC - sheathRadius, yC, 0};
Point(3034) = {xC, yC - sheathRadius, 0};
Circle(3131) = {3031, 3000, 3032};
Circle(3132) = {3032, 3000, 3033};
Circle(3133) = {3033, 3000, 3034};
Circle(3134) = {3034, 3000, 3031};
Curve Loop(3130) = {3131, 3132, 3133, 3134};

Plane Surface(203) = {3100};
Plane Surface(303) = {3110, 3100};
Plane Surface(403) = {3120, 3110};
Plane Surface(503) = {3130, 3120};

// Circular air domain with the cable outer surfaces as holes.
Point(9000) = {0, 0, 0};
Point(9001) = {outerRadius, 0, 0};
Point(9002) = {0, outerRadius, 0};
Point(9003) = {-outerRadius, 0, 0};
Point(9004) = {0, -outerRadius, 0};
Circle(9101) = {9001, 9000, 9002};
Circle(9102) = {9002, 9000, 9003};
Circle(9103) = {9003, 9000, 9004};
Circle(9104) = {9004, 9000, 9001};
Curve Loop(9100) = {9101, 9102, 9103, 9104};
Plane Surface(100) = {9100, 1130, 2130, 3130};

Physical Surface("air", 100) = {100};
Physical Surface("conductor_A", 201) = {201};
Physical Surface("conductor_B", 202) = {202};
Physical Surface("conductor_C", 203) = {203};
Physical Surface("insulation_A", 301) = {301};
Physical Surface("insulation_B", 302) = {302};
Physical Surface("insulation_C", 303) = {303};
Physical Surface("screen_A", 401) = {401};
Physical Surface("screen_B", 402) = {402};
Physical Surface("screen_C", 403) = {403};
Physical Surface("sheath_A", 501) = {501};
Physical Surface("sheath_B", 502) = {502};
Physical Surface("sheath_C", 503) = {503};
Physical Curve("far_boundary", 900) = {9101, 9102, 9103, 9104};

// Constant target sizes inside metallic and non-metallic cable regions.
Field[1] = MathEval;
Field[1].F = Sprintf("%g", hMetal);
Field[2] = Restrict;
Field[2].InField = 1;
Field[2].SurfacesList = {201, 202, 203, 401, 402, 403};

Field[3] = MathEval;
Field[3].F = Sprintf("%g", hCable);
Field[4] = Restrict;
Field[4].InField = 3;
Field[4].SurfacesList = {301, 302, 303, 501, 502, 503};

// Graded air field measured from the three outer cable boundaries.
Field[5] = Distance;
Field[5].CurvesList = {
  1131, 1132, 1133, 1134,
  2131, 2132, 2133, 2134,
  3131, 3132, 3133, 3134
};
Field[5].Sampling = 500;
Field[6] = Threshold;
Field[6].InField = 5;
Field[6].SizeMin = hAirNear;
Field[6].SizeMax = hAirFar;
Field[6].DistMin = 5.0e-3;
Field[6].DistMax = 300.0e-3;
Field[6].StopAtDistMax = 1;

Field[7] = Min;
Field[7].FieldsList = {2, 4, 6};
Background Field = 7;

Mesh.Algorithm = 6;
Mesh.MeshSizeFromPoints = 0;
Mesh.MeshSizeFromCurvature = 18;
Mesh.MeshSizeExtendFromBoundary = 0;
Mesh.MeshSizeMin = 0.75 * hMetal;
Mesh.MeshSizeMax = hAirFar;
Mesh.MinimumCirclePoints = 32;
Mesh.MshFileVersion = 4.1;
Mesh.Optimize = 1;
