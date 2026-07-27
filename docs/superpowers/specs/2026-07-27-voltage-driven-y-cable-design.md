# Voltage-Driven Floating-Y Cable Study Design

## Objective

Extend the existing 2D magnetodynamic Gmsh/GetDP cable model with a
voltage-driven circuit mode. Three balanced 1 V RMS phase-to-neutral sources
feed the 150 m flat cable section, whose receiving ends are connected to a
floating star point. The solver must calculate all three phase currents.

## Electrical Configuration

- Source voltages use the `exp(j omega t)` convention:
  - `VA = 1 angle 0 deg V`
  - `VB = 1 angle -120 deg V`
  - `VC = 1 angle +120 deg V`
- The source neutral is the voltage reference.
- The receiving star point is floating and has no connection to source neutral,
  ground, or screens.
- Screen longitudinal voltage gradients remain zero, representing solid
  bonding and grounding at both ends.
- The 2D circuit operates with voltage gradients, so each imposed source is
  divided by the 150 m cable length.

## Model Architecture

Keep the existing direct-current and current-driven floating-Y modes. Add
`VoltageSourceMode`, three source-voltage parameters, and `CableLength` to
`models/cable_magnetodynamic.pro`. In voltage mode, no phase current is
constrained. The existing circuit branches from the reference node to the
three phase nodes become voltage sources; all three phase conductors connect
those nodes to the common floating receiving node.

The Python domain layer will independently solve

`Vsource = length * Zabc * I + Vneutral * [1, 1, 1]^T`

subject to `IA + IB + IC = 0`. This augmented solve provides an independent
reference for the direct GetDP circuit solution.

## Outputs

The study will report:

- source voltages, solved phase currents, and receiving-star voltage;
- effective cable voltage drops;
- source ratios `Vsource,k / Ik`;
- cable ratios `(Vsource,k - Vneutral) / Ik`;
- zero-, positive-, and negative-sequence currents;
- operating-point sequence ratio `V1 / I1`;
- KCL, matrix agreement, source-voltage, neutral-consistency, and active-power
  validation.

CSV files, a Portuguese Markdown report, and a current-phasor figure will be
written under `outputs/`.

## Validation

- GetDP currents must agree with the augmented `Zabc` solution.
- KCL residual must be below `1e-6 A`.
- The three inferred receiving-star voltages must agree.
- Source active power must match conductor plus screen Joule losses.
- Existing current-driven tests and studies must remain valid.

