from __future__ import annotations

from math import pi
from typing import Mapping

import numpy as np
from numpy.typing import NDArray
from scipy.sparse import bmat, coo_matrix, csr_matrix, diags
from scipy.sparse.linalg import spsolve

from cable_fem.fem import HarmonicSolution, PHASES
from cable_fem.materials import MU_0_H_PER_M, region_conductivity_s_per_m
from cable_fem.mesh import MeshData
from cable_fem.models import SystemSpec


def _validate_phase_currents(
    phase_currents_a: Mapping[str, complex],
) -> NDArray[np.complex128]:
    if set(phase_currents_a) != set(PHASES):
        raise ValueError("phase currents must contain exactly A, B, and C")
    currents = np.asarray(
        [phase_currents_a[phase] for phase in PHASES],
        dtype=np.complex128,
    )
    if not np.isfinite(currents).all():
        raise ValueError("phase currents must be finite")
    return currents


def _region_phase(region_name: str) -> str:
    phase = region_name.rsplit("_", maxsplit=1)[-1]
    if phase not in PHASES:
        raise ValueError(f"cannot identify phase from region {region_name}")
    return phase


def _prepare_element_geometry(
    mesh: MeshData,
) -> tuple[
    NDArray[np.float64],
    NDArray[np.float64],
    dict[str, float],
]:
    triangle_count = mesh.triangles.shape[0]
    element_areas = np.zeros(triangle_count, dtype=np.float64)
    element_gradients = np.zeros((triangle_count, 3, 2), dtype=np.float64)
    region_mesh_areas: dict[str, float] = {}

    for element_index, node_indices in enumerate(mesh.triangles):
        points = mesh.nodes_xy[node_indices]
        x_1, y_1 = points[0]
        x_2, y_2 = points[1]
        x_3, y_3 = points[2]
        signed_double_area = (
            (x_2 - x_1) * (y_3 - y_1)
            - (x_3 - x_1) * (y_2 - y_1)
        )
        area = abs(signed_double_area) / 2.0
        if area <= 0.0:
            raise ValueError(f"triangle {element_index} has zero area")

        gradients = np.asarray(
            [
                [y_2 - y_3, x_3 - x_2],
                [y_3 - y_1, x_1 - x_3],
                [y_1 - y_2, x_2 - x_1],
            ],
            dtype=np.float64,
        ) / signed_double_area
        region_name = str(mesh.triangle_region_names[element_index])

        element_areas[element_index] = area
        element_gradients[element_index] = gradients
        region_mesh_areas[region_name] = (
            region_mesh_areas.get(region_name, 0.0) + area
        )

    return element_areas, element_gradients, region_mesh_areas


def _area_corrected_conductivity(
    region_name: str,
    system: SystemSpec,
    temperature_deg_c: float,
    region_mesh_area_m2: float,
) -> float:
    conductivity = region_conductivity_s_per_m(
        region_name,
        system,
        temperature_deg_c,
    )
    if region_name.startswith("conductor_"):
        return conductivity * (
            system.cable.conductor_geometric_area_m2 / region_mesh_area_m2
        )
    if region_name.startswith("screen_"):
        inner_radius = system.cable.insulation_outer_radius_m
        outer_radius = inner_radius + system.screen_model_thickness_m
        model_area = pi * (outer_radius**2 - inner_radius**2)
        return conductivity * model_area / region_mesh_area_m2
    return conductivity


