from pathlib import Path

import numpy as np
import pytest

from cable_fem.geometry import build_geometry, cable_centres
from cable_fem.mesh import load_mesh
from cable_fem.models import load_system_spec


CONFIG_PATH = Path("config/cable_system.yaml")


def test_cable_centres_follow_catalogue_pitch_and_phase_sequence() -> None:
    system = load_system_spec(CONFIG_PATH)

    centres = cable_centres(system)

    assert len(centres) == 3
    assert tuple(item.phase for item in centres) == system.phase_sequence
    x_values = np.array([item.x_m for item in centres])
    assert np.diff(x_values) == pytest.approx(np.full(2, 40.0e-3))
    assert float(np.mean(x_values)) == pytest.approx(0.0, abs=1.0e-15)
    assert all(item.y_m == 0.0 for item in centres)


def test_gmsh_mesh_contains_every_conductor_and_screen(tmp_path: Path) -> None:
    system = load_system_spec(CONFIG_PATH)
    mesh_path = tmp_path / "flat_cables.msh"

    metadata = build_geometry(system, mesh_path, mesh_scale=1.8)
    mesh = load_mesh(mesh_path)

    assert mesh_path.exists()
    assert metadata.cable_count == 3
    assert mesh.nodes_xy.shape[1] == 2
    assert mesh.triangles.shape[1] == 3
    assert mesh.triangles.shape[0] > 1000
    assert len(mesh.boundary_node_indices) > 20

    region_names = set(mesh.triangle_region_names)
    conductor_names = {
        name for name in region_names if name.startswith("conductor_")
    }
    screen_names = {name for name in region_names if name.startswith("screen_")}
    assert len(conductor_names) == 3
    assert len(screen_names) == 3
    assert "air" in region_names

    points = mesh.nodes_xy[mesh.triangles]
    edge_1 = points[:, 1, :] - points[:, 0, :]
    edge_2 = points[:, 2, :] - points[:, 0, :]
    signed_double_areas = (
        edge_1[:, 0] * edge_2[:, 1] - edge_1[:, 1] * edge_2[:, 0]
    )
    assert np.all(np.abs(signed_double_areas) > 1.0e-15)
