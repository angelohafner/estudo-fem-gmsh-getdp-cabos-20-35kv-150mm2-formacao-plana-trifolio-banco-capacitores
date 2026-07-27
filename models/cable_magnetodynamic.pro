// Frequency-domain 2D a-v formulation for three massive phase conductors
// and three equivalent metallic screens.
//
// Phasor convention: exp(j omega t), RMS values.
// The phase currents are imposed. By default, screen longitudinal voltage
// gradients are zero, representing solid bonding at both ends. When
// ScreenOpenMode is enabled, screen currents are imposed as zero so the
// longitudinal screen voltage gradients can represent single-end bonding.

DefineConstant[
  Freq = {60.0, Name "Study/Frequency [Hz]"},
  Temperature = {20.0, Name "Study/Conductor temperature [degC]"},
  YCircuitMode = {0, Choices{0, 1},
    Name "Study/Floating Y circuit mode"},
  VoltageSourceMode = {0, Choices{0, 1},
    Name "Study/Floating Y voltage-source mode"},
  ScreenOpenMode = {0, Choices{0, 1},
    Name "Study/Open screens for single-end bonding"},
  CableLength = {150.0, Min 1.0,
    Name "Study/Cable length [m]"},
  VAReal = {1.0, Name "Study/Source voltage A real [V RMS]"},
  VAImag = {0.0, Name "Study/Source voltage A imag [V RMS]"},
  VBReal = {-0.5, Name "Study/Source voltage B real [V RMS]"},
  VBImag = {-0.8660254037844386,
    Name "Study/Source voltage B imag [V RMS]"},
  VCReal = {-0.5, Name "Study/Source voltage C real [V RMS]"},
  VCImag = {0.8660254037844386,
    Name "Study/Source voltage C imag [V RMS]"},
  IAReal = {1.0, Name "Study/Phase current A real [A RMS]"},
  IAImag = {0.0, Name "Study/Phase current A imag [A RMS]"},
  IBReal = {-0.5, Name "Study/Phase current B real [A RMS]"},
  IBImag = {-0.8660254037844386,
    Name "Study/Phase current B imag [A RMS]"},
  ICReal = {-0.5, Name "Study/Phase current C real [A RMS]"},
  ICImag = {0.8660254037844386,
    Name "Study/Phase current C imag [A RMS]"},
  outputPath = {"outputs/getdp/", Name "Study/Output path"}
];

Group {
  Air = Region[100];
  ConductorA = Region[201];
  ConductorB = Region[202];
  ConductorC = Region[203];
  InsulationA = Region[301];
  InsulationB = Region[302];
  InsulationC = Region[303];
  ScreenA = Region[401];
  ScreenB = Region[402];
  ScreenC = Region[403];
  SheathA = Region[501];
  SheathB = Region[502];
  SheathC = Region[503];
  FarBoundary = Region[900];

  CurrentSourceA = Region[601];
  CurrentSourceB = Region[602];
  ReturnC = Region[603];
  CircuitElements = Region[{
    CurrentSourceA, CurrentSourceB, ReturnC
  }];

  Conductors = Region[{ConductorA, ConductorB, ConductorC}];
  Screens = Region[{ScreenA, ScreenB, ScreenC}];
  Vol_C_Mag = Region[{Conductors, Screens}];
  Vol_Mag = Region[{
    Air,
    ConductorA, ConductorB, ConductorC,
    InsulationA, InsulationB, InsulationC,
    ScreenA, ScreenB, ScreenC,
    SheathA, SheathB, SheathC
  }];
}

Function {
  mu0 = 4.0e-7 * Pi;
  nu0 = 1.0 / mu0;
  nu[Vol_Mag] = nu0;

  conductorRadius = 7.00e-3;
  conductorGeometricArea = Pi * conductorRadius^2;
  catalogueResistance20 = 0.206e-3;
  alphaAl = 0.00403;
  resistanceTemperatureFactor =
    1.0 + alphaAl * (Temperature - 20.0);
  sigmaAl = 1.0 /
    (catalogueResistance20 * conductorGeometricArea *
     resistanceTemperatureFactor);

  screenInnerRadius = 16.55e-3;
  screenOuterRadius = 17.05e-3;
  screenModelArea =
    Pi * (screenOuterRadius^2 - screenInnerRadius^2);
  screenCopperArea = 6.0e-6;
  sigmaCu20 = 58.0e6;
  alphaCu = 0.00393;
  sigmaCu = sigmaCu20 /
    (1.0 + alphaCu * (Temperature - 20.0));
  sigmaScreen = sigmaCu * screenCopperArea / screenModelArea;

  sigma[Conductors] = sigmaAl;
  sigma[Screens] = sigmaScreen;
}

