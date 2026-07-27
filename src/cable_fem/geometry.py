from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import gmsh

from cable_fem.models import SystemSpec


@dataclass(frozen=True)
class CableCentre:
    index: int
    phase: str
    phase_position: int
    x_m: float
    y_m: float


@dataclass(frozen=True)
class GeometryMetadata:
    mesh_path: Path
    cable_count: int
    node_count: int
    triangle_count: int
    physical_names: tuple[str, ...]


def cable_centres(system: SystemSpec) -> tuple[CableCentre, ...]:
    centre_offset = (system.cable_count - 1) / 2.0
    phase_positions = {"A": 0, "B": 0, "C": 0}
    centres: list[CableCentre] = []
    for index, phase in enumerate(system.phase_sequence):
        phase_position = phase_positions[phase]
        phase_positions[phase] = phase_position + 1
        centres.append(
            CableCentre(
                index=index,
                phase=phase,
                phase_position=phase_position,
                x_m=(index - centre_offset) * system.cable_pitch_m,
                y_m=0.0,
            )
        )
    return tuple(centres)


def _single_surface(dim_tags: list[tuple[int, int]], name: str) -> int:
    surfaces = [tag for dim, tag in dim_tags if dim == 2]
    if len(surfaces) != 1:
        raise RuntimeError(f"{name} operation produced {len(surfaces)} surfaces")
    return surfaces[0]


def _add_annulus(x_m: float, y_m: float, inner_m: float, outer_m: float) -> int:
    outer = gmsh.model.occ.addDisk(x_m, y_m, 0.0, outer_m, outer_m)
    inner = gmsh.model.occ.addDisk(x_m, y_m, 0.0, inner_m, inner_m)
    result, _ = gmsh.model.occ.cut(
        [(2, outer)],
        [(2, inner)],
        removeObject=True,
        removeTool=True,
    )
    return _single_surface(result, "annulus")


def _physical_surface(name: str, surface_tags: list[int]) -> int:
    unique_tags = sorted(set(surface_tags))
    physical_tag = gmsh.model.addPhysicalGroup(2, unique_tags)
    gmsh.model.setPhysicalName(2, physical_tag, name)
    return physical_tag


def _surface_points(surface_tags: list[int]) -> list[tuple[int, int]]:
    points: set[tuple[int, int]] = set()
    for surface_tag in surface_tags:
        boundary = gmsh.model.getBoundary(
            [(2, surface_tag)],
            combined=False,
            oriented=False,
            recursive=True,
        )
        points.update(dim_tag for dim_tag in boundary if dim_tag[0] == 0)
    return sorted(points)