def solve_magnetodynamic_case(
    mesh: MeshData,
    system: SystemSpec,
    *,
    frequency_hz: float,
    temperature_deg_c: float,
    phase_currents_a: Mapping[str, complex],
) -> HarmonicSolution:
    system.validate()
    if frequency_hz < 0.0:
        raise ValueError("frequency cannot be negative")
    imposed_currents = _validate_phase_currents(phase_currents_a)

    node_count = mesh.nodes_xy.shape[0]
    triangle_count = mesh.triangles.shape[0]
    if triangle_count != len(mesh.triangle_region_names):
        raise ValueError("triangle regions and connectivity have different lengths")

    omega = 2.0 * pi * frequency_hz
    reluctivity = 1.0 / MU_0_H_PER_M
    phase_index = {phase: index for index, phase in enumerate(PHASES)}
    (
        element_areas,
        element_gradients,
        region_mesh_areas,
    ) = _prepare_element_geometry(mesh)

    row_indices: list[int] = []
    column_indices: list[int] = []
    matrix_values: list[complex] = []
    phase_coupling = np.zeros((node_count, 3), dtype=np.float64)
    phase_conductance = np.zeros(3, dtype=np.float64)
    element_conductivity = np.zeros(triangle_count, dtype=np.float64)
    mass_template = np.asarray(
        [
            [2.0, 1.0, 1.0],
            [1.0, 2.0, 1.0],
            [1.0, 1.0, 2.0],
        ],
        dtype=np.float64,
    )

    for element_index, node_indices in enumerate(mesh.triangles):
        area = element_areas[element_index]
        gradients = element_gradients[element_index]
        region_name = str(mesh.triangle_region_names[element_index])
        conductivity = _area_corrected_conductivity(
            region_name,
            system,
            temperature_deg_c,
            region_mesh_areas[region_name],
        )

        stiffness = reluctivity * area * (gradients @ gradients.T)
        mass = conductivity * area * mass_template / 12.0
        local_matrix = stiffness.astype(np.complex128) + 1j * omega * mass

        for local_row, global_row in enumerate(node_indices):
            for local_column, global_column in enumerate(node_indices):
                row_indices.append(int(global_row))
                column_indices.append(int(global_column))
                matrix_values.append(local_matrix[local_row, local_column])

        if region_name.startswith("conductor_"):
            phase = _region_phase(region_name)
            index = phase_index[phase]
            coupling_value = conductivity * area / 3.0
            phase_coupling[node_indices, index] = (
                phase_coupling[node_indices, index] + coupling_value
            )
            phase_conductance[index] = (
                phase_conductance[index] + conductivity * area
            )

        element_conductivity[element_index] = conductivity

    field_matrix = coo_matrix(
        (
            np.asarray(matrix_values, dtype=np.complex128),
            (
                np.asarray(row_indices, dtype=np.int64),
                np.asarray(column_indices, dtype=np.int64),
            ),
        ),
        shape=(node_count, node_count),
    ).tocsr()

    boundary_nodes = np.unique(mesh.boundary_node_indices)
    free_mask = np.ones(node_count, dtype=bool)
    free_mask[boundary_nodes] = False
    free_nodes = np.flatnonzero(free_mask)
    if len(free_nodes) == 0:
        raise ValueError("mesh has no free magnetic-potential nodes")

    reduced_field_matrix = field_matrix[free_nodes][:, free_nodes]
    reduced_coupling = csr_matrix(phase_coupling[free_nodes, :])
    conductance_matrix = diags(
        phase_conductance.astype(np.complex128),
        offsets=0,
        format="csr",
    )
    system_matrix = bmat(
        [
            [reduced_field_matrix, -reduced_coupling],
            [-1j * omega * reduced_coupling.T, conductance_matrix],
        ],
        format="csr",
        dtype=np.complex128,
    )
    right_hand_side = np.concatenate(
        [
            np.zeros(len(free_nodes), dtype=np.complex128),
            imposed_currents,
        ]
    )
    reduced_solution = spsolve(system_matrix, right_hand_side)

    residual = system_matrix @ reduced_solution - right_hand_side
    residual_norm = float(np.linalg.norm(residual))
    right_norm = float(np.linalg.norm(right_hand_side))
    relative_residual = residual_norm / max(right_norm, 1.0)

    vector_potential = np.zeros(node_count, dtype=np.complex128)
    vector_potential[free_nodes] = reduced_solution[: len(free_nodes)]
    voltage_gradients = reduced_solution[len(free_nodes) :]
    voltage_gradient_by_phase = {
        phase: complex(voltage_gradients[index])
        for index, phase in enumerate(PHASES)
    }

    element_current_density = np.zeros(triangle_count, dtype=np.complex128)
    element_magnetic_flux_density = np.zeros(
        (triangle_count, 2),
        dtype=np.complex128,
    )
    conductor_currents: dict[str, complex] = {}
    screen_currents: dict[str, complex] = {}
    conductor_losses: dict[str, float] = {}
    screen_losses: dict[str, float] = {}

    for element_index, node_indices in enumerate(mesh.triangles):
        region_name = str(mesh.triangle_region_names[element_index])
        area = element_areas[element_index]
        conductivity = element_conductivity[element_index]
        potential_values = vector_potential[node_indices]
        potential_mean = complex(np.mean(potential_values))
        gradient = potential_values @ element_gradients[element_index]
        element_magnetic_flux_density[element_index, 0] = gradient[1]
        element_magnetic_flux_density[element_index, 1] = -gradient[0]

        if conductivity <= 0.0:
            continue
        longitudinal_field = 0.0j
        if region_name.startswith("conductor_"):
            phase = _region_phase(region_name)
            longitudinal_field = voltage_gradient_by_phase[phase]
        current_density = conductivity * (
            longitudinal_field - 1j * omega * potential_mean
        )
        element_current_density[element_index] = current_density
        element_current = current_density * area
        element_loss = (abs(current_density) ** 2 / conductivity) * area

        if region_name.startswith("conductor_"):
            conductor_currents[region_name] = (
                conductor_currents.get(region_name, 0.0j) + element_current
            )
            conductor_losses[region_name] = (
                conductor_losses.get(region_name, 0.0) + element_loss
            )
        elif region_name.startswith("screen_"):
            screen_currents[region_name] = (
                screen_currents.get(region_name, 0.0j) + element_current
            )
            screen_losses[region_name] = (
                screen_losses.get(region_name, 0.0) + element_loss
            )

    recovered_phase_currents: dict[str, complex] = {}
    for phase in PHASES:
        recovered_phase_currents[phase] = sum(
            current
            for region_name, current in conductor_currents.items()
            if _region_phase(region_name) == phase
        )

    return HarmonicSolution(
        frequency_hz=frequency_hz,
        temperature_deg_c=temperature_deg_c,
        vector_potential_wb_per_m=vector_potential,
        phase_voltage_gradients_v_per_m=voltage_gradient_by_phase,
        phase_currents_a=recovered_phase_currents,
        conductor_currents_a=conductor_currents,
        screen_currents_a=screen_currents,
        conductor_losses_w_per_m=conductor_losses,
        screen_losses_w_per_m=screen_losses,
        element_current_density_a_per_m2=element_current_density,
        element_magnetic_flux_density_t=element_magnetic_flux_density,
        element_areas_m2=element_areas,
        relative_residual=relative_residual,
    )