Constraint {
  { Name MagneticVectorPotential_2D;
    Case {
      { Region FarBoundary; Value 0.0; }
    }
  }

  { Name Current_2D;
    Case {
      If(!YCircuitMode && !VoltageSourceMode)
        { Region ConductorA; Value Complex[IAReal, IAImag]; }
        { Region ConductorB; Value Complex[IBReal, IBImag]; }
        { Region ConductorC; Value Complex[ICReal, ICImag]; }
      EndIf
      If(ScreenOpenMode)
        { Region ScreenA; Value 0.0; }
        { Region ScreenB; Value 0.0; }
        { Region ScreenC; Value 0.0; }
      EndIf
    }
  }

  { Name Voltage_2D;
    Case {
      If(!ScreenOpenMode)
        { Region ScreenA; Value 0.0; }
        { Region ScreenB; Value 0.0; }
        { Region ScreenC; Value 0.0; }
      EndIf
    }
  }

  { Name CircuitCurrent;
    Case {
      If(YCircuitMode)
        { Region CurrentSourceA; Value Complex[IAReal, IAImag]; }
        { Region CurrentSourceB; Value Complex[IBReal, IBImag]; }
      EndIf
    }
  }

  { Name CircuitVoltage;
    Case {
      If(YCircuitMode)
        { Region ReturnC; Value 0.0; }
      ElseIf(VoltageSourceMode)
        { Region CurrentSourceA;
          Value Complex[VAReal / CableLength, VAImag / CableLength]; }
        { Region CurrentSourceB;
          Value Complex[VBReal / CableLength, VBImag / CableLength]; }
        { Region ReturnC;
          Value Complex[VCReal / CableLength, VCImag / CableLength]; }
      EndIf
    }
  }

  { Name YCircuit; Type Network;
    Case YConnection {
      { Region CurrentSourceA; Branch {0, 1}; }
      { Region CurrentSourceB; Branch {0, 2}; }
      { Region ReturnC; Branch {0, 3}; }
      { Region ConductorA; Branch {1, 4}; }
      { Region ConductorB; Branch {2, 4}; }
      { Region ConductorC; Branch {3, 4}; }
    }
  }
}

Group {
  Dom_Mag = Region[Vol_Mag];
}

FunctionSpace {
  { Name Hcurl_a_2D; Type Form1P;
    BasisFunction {
      { Name s_n; NameOfCoef a_n; Function BF_PerpendicularEdge;
        Support Dom_Mag; Entity NodesOf[All]; }
    }
    Constraint {
      { NameOfCoef a_n; EntityType NodesOf;
        NameOfConstraint MagneticVectorPotential_2D; }
    }
  }

  { Name Hregion_u_2D; Type Form1P;
    BasisFunction {
      { Name sr; NameOfCoef ur; Function BF_RegionZ;
        Support Vol_C_Mag; Entity Vol_C_Mag; }
    }
    GlobalQuantity {
      { Name U; Type AliasOf; NameOfCoef ur; }
      { Name I; Type AssociatedWith; NameOfCoef ur; }
    }
    Constraint {
      { NameOfCoef U; EntityType Region;
        NameOfConstraint Voltage_2D; }
      { NameOfCoef I; EntityType Region;
        NameOfConstraint Current_2D; }
    }
  }

  { Name Hregion_i_Cir; Type Scalar;
    BasisFunction {
      { Name sr; NameOfCoef ir; Function BF_Region;
        Support CircuitElements; Entity CircuitElements; }
    }
    GlobalQuantity {
      { Name Current; Type AliasOf; NameOfCoef ir; }
      { Name Voltage; Type AssociatedWith; NameOfCoef ir; }
    }
    Constraint {
      { NameOfCoef Voltage; EntityType Region;
        NameOfConstraint CircuitVoltage; }
      { NameOfCoef Current; EntityType Region;
        NameOfConstraint CircuitCurrent; }
    }
  }
}