def build_geometry(
    system: SystemSpec,
    mesh_path: Path,
    *,
    mesh_scale: float = 1.0,
) -> GeometryMetadata:
    system.validate()
    if mesh_scale <= 0.0:
        raise ValueError("mesh_scale must be positive")

    mesh_path = Path(mesh_path)
    mesh_path.parent.mkdir(parents=True, exist_ok=True)
    centres = cable_centres(system)
    cable = system.cable
    screen_outer_radius_m = (
        cable.insulation_outer_radius_m + system.screen_model_thickness_m
    )

    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.add("flat_parallel_cables")

        outer_disk = gmsh.model.occ.addDisk(
            0.0,
            0.0,
            0.0,
            system.outer_domain_radius_m,
            system.outer_domain_radius_m,
        )
        cable_hole_disks: list[tuple[int, int]] = []
        region_inputs: list[tuple[str, int]] = []
        cable_outer_surface_inputs: list[int] = []
        conductor_surface_inputs: list[int] = []
        screen_surface_inputs: list[int] = []

        for centre in centres:
            conductor = gmsh.model.occ.addDisk(
                centre.x_m,
                centre.y_m,
                0.0,
                cable.conductor_radius_m,
                cable.conductor_radius_m,
            )
            insulation = _add_annulus(
                centre.x_m,
                centre.y_m,
                cable.conductor_radius_m,
                cable.insulation_outer_radius_m,
            )
            screen = _add_annulus(
                centre.x_m,
                centre.y_m,
                cable.insulation_outer_radius_m,
                screen_outer_radius_m,
            )
            sheath = _add_annulus(
                centre.x_m,
                centre.y_m,
                screen_outer_radius_m,
                cable.overall_radius_m,
            )
            cable_hole = gmsh.model.occ.addDisk(
                centre.x_m,
                centre.y_m,
                0.0,
                cable.overall_radius_m,
                cable.overall_radius_m,
            )
            cable_hole_disks.append((2, cable_hole))

            suffix = f"{centre.index}_{centre.phase}"
            region_inputs.extend(
                [
                    (f"conductor_{suffix}", conductor),
                    (f"insulation_{suffix}", insulation),
                    (f"screen_{suffix}", screen),
                    (f"sheath_{suffix}", sheath),
                ]
            )
            conductor_surface_inputs.append(conductor)
            screen_surface_inputs.append(screen)
            cable_outer_surface_inputs.append(sheath)

        air_result, _ = gmsh.model.occ.cut(
            [(2, outer_disk)],
            cable_hole_disks,
            removeObject=True,
            removeTool=True,
        )
        air_surface = _single_surface(air_result, "air")

        all_inputs = [("air", air_surface), *region_inputs]
        object_dim_tags = [(2, all_inputs[0][1])]
        tool_dim_tags = [(2, tag) for _, tag in all_inputs[1:]]
        _, output_map = gmsh.model.occ.fragment(
            object_dim_tags,
            tool_dim_tags,
            removeObject=True,
            removeTool=True,
        )
        gmsh.model.occ.synchronize()

        mapped_surfaces: dict[str, list[int]] = {}
        for index, (name, _) in enumerate(all_inputs):
            mapped_surfaces[name] = [
                tag for dim, tag in output_map[index] if dim == 2
            ]
            if not mapped_surfaces[name]:
                raise RuntimeError(f"Physical region {name} has no surfaces")

        for name, tags in mapped_surfaces.items():
            _physical_surface(name, tags)

        air_curves: set[int] = set()
        for surface_tag in mapped_surfaces["air"]:
            boundary = gmsh.model.getBoundary(
                [(2, surface_tag)],
                combined=False,
                oriented=False,
                recursive=False,
            )
            air_curves.update(tag for dim, tag in boundary if dim == 1)

        far_boundary_curves: list[int] = []
        radius = system.outer_domain_radius_m
        for curve_tag in sorted(air_curves):
            x_min, y_min, _, x_max, y_max, _ = gmsh.model.getBoundingBox(
                1,
                curve_tag,
            )
            extent = max(abs(x_min), abs(x_max), abs(y_min), abs(y_max))
            if extent > 0.9 * radius:
                far_boundary_curves.append(curve_tag)
        if not far_boundary_curves:
            raise RuntimeError("Could not identify the far magnetic boundary")
        boundary_tag = gmsh.model.addPhysicalGroup(1, far_boundary_curves)
        gmsh.model.setPhysicalName(1, boundary_tag, "far_boundary")

        outer_points = gmsh.model.getBoundary(
            [(1, tag) for tag in far_boundary_curves],
            combined=True,
            oriented=False,
            recursive=True,
        )
        gmsh.model.mesh.setSize(
            [item for item in outer_points if item[0] == 0],
            55.0e-3 * mesh_scale,
        )

        cable_surface_names = [
            name
            for name in mapped_surfaces
            if name.startswith(("conductor_", "insulation_", "screen_", "sheath_"))
        ]
        cable_surfaces = [
            tag
            for name in cable_surface_names
            for tag in mapped_surfaces[name]
        ]
        gmsh.model.mesh.setSize(
            _surface_points(cable_surfaces),
            2.0e-3 * mesh_scale,
        )

        conductor_surfaces = [
            tag
            for name, tags in mapped_surfaces.items()
            if name.startswith("conductor_")
            for tag in tags
        ]
        gmsh.model.mesh.setSize(
            _surface_points(conductor_surfaces),
            1.8e-3 * mesh_scale,
        )

        screen_surfaces = [
            tag
            for name, tags in mapped_surfaces.items()
            if name.startswith("screen_")
            for tag in tags
        ]
        screen_size = min(
            0.30e-3 * mesh_scale,
            0.45 * system.screen_model_thickness_m,
        )
        gmsh.model.mesh.setSize(
            _surface_points(screen_surfaces),
            screen_size,
        )

        gmsh.option.setNumber("Mesh.Algorithm", 6)
        gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 18)
        gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 1)
        gmsh.option.setNumber("Mesh.MeshSizeMin", 0.15e-3)
        gmsh.option.setNumber("Mesh.MeshSizeMax", 60.0e-3 * mesh_scale)
        gmsh.option.setNumber("Mesh.MshFileVersion", 4.1)
        gmsh.model.mesh.generate(2)
        gmsh.write(str(mesh_path))

        node_tags, _, _ = gmsh.model.mesh.getNodes()
        triangle_count = 0
        element_types, element_tags, _ = gmsh.model.mesh.getElements(2)
        for element_type, tags in zip(element_types, element_tags, strict=True):
            if gmsh.model.mesh.getElementProperties(element_type)[0] == "Triangle 3":
                triangle_count = triangle_count + len(tags)

        physical_names = tuple(
            gmsh.model.getPhysicalName(dim, tag)
            for dim, tag in gmsh.model.getPhysicalGroups()
        )
        return GeometryMetadata(
            mesh_path=mesh_path,
            cable_count=system.cable_count,
            node_count=len(node_tags),
            triangle_count=triangle_count,
            physical_names=physical_names,
        )
    finally:
        gmsh.finalize()
