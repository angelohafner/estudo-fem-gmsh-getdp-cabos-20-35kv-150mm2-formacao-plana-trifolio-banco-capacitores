from __future__ import annotations

from pathlib import Path
from typing import Sequence

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.patches import Circle
from matplotlib.tri import Triangulation
import numpy as np
import plotly.graph_objects as go

from cable_fem.fem import HarmonicSolution
from cable_fem.geometry import cable_centres
from cable_fem.mesh import MeshData
from cable_fem.models import SystemSpec
from cable_fem.results import CaseResults


PHASE_COLORS = {
    "A": "#c62828",
    "B": "#2e7d32",
    "C": "#1565c0",
}


def _prepare_output(path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _draw_cable_outlines(
    axes: plt.Axes,
    system: SystemSpec,
    *,
    label_phases: bool,
) -> None:
    cable = system.cable
    for centre in cable_centres(system):
        x_mm = centre.x_m * 1000.0
        y_mm = centre.y_m * 1000.0
        radii_and_styles = [
            (cable.overall_radius_m * 1000.0, "#263238", 1.1),
            (
                (
                    cable.insulation_outer_radius_m
                    + system.screen_model_thickness_m
                )
                * 1000.0,
                "#b87333",
                1.2,
            ),
            (
                cable.insulation_outer_radius_m * 1000.0,
                "#1e88e5",
                0.9,
            ),
            (cable.conductor_radius_m * 1000.0, "#757575", 1.2),
        ]
        for radius_mm, color, line_width in radii_and_styles:
            axes.add_patch(
                Circle(
                    (x_mm, y_mm),
                    radius_mm,
                    fill=False,
                    edgecolor=color,
                    linewidth=line_width,
                )
            )
        if label_phases:
            axes.text(
                x_mm,
                y_mm,
                centre.phase,
                ha="center",
                va="center",
                fontsize=12,
                fontweight="bold",
                color=PHASE_COLORS[centre.phase],
            )


def plot_geometry(system: SystemSpec, output_path: Path) -> None:
    output_path = _prepare_output(output_path)
    figure, axes = plt.subplots(figsize=(10.5, 4.8), constrained_layout=True)
    cable = system.cable

    for centre in cable_centres(system):
        x_mm = centre.x_m * 1000.0
        y_mm = centre.y_m * 1000.0
        layers = [
            (cable.overall_radius_m, "#263238"),
            (
                cable.insulation_outer_radius_m
                + system.screen_model_thickness_m,
                "#b87333",
            ),
            (cable.insulation_outer_radius_m, "#90caf9"),
            (cable.conductor_radius_m, "#b0bec5"),
        ]
        for radius_m, color in layers:
            axes.add_patch(
                Circle(
                    (x_mm, y_mm),
                    radius_m * 1000.0,
                    facecolor=color,
                    edgecolor="white",
                    linewidth=0.8,
                )
            )
        axes.text(
            x_mm,
            y_mm,
            centre.phase,
            ha="center",
            va="center",
            fontsize=13,
            fontweight="bold",
            color=PHASE_COLORS[centre.phase],
        )

    centres = cable_centres(system)
    first_x = centres[0].x_m * 1000.0
    second_x = centres[1].x_m * 1000.0
    dimension_y = -29.0
    axes.annotate(
        "",
        xy=(first_x, dimension_y),
        xytext=(second_x, dimension_y),
        arrowprops={"arrowstyle": "<->", "color": "#37474f", "lw": 1.1},
    )
    axes.text(
        (first_x + second_x) / 2.0,
        dimension_y - 2.0,
        f"passo {system.cable_pitch_m * 1000.0:.1f} mm",
        ha="center",
        va="top",
        fontsize=9,
        color="#37474f",
    )
    axes.text(
        0.0,
        29.0,
        (
            f"diametro externo {cable.overall_diameter_m * 1000.0:.1f} mm"
            f" | folga {system.cable_clearance_m * 1000.0:.1f} mm"
        ),
        ha="center",
        va="bottom",
        fontsize=9,
        color="#37474f",
    )

    axes.set_title(
        "Circuito trifasico em formacao plana - cabo 20/35 kV, 150 mm2 Al"
    )
    axes.set_xlabel("x (mm)")
    axes.set_ylabel("y (mm)")
    axes.set_aspect("equal")
    axes.set_xlim(
        -system.row_half_width_m * 1000.0 - 8.0,
        system.row_half_width_m * 1000.0 + 8.0,
    )
    axes.set_ylim(-36.0, 36.0)
    axes.grid(True, color="#eceff1", linewidth=0.7)
    figure.savefig(output_path, dpi=300)
    plt.close(figure)


def plot_field(
    mesh: MeshData,
    solution: HarmonicSolution,
    system: SystemSpec,
    output_path: Path,
    *,
    quantity: str,
) -> None:
    output_path = _prepare_output(output_path)
    triangulation = Triangulation(
        mesh.nodes_xy[:, 0] * 1000.0,
        mesh.nodes_xy[:, 1] * 1000.0,
        mesh.triangles,
    )

    if quantity == "magnetic_flux_density":
        field = solution.element_magnetic_flux_density_t
        values = (
            np.sqrt(np.abs(field[:, 0]) ** 2 + np.abs(field[:, 1]) ** 2)
            * 1.0e6
        )
        title = "Densidade de fluxo magnetico por 1 A RMS"
        colorbar_label = "|B| (uT)"
        view_half_width_mm = 120.0
        positive_values = values[values > 0.0]
    elif quantity == "current_density":
        values = np.abs(solution.element_current_density_a_per_m2)
        title = "Densidade de corrente axial por 1 A RMS"
        colorbar_label = "|Jz| (A/m2)"
        view_half_width_mm = 68.0
        positive_values = values[values > 0.0]
    else:
        raise ValueError(f"unsupported field quantity: {quantity}")

    if len(positive_values) == 0:
        raise ValueError(f"{quantity} contains no positive values")
    lower_limit = max(float(np.percentile(positive_values, 1.0)), 1.0e-12)
    upper_limit = float(np.max(positive_values))

    figure, axes = plt.subplots(figsize=(10.0, 5.4), constrained_layout=True)
    image = axes.tripcolor(
        triangulation,
        facecolors=values,
        shading="flat",
        cmap="viridis",
        norm=LogNorm(vmin=lower_limit, vmax=upper_limit),
    )
    _draw_cable_outlines(axes, system, label_phases=True)
    axes.set_title(title)
    axes.set_xlabel("x (mm)")
    axes.set_ylabel("y (mm)")
    axes.set_aspect("equal")
    axes.set_xlim(-view_half_width_mm, view_half_width_mm)
    axes.set_ylim(-45.0, 45.0)
    colorbar = figure.colorbar(image, ax=axes, pad=0.02)
    colorbar.set_label(colorbar_label)
    figure.savefig(output_path, dpi=300)
    plt.close(figure)


def plot_impedance_summary(
    case_results: Sequence[tuple[str, CaseResults]],
    png_path: Path,
    html_path: Path,
) -> None:
    png_path = _prepare_output(png_path)
    html_path = _prepare_output(html_path)
    labels = [label for label, _ in case_results]
    resistance = [result.resistance_ohm_per_km for _, result in case_results]
    reactance = [result.reactance_ohm_per_km for _, result in case_results]

    figure, axes = plt.subplots(figsize=(8.5, 4.8), constrained_layout=True)
    positions = np.arange(len(labels))
    width = 0.34
    axes.bar(
        positions - width / 2.0,
        resistance,
        width,
        label="R",
        color="#c62828",
    )
    axes.bar(
        positions + width / 2.0,
        reactance,
        width,
        label="X",
        color="#1565c0",
    )
    axes.set_xticks(positions, labels)
    axes.set_ylabel("ohm/km")
    axes.set_title("Impedancia distribuida de sequencia positiva")
    axes.grid(True, axis="y", color="#eceff1", linewidth=0.7)
    axes.legend()
    figure.savefig(png_path, dpi=300)
    plt.close(figure)

    interactive = go.Figure()
    interactive.add_bar(name="R", x=labels, y=resistance, marker_color="#c62828")
    interactive.add_bar(name="X", x=labels, y=reactance, marker_color="#1565c0")
    interactive.update_layout(
        barmode="group",
        title="Impedancia distribuida de sequencia positiva",
        xaxis_title="Caso",
        yaxis_title="ohm/km",
        template="plotly_white",
    )
    interactive.write_html(
        html_path,
        include_plotlyjs=True,
        full_html=True,
    )