Jacobian {
  { Name JacVol;
    Case {
      { Region All; Jacobian Vol; }
    }
  }
}

Integration {
  { Name Int;
    Case {
      { Type Gauss;
        Case {
          { GeoElement Triangle; NumberOfPoints 3; }
        }
      }
    }
  }
}

Formulation {
  { Name CableMagnetodynamicFormulation; Type FemEquation;
    Quantity {
      { Name a; Type Local; NameOfSpace Hcurl_a_2D; }
      { Name ur; Type Local; NameOfSpace Hregion_u_2D; }
      { Name I; Type Global; NameOfSpace Hregion_u_2D[I]; }
      { Name U; Type Global; NameOfSpace Hregion_u_2D[U]; }
      If(YCircuitMode || VoltageSourceMode)
        { Name Iz; Type Global; NameOfSpace Hregion_i_Cir[Current]; }
        { Name Uz; Type Global; NameOfSpace Hregion_i_Cir[Voltage]; }
      EndIf
    }
    Equation {
      Integral { [nu[] * Dof{d a}, {d a}];
        In Vol_Mag; Jacobian JacVol; Integration Int; }

      Integral { DtDof[sigma[] * Dof{a}, {a}];
        In Vol_C_Mag; Jacobian JacVol; Integration Int; }
      Integral { [sigma[] * Dof{ur}, {a}];
        In Vol_C_Mag; Jacobian JacVol; Integration Int; }

      Integral { DtDof[sigma[] * Dof{a}, {ur}];
        In Vol_C_Mag; Jacobian JacVol; Integration Int; }
      Integral { [sigma[] * Dof{ur}, {ur}];
        In Vol_C_Mag; Jacobian JacVol; Integration Int; }
      GlobalTerm { [Dof{I}, {U}]; In Vol_C_Mag; }

      If(YCircuitMode || VoltageSourceMode)
        GlobalTerm { [0.0 * Dof{Iz}, {Iz}]; In CircuitElements; }
        GlobalEquation {
          Type Network; NameOfConstraint YCircuit;
          { Node {I}; Loop {U}; Equation {I}; In Conductors; }
          { Node {Iz}; Loop {Uz}; Equation {Uz};
            In CircuitElements; }
        }
      EndIf
    }
  }
}

Resolution {
  { Name CableMagnetodynamic;
    System {
      { Name SystemA; NameOfFormulation CableMagnetodynamicFormulation;
        Type Complex; Frequency Freq; }
    }
    Operation {
      Generate[SystemA];
      Solve[SystemA];
      SaveSolution[SystemA];
    }
  }
}

PostProcessing {
  { Name CableFields;
    NameOfFormulation CableMagnetodynamicFormulation;
    Quantity {
      { Name az;
        Value {
          Term { [CompZ[{a}]]; In Vol_Mag; Jacobian JacVol; }
        }
      }
      { Name b;
        Value {
          Term { [{d a}]; In Vol_Mag; Jacobian JacVol; }
        }
      }
      { Name j;
        Value {
          Term { [-sigma[] * (Dt[{a}] + {ur})];
            In Vol_C_Mag; Jacobian JacVol; }
        }
      }
      { Name electricField;
        Value {
          Term { [-(Dt[{a}] + {ur})];
            In Vol_C_Mag; Jacobian JacVol; }
        }
      }
      { Name voltageGradient;
        Value {
          Term { [-{U}]; In Vol_C_Mag; }
        }
      }
      { Name current;
        Value {
          Term { [{I}]; In Vol_C_Mag; }
        }
      }
      { Name jouleLosses;
        Value {
          Integral {
            [sigma[] * SquNorm[Dt[{a}] + {ur}]];
            In Vol_C_Mag; Jacobian JacVol; Integration Int;
          }
        }
      }
    }
  }
}

