from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import gmsh
import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class MeshData:
    nodes_xy: NDArray[np.float64]
    triangles: NDArray[np.int64]
    triangle_region_names: NDArray[np.str_]
    boundary_node_indices: NDArray[np.int64]


def load_mesh(path: Path) -> MeshData:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)

    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.open(str(path))

        node_tags, coordinates, _ = gmsh.model.mesh.getNodes()
        node_tags = np.asarray(node_tags, dtype=np.int64)
        coordinates = np.asarray(coordinates, dtype=np.float64).reshape(-1, 3)
        order = np.argsort(node_tags)
        sorted_tags = node_tags[order]
        nodes_xy = coordinates[order, :2]
        tag_to_index = {
            int(tag): index for index, tag in enumerate(sorted_tags.tolist())
        }

        entity_region_name: dict[int, str] = {}
        far_boundary_physical_tag: int | None = None
        for dim, physical_tag in gmsh.model.getPhysicalGroups():
            name = gmsh.model.getPhysicalName(dim, physical_tag)
            if dim == 2:
                for entity_tag in gmsh.model.getEntitiesForPhysicalGroup(
                    dim,
                    physical_tag,
                ):
                    entity_region_name[int(entity_tag)] = name
            if dim == 1 and name == "far_boundary":
                far_boundary_physical_tag = int(physical_tag)

        triangles: list[list[int]] = []
        region_names: list[str] = []
        for _, entity_tag in gmsh.model.getEntities(2):
            if entity_tag not in entity_region_name:
                continue
            element_types, _, element_nodes = gmsh.model.mesh.getElements(
                2,
                entity_tag,
            )
            for element_type, flat_nodes in zip(
                element_types,
                element_nodes,
                strict=True,
            ):
                element_name, _, _, node_count, _, _ = (
                    gmsh.model.mesh.getElementProperties(element_type)
                )
                if element_name != "Triangle 3":
                    continue
                connectivity = np.asarray(flat_nodes, dtype=np.int64).reshape(
                    -1,
                    node_count,
                )
                for row in connectivity:
                    triangles.append([tag_to_index[int(tag)] for tag in row])
                    region_names.append(entity_region_name[entity_tag])

        if far_boundary_physical_tag is None:
            raise RuntimeError("Mesh does not contain far_boundary")
        boundary_tags, _ = gmsh.model.mesh.getNodesForPhysicalGroup(
            1,
            far_boundary_physical_tag,
        )
        boundary_indices = sorted(
            {tag_to_index[int(tag)] for tag in boundary_tags}
        )

        return MeshData(
            nodes_xy=nodes_xy,
            triangles=np.asarray(triangles, dtype=np.int64),
            triangle_region_names=np.asarray(region_names, dtype=np.str_),
            boundary_node_indices=np.asarray(boundary_indices, dtype=np.int64),
        )
    finally:
        gmsh.finalize()