PostOperation {
  { Name CableScalars; NameOfPostProcessing CableFields;
    Operation {
      CreateDir[outputPath];
      Print[voltageGradient, OnRegion ConductorA, Format Table,
        File StrCat[outputPath, "voltage_A.txt"]];
      Print[voltageGradient, OnRegion ConductorB, Format Table,
        File StrCat[outputPath, "voltage_B.txt"]];
      Print[voltageGradient, OnRegion ConductorC, Format Table,
        File StrCat[outputPath, "voltage_C.txt"]];
      Print[voltageGradient, OnRegion ScreenA, Format Table,
        File StrCat[outputPath, "voltage_screen_A.txt"]];
      Print[voltageGradient, OnRegion ScreenB, Format Table,
        File StrCat[outputPath, "voltage_screen_B.txt"]];
      Print[voltageGradient, OnRegion ScreenC, Format Table,
        File StrCat[outputPath, "voltage_screen_C.txt"]];

      Print[current, OnRegion ConductorA, Format Table,
        File StrCat[outputPath, "current_A.txt"]];
      Print[current, OnRegion ConductorB, Format Table,
        File StrCat[outputPath, "current_B.txt"]];
      Print[current, OnRegion ConductorC, Format Table,
        File StrCat[outputPath, "current_C.txt"]];
      Print[current, OnRegion ScreenA, Format Table,
        File StrCat[outputPath, "current_screen_A.txt"]];
      Print[current, OnRegion ScreenB, Format Table,
        File StrCat[outputPath, "current_screen_B.txt"]];
      Print[current, OnRegion ScreenC, Format Table,
        File StrCat[outputPath, "current_screen_C.txt"]];

      Print[jouleLosses[Conductors], OnGlobal, Format Table,
        File StrCat[outputPath, "losses_conductors.txt"]];
      Print[jouleLosses[Screens], OnGlobal, Format Table,
        File StrCat[outputPath, "losses_screens.txt"]];
    }
  }

  { Name CableResults; NameOfPostProcessing CableFields;
    Operation {
      CreateDir[outputPath];
      Print[az, OnElementsOf Vol_Mag,
        File StrCat[outputPath, "az.pos"]];
      Print[b, OnElementsOf Vol_Mag,
        File StrCat[outputPath, "b.pos"]];
      Print[j, OnElementsOf Vol_C_Mag,
        File StrCat[outputPath, "j.pos"]];
      Print[electricField, OnElementsOf Conductors,
        File StrCat[outputPath, "e.pos"]];

      Print[voltageGradient, OnRegion ConductorA, Format Table,
        File StrCat[outputPath, "voltage_A.txt"]];
      Print[voltageGradient, OnRegion ConductorB, Format Table,
        File StrCat[outputPath, "voltage_B.txt"]];
      Print[voltageGradient, OnRegion ConductorC, Format Table,
        File StrCat[outputPath, "voltage_C.txt"]];
      Print[voltageGradient, OnRegion ScreenA, Format Table,
        File StrCat[outputPath, "voltage_screen_A.txt"]];
      Print[voltageGradient, OnRegion ScreenB, Format Table,
        File StrCat[outputPath, "voltage_screen_B.txt"]];
      Print[voltageGradient, OnRegion ScreenC, Format Table,
        File StrCat[outputPath, "voltage_screen_C.txt"]];

      Print[current, OnRegion ConductorA, Format Table,
        File StrCat[outputPath, "current_A.txt"]];
      Print[current, OnRegion ConductorB, Format Table,
        File StrCat[outputPath, "current_B.txt"]];
      Print[current, OnRegion ConductorC, Format Table,
        File StrCat[outputPath, "current_C.txt"]];
      Print[current, OnRegion ScreenA, Format Table,
        File StrCat[outputPath, "current_screen_A.txt"]];
      Print[current, OnRegion ScreenB, Format Table,
        File StrCat[outputPath, "current_screen_B.txt"]];
      Print[current, OnRegion ScreenC, Format Table,
        File StrCat[outputPath, "current_screen_C.txt"]];

      Print[jouleLosses[Conductors], OnGlobal, Format Table,
        File StrCat[outputPath, "losses_conductors.txt"]];
      Print[jouleLosses[Screens], OnGlobal, Format Table,
        File StrCat[outputPath, "losses_screens.txt"]];
    }
  }
}
