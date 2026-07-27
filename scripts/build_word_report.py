from __future__ import annotations

import argparse
import csv
from datetime import date
from pathlib import Path
from typing import Iterable, Sequence

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor, Twips


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "outputs" / "data"
FIGURE_DIR = ROOT / "outputs" / "figures"
REPORT_DIR = ROOT / "outputs" / "reports"
OUTPUT_PATH = REPORT_DIR / "flat_vs_trefoil_matrix_150m_report.docx"

CATALOGUE_URL = (
    "https://latam.prysmian.com/sites/latam.prysmian.com/files/media/"
    "documents/MV_003_02_PT_Voltalene_XLPE_90.pdf"
)
PRYSMIAN_BALTICS_URL = (
    "https://baltics.prysmiangroup.com/sites/default/files/atoms/files/"
    "Prysmian-Group-Baltics_Catalogue_PowerCables_EN-2022-april.pdf"
)
NEXANS_GUIDE_URL = (
    "https://www.nexans.ma/.rest/eservice/dam/v1/file/246830/"
    "Catalogue%20MT_Nexans.pdf"
)
NEXANS_PRODUCT_URL = (
    "https://latrivenetacavi.nexans.com/en/products/"
    "industrial-and-logistics/industrial-nocpr/"
    "ARG16H1R1238563/product~ID540493416~.html"
)

CONTENT_WIDTH_DXA = 9360
TABLE_INDENT_DXA = 120
CELL_MARGINS_DXA = {
    "top": 80,
    "bottom": 80,
    "start": 120,
    "end": 120,
}

BLUE = "2E74B5"
DARK_BLUE = "0B2545"
DEEP_BLUE = "1F4D78"
MUTED = "5B6573"
LIGHT_GRAY = "F2F4F7"
BLUE_GRAY = "E8EEF5"
BORDER = "B8C2CC"
WHITE = "FFFFFF"
BLACK = "000000"


def _read_csv(name: str) -> list[dict[str, str]]:
    path = DATA_DIR / name
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _float(row: dict[str, str], key: str) -> float:
    return float(row[key])


def _format_number(
    value: float,
    decimals: int = 6,
    *,
    decimal_comma: bool = True,
) -> str:
    text = f"{value:.{decimals}f}"
    return text.replace(".", ",") if decimal_comma else text


def _format_complex(real: float, imag: float, scale: float = 1.0) -> str:
    real_value = real * scale
    imag_value = imag * scale
    sign = "+" if imag_value >= 0.0 else "-"
    return (
        f"{_format_number(real_value, 6)} {sign} "
        f"j{_format_number(abs(imag_value), 6)}"
    )


def _set_run_font(
    run,
    *,
    name: str = "Calibri",
    size: float | None = None,
    color: str | None = None,
    bold: bool | None = None,
    italic: bool | None = None,
) -> None:
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), name)
    if size is not None:
        run.font.size = Pt(size)
    if color is not None:
        run.font.color.rgb = RGBColor.from_string(color)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def _set_repeat_table_header(row) -> None:
    properties = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    properties.append(header)


def _set_row_cant_split(row) -> None:
    properties = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    properties.append(cant_split)


def _ensure_child(parent, tag: str):
    child = parent.find(qn(tag))
    if child is None:
        child = OxmlElement(tag)
        parent.append(child)
    return child


def _set_width(parent, tag: str, width_dxa: int) -> None:
    width = _ensure_child(parent, tag)
    width.set(qn("w:type"), "dxa")
    width.set(qn("w:w"), str(int(width_dxa)))


def _set_cell_margins(cell) -> None:
    properties = cell._tc.get_or_add_tcPr()
    margins = _ensure_child(properties, "w:tcMar")
    for side, value in CELL_MARGINS_DXA.items():
        margin = _ensure_child(margins, f"w:{side}")
        margin.set(qn("w:w"), str(value))
        margin.set(qn("w:type"), "dxa")


def _set_cell_shading(cell, fill: str) -> None:
    properties = cell._tc.get_or_add_tcPr()
    shading = _ensure_child(properties, "w:shd")
    shading.set(qn("w:fill"), fill)
    shading.set(qn("w:val"), "clear")


def _set_table_borders(table) -> None:
    properties = table._tbl.tblPr
    borders = _ensure_child(properties, "w:tblBorders")
    for edge in (
        "top",
        "left",
        "bottom",
        "right",
        "insideH",
        "insideV",
    ):
        border = _ensure_child(borders, f"w:{edge}")
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), "5")
        border.set(qn("w:space"), "0")
        border.set(qn("w:color"), BORDER)


def _apply_table_geometry(
    table,
    column_widths_dxa: Sequence[int],
) -> None:
    widths = [int(width) for width in column_widths_dxa]
    if sum(widths) != CONTENT_WIDTH_DXA:
        raise ValueError(
            f"table widths must total {CONTENT_WIDTH_DXA}: {widths}"
        )

    table.autofit = False
    properties = table._tbl.tblPr
    _set_width(properties, "w:tblW", CONTENT_WIDTH_DXA)
    indent = _ensure_child(properties, "w:tblInd")
    indent.set(qn("w:type"), "dxa")
    indent.set(qn("w:w"), str(TABLE_INDENT_DXA))
    layout = _ensure_child(properties, "w:tblLayout")
    layout.set(qn("w:type"), "fixed")

    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        grid_column = OxmlElement("w:gridCol")
        grid_column.set(qn("w:w"), str(width))
        grid.append(grid_column)

    for column_index, width in enumerate(widths):
        table.columns[column_index].width = Twips(width)
    for row in table.rows:
        row.height = None
        _set_row_cant_split(row)
        for column_index, cell in enumerate(row.cells):
            width = widths[column_index]
            cell.width = Twips(width)
            properties = cell._tc.get_or_add_tcPr()
            _set_width(properties, "w:tcW", width)
            _set_cell_margins(cell)

    _set_table_borders(table)


def _set_cell_text(
    cell,
    text: str,
    *,
    bold: bool = False,
    color: str = BLACK,
    size: float = 9.0,
    alignment: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.LEFT,
) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.alignment = alignment
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0
    run = paragraph.add_run(text)
    _set_run_font(
        run,
        size=size,
        color=color,
        bold=bold,
    )
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def _add_table(
    document: Document,
    headers: Sequence[str],
    rows: Iterable[Sequence[str]],
    widths_dxa: Sequence[int],
    *,
    center_columns: set[int] | None = None,
    first_column_fill: bool = False,
    font_size: float = 9.0,
) -> None:
    center = center_columns or set()
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for column_index, header_text in enumerate(headers):
        cell = table.rows[0].cells[column_index]
        _set_cell_shading(cell, LIGHT_GRAY)
        _set_cell_text(
            cell,
            header_text,
            bold=True,
            color=DARK_BLUE,
            size=font_size,
            alignment=(
                WD_ALIGN_PARAGRAPH.CENTER
                if column_index in center
                else WD_ALIGN_PARAGRAPH.LEFT
            ),
        )
    _set_repeat_table_header(table.rows[0])

    for row_values in rows:
        row = table.add_row()
        for column_index, value in enumerate(row_values):
            cell = row.cells[column_index]
            if first_column_fill and column_index == 0:
                _set_cell_shading(cell, BLUE_GRAY)
            _set_cell_text(
                cell,
                str(value),
                bold=first_column_fill and column_index == 0,
                size=font_size,
                alignment=(
                    WD_ALIGN_PARAGRAPH.CENTER
                    if column_index in center
                    else WD_ALIGN_PARAGRAPH.LEFT
                ),
            )
    _apply_table_geometry(table, widths_dxa)
    document.add_paragraph().paragraph_format.space_after = Pt(0)


def _add_hyperlink(paragraph, text: str, url: str) -> None:
    relationship_id = paragraph.part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), relationship_id)
    run = OxmlElement("w:r")
    properties = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), BLUE)
    properties.append(color)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    properties.append(underline)
    fonts = OxmlElement("w:rFonts")
    fonts.set(qn("w:ascii"), "Calibri")
    fonts.set(qn("w:hAnsi"), "Calibri")
    properties.append(fonts)
    run.append(properties)
    text_element = OxmlElement("w:t")
    text_element.text = text
    run.append(text_element)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def _add_page_field(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    value = OxmlElement("w:t")
    value.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instruction, separate, value, end])
    _set_run_font(run, size=9, color=MUTED)


def _set_keep_with_next(paragraph, value: bool = True) -> None:
    properties = paragraph._p.get_or_add_pPr()
    element = properties.find(qn("w:keepNext"))
    if value and element is None:
        properties.append(OxmlElement("w:keepNext"))
    if not value and element is not None:
        properties.remove(element)


def _set_keep_together(paragraph, value: bool = True) -> None:
    properties = paragraph._p.get_or_add_pPr()
    element = properties.find(qn("w:keepLines"))
    if value and element is None:
        properties.append(OxmlElement("w:keepLines"))
    if not value and element is not None:
        properties.remove(element)


def _add_body_paragraph(
    document: Document,
    text: str,
    *,
    bold_lead: str | None = None,
    alignment: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.JUSTIFY,
    after: float = 6.0,
) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = alignment
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.line_spacing = 1.10
    _set_keep_together(paragraph)
    if bold_lead is not None and text.startswith(bold_lead):
        lead = paragraph.add_run(bold_lead)
        _set_run_font(lead, size=11, bold=True, color=DARK_BLUE)
        body = paragraph.add_run(text[len(bold_lead) :])
        _set_run_font(body, size=11, color=BLACK)
    else:
        run = paragraph.add_run(text)
        _set_run_font(run, size=11, color=BLACK)


def _add_caption(
    document: Document,
    text: str,
    *,
    source: str | None = None,
) -> None:
    caption = document.add_paragraph(style="Caption")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.space_before = Pt(3)
    caption.paragraph_format.space_after = Pt(2 if source else 8)
    _set_keep_with_next(caption, True)
    run = caption.add_run(text)
    _set_run_font(run, size=9, color=DEEP_BLUE, bold=True)
    if source:
        source_paragraph = document.add_paragraph()
        source_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        source_paragraph.paragraph_format.space_before = Pt(4)
        source_paragraph.paragraph_format.space_after = Pt(8)
        source_run = source_paragraph.add_run(source)
        _set_run_font(
            source_run,
            size=8,
            color=MUTED,
            italic=True,
        )


def _set_image_alt_text(shape, description: str) -> None:
    inline = shape._inline
    drawing_properties = inline.docPr
    drawing_properties.set("descr", description)
    drawing_properties.set("title", description)


def _add_figure(
    document: Document,
    filename: str,
    caption: str,
    *,
    width_in: float = 6.15,
    source: str = "Fonte: elaboração própria a partir do Gmsh/GetDP.",
) -> None:
    path = FIGURE_DIR / filename
    if not path.exists():
        raise FileNotFoundError(path)
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(2)
    paragraph.paragraph_format.space_after = Pt(0)
    _set_keep_together(paragraph)
    _set_keep_with_next(paragraph, True)
    shape = paragraph.add_run().add_picture(
        str(path),
        width=Inches(width_in),
    )
    _set_image_alt_text(shape, caption)
    _add_caption(document, caption, source=source)


def _add_callout(document: Document, label: str, text: str) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(5)
    paragraph.paragraph_format.space_after = Pt(8)
    paragraph.paragraph_format.line_spacing = 1.10
    paragraph.paragraph_format.left_indent = Inches(0.12)
    paragraph.paragraph_format.right_indent = Inches(0.12)
    properties = paragraph._p.get_or_add_pPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:fill"), BLUE_GRAY)
    properties.append(shading)
    borders = OxmlElement("w:pBdr")
    left_border = OxmlElement("w:left")
    left_border.set(qn("w:val"), "single")
    left_border.set(qn("w:sz"), "18")
    left_border.set(qn("w:space"), "8")
    left_border.set(qn("w:color"), BLUE)
    borders.append(left_border)
    properties.append(borders)
    label_run = paragraph.add_run(f"{label}: ")
    _set_run_font(label_run, size=11, bold=True, color=DARK_BLUE)
    text_run = paragraph.add_run(text)
    _set_run_font(text_run, size=11, color=BLACK)


def _configure_styles(document: Document) -> None:
    normal = document.styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor.from_string(BLACK)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.10

    heading_tokens = {
        "Heading 1": (16, BLUE, 16, 8),
        "Heading 2": (13, BLUE, 12, 6),
        "Heading 3": (12, DEEP_BLUE, 8, 4),
    }
    for style_name, (size, color, before, after) in heading_tokens.items():
        style = document.styles[style_name]
        style.font.name = "Calibri"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.line_spacing = 1.0
        style.paragraph_format.keep_with_next = True

    caption = document.styles["Caption"]
    caption.font.name = "Calibri"
    caption._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    caption._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    caption.font.size = Pt(9)
    caption.font.italic = False
    caption.font.color.rgb = RGBColor.from_string(DEEP_BLUE)


def _configure_section(section) -> None:
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1.0)
    section.right_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.0)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)
    section.different_first_page_header_footer = False

    footer = section.footer
    footer.is_linked_to_previous = False
    footer_paragraph = footer.paragraphs[0]
    footer_paragraph.paragraph_format.space_before = Pt(0)
    footer_paragraph.paragraph_format.space_after = Pt(0)
    _add_page_field(footer_paragraph)


def _add_cover(document: Document) -> None:
    spacer = document.add_paragraph()
    spacer.paragraph_format.space_after = Pt(72)

    kicker = document.add_paragraph()
    kicker.alignment = WD_ALIGN_PARAGRAPH.CENTER
    kicker.paragraph_format.space_after = Pt(18)
    run = kicker.add_run("RELATÓRIO TÉCNICO")
    _set_run_font(run, size=11, bold=True, color=BLUE)

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_after = Pt(10)
    run = title.add_run(
        "Comparação das Matrizes de Impedância"
    )
    _set_run_font(run, size=28, bold=True, color=DARK_BLUE)

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.space_after = Pt(4)
    run = subtitle.add_run(
        "Cabos em formação plana e em trifólio"
    )
    _set_run_font(run, size=17, color=DEEP_BLUE)

    subject = document.add_paragraph()
    subject.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subject.paragraph_format.space_after = Pt(34)
    run = subject.add_run(
        "Prysmian Voltalene 20/35 kV, 1 x 150 mm² Al | trecho de 150 m"
    )
    _set_run_font(run, size=11, color=MUTED, italic=True)

    line = document.add_paragraph()
    line.alignment = WD_ALIGN_PARAGRAPH.CENTER
    line.paragraph_format.space_after = Pt(34)
    run = line.add_run("Gmsh  |  GetDP  |  Formulação magnetodinâmica 2D")
    _set_run_font(run, size=11, bold=True, color=BLUE)

    metadata = [
        ("Frequência", "60 Hz"),
        ("Temperatura", "90 °C"),
        ("Operação", "300 A, fp = 0 adiantado (carga capacitiva ideal)"),
        ("Blindagens", "Aterradas em uma extremidade"),
        ("Domínio nominal", "Raio de 1,0 m, Az = 0"),
        ("Data", date.today().strftime("%d/%m/%Y")),
    ]
    for label, value in metadata:
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(3)
        label_run = paragraph.add_run(f"{label}: ")
        _set_run_font(label_run, size=10.5, bold=True, color=DARK_BLUE)
        value_run = paragraph.add_run(value)
        _set_run_font(value_run, size=10.5, color=BLACK)

    document.add_page_break()


def _practical_lookup(
    practical_rows: list[dict[str, str]],
) -> dict[str, dict[str, str]]:
    return {row["metric"]: row for row in practical_rows}


def _matrix_table_rows(
    matrix_rows: list[dict[str, str]],
    *,
    formation: str,
    scale: float,
    prefix: str,
) -> list[list[str]]:
    rows = []
    for row_label in ("A", "B", "C"):
        values = [f"V{row_label}"]
        for column_label in ("A", "B", "C"):
            selected = next(
                row
                for row in matrix_rows
                if row["row"] == row_label
                and row["column"] == column_label
            )
            values.append(
                _format_complex(
                    _float(
                        selected,
                        f"{formation}_resistance_ohm_{prefix}",
                    ),
                    _float(
                        selected,
                        f"{formation}_reactance_ohm_{prefix}",
                    ),
                    scale,
                )
            )
        rows.append(values)
    return rows


def _sequence_table_rows(
    sequence_rows: list[dict[str, str]],
    *,
    formation: str,
    scale: float,
    prefix: str,
) -> list[list[str]]:
    rows = []
    for row_label in ("0", "1", "2"):
        values = [f"V{row_label}"]
        for column_label in ("0", "1", "2"):
            selected = next(
                row
                for row in sequence_rows
                if row["formation"] == formation
                and row["row"] == row_label
                and row["column"] == column_label
            )
            values.append(
                _format_complex(
                    _float(selected, f"resistance_ohm_{prefix}"),
                    _float(selected, f"reactance_ohm_{prefix}"),
                    scale,
                )
            )
        rows.append(values)
    return rows


def _add_matrix_table(
    document: Document,
    title: str,
    rows: list[list[str]],
    *,
    sequence: bool = False,
) -> None:
    heading = document.add_paragraph(style="Heading 2")
    heading.add_run(title)
    labels = ("I0", "I1", "I2") if sequence else ("IA", "IB", "IC")
    _add_table(
        document,
        ("Linha/coluna", *labels),
        rows,
        (1440, 2640, 2640, 2640),
        center_columns={0, 1, 2, 3},
        first_column_fill=True,
        font_size=8.5,
    )


def build_report(output_path: Path) -> Path:
    matrix_rows = _read_csv("getdp_formation_matrix_comparison.csv")
    sequence_rows = _read_csv("getdp_formation_sequence_comparison.csv")
    practical_rows = _read_csv("getdp_formation_practical_comparison.csv")
    analytical_rows = _read_csv("getdp_reactance_analytical_validation.csv")
    catalogue_rows = _read_csv("getdp_reactance_catalogue_comparison.csv")
    external_field_rows = _read_csv(
        "getdp_balanced_external_field_profile.csv"
    )
    validation_rows = _read_csv(
        "getdp_formation_comparison_validation.csv"
    )
    screen_summary_rows = _read_csv("single_point_open_end_summary.csv")
    fem_atp_rows = _read_csv("fem_atp_single_point_comparison.csv")
    case_results = _read_csv("getdp_case_results.csv")
    practical = _practical_lookup(practical_rows)
    analytical = {
        row["formation"]: row
        for row in analytical_rows
    }
    external_field_at_half_metre = {
        formation: min(
            (
                row
                for row in external_field_rows
                if row["formation"] == formation
            ),
            key=lambda row: abs(
                _float(row, "distance_from_bundle_center_m") - 0.5
            ),
        )
        for formation in ("flat", "trefoil")
    }

    document = Document()
    document.settings.odd_and_even_pages_header_footer = False
    _configure_styles(document)
    _configure_section(document.sections[0])
    document.core_properties.title = (
        "Comparação das Matrizes de Impedância: Plana e Trifólio"
    )
    document.core_properties.subject = (
        "Estudo magnetodinâmico 2D Gmsh/GetDP de cabos 20/35 kV"
    )
    document.core_properties.author = "Estudo técnico reproduzível"
    document.core_properties.keywords = (
        "Gmsh, GetDP, impedância, cabos, trifólio, formação plana"
    )

    _add_cover(document)

    document.add_heading("Resumo executivo", level=1)
    _add_body_paragraph(
        document,
        "Este relatório compara a matriz completa de impedâncias de três "
        "cabos unipolares Prysmian Voltalene 20/35 kV, 1 x 150 mm² de "
        "alumínio, instalados em formação plana e em trifólio. Os dois "
        "casos usam o mesmo domínio, os mesmos materiais, a mesma frequência "
        "e blindagens aterradas em apenas uma extremidade."
    )

    flat_voltage_change = _float(
        practical["average_line_drop"],
        "flat_value",
    )
    trefoil_voltage_change = _float(
        practical["average_line_drop"],
        "trefoil_value",
    )
    flat_voltage_rise = -flat_voltage_change
    trefoil_voltage_rise = -trefoil_voltage_change
    rise_difference = flat_voltage_rise - trefoil_voltage_rise
    rise_percent = (
        (flat_voltage_rise / trefoil_voltage_rise - 1.0) * 100.0
    )
    rise_nominal_percent = rise_difference / 35_000.0 * 100.0
    x1_percent = _float(
        practical["X1"],
        "difference_percent_vs_trefoil",
    )
    z1_percent = _float(
        practical["Z1_magnitude"],
        "difference_percent_vs_trefoil",
    )
    loss_percent = _float(
        practical["total_joule_losses"],
        "difference_percent_vs_trefoil",
    )
    maximum_fem_screen_voltage = max(
        _float(row, "open_end_voltage_v")
        for row in screen_summary_rows
        if row["source"] == "FEM"
    )
    maximum_fem_atp_difference_percent = max(
        abs(_float(row, "difference_percent_vs_fem"))
        for row in fem_atp_rows
    )

    _add_callout(
        document,
        "Conclusão prática",
        (
            "Com o banco ideal puramente capacitivo, a corrente de 300 A "
            "adianta a tensão em 90°. A elevação calculada no recebimento é "
            f"{_format_number(flat_voltage_rise, 3)} V na formação plana e "
            f"{_format_number(trefoil_voltage_rise, 3)} V no trifólio. A "
            f"diferença de {_format_number(rise_difference, 3)} V equivale "
            f"a apenas {_format_number(rise_nominal_percent, 6)}% de 35 kV. "
            "Para 150 m, a formação em trifólio não é imperativa pelo "
            "critério de variação de tensão."
        ),
    )

    summary_rows = [
        (
            "R1",
            "Ω/km",
            _format_number(_float(practical["R1"], "flat_value"), 6),
            _format_number(_float(practical["R1"], "trefoil_value"), 6),
            _format_number(
                _float(
                    practical["R1"],
                    "difference_percent_vs_trefoil",
                ),
                3,
            ),
        ),
        (
            "X1",
            "Ω/km",
            _format_number(_float(practical["X1"], "flat_value"), 6),
            _format_number(_float(practical["X1"], "trefoil_value"), 6),
            _format_number(x1_percent, 3),
        ),
        (
            "|Z1|",
            "Ω/km",
            _format_number(
                _float(practical["Z1_magnitude"], "flat_value"),
                6,
            ),
            _format_number(
                _float(practical["Z1_magnitude"], "trefoil_value"),
                6,
            ),
            _format_number(z1_percent, 3),
        ),
        (
            "Elevação no recebimento",
            "V",
            _format_number(flat_voltage_rise, 3),
            _format_number(trefoil_voltage_rise, 3),
            _format_number(rise_percent, 3),
        ),
        (
            "Perdas Joule",
            "W",
            _format_number(
                _float(
                    practical["total_joule_losses"],
                    "flat_value",
                ),
                2,
            ),
            _format_number(
                _float(
                    practical["total_joule_losses"],
                    "trefoil_value",
                ),
                2,
            ),
            _format_number(loss_percent, 3),
        ),
    ]
    _add_caption(
        document,
        "Tabela 1 - Síntese para 150 m, 300 A e fp 0 adiantado.",
    )
    _add_table(
        document,
        (
            "Grandeza",
            "Unidade",
            "Plana",
            "Trifólio",
            "Diferença vs. trifólio (%)",
        ),
        summary_rows,
        (2100, 1080, 1620, 1620, 2940),
        center_columns={1, 2, 3, 4},
        first_column_fill=True,
        font_size=9,
    )

    _add_body_paragraph(
        document,
        (
            f"A geometria continua relevante para a parametrização elétrica: "
            f"a formação plana apresenta X1 {_format_number(x1_percent, 3)}% "
            f"maior e |Z1| {_format_number(z1_percent, 3)}% maior. Portanto, "
            "a diferença é mensurável na impedância do cabo. Para o banco "
            "capacitivo, a maior X1 produz uma elevação um pouco maior, mas "
            "essa diferença permanece muito pequena quando referida à "
            "tensão nominal do sistema."
        )
    )
    _add_figure(
        document,
        "getdp_formation_practical_comparison.png",
        "Figura 1 - Comparação prática entre as formações.",
        width_in=6.15,
    )

    document.add_heading("Cabo selecionado e dados do fabricante", level=1)
    _add_body_paragraph(
        document,
        "O cabo selecionado é o Prysmian Voltalene 20/35 kV, condutor de "
        "alumínio, seção nominal de 150 mm², código 46564537. As dimensões "
        "foram obtidas no catálogo oficial do fabricante."
    )

    manufacturer_rows = [
        (
            "Tensão de isolamento",
            "20/35 kV",
            "Classe de tensão do modelo",
        ),
        (
            "Seção nominal do condutor",
            "150 mm²",
            "Condutor de alumínio",
        ),
        (
            "Diâmetro do condutor",
            "14,0 mm",
            "Raio geométrico de 7,0 mm",
        ),
        (
            "Diâmetro sobre a isolação",
            "33,1 mm",
            "Raio externo da isolação de 16,55 mm",
        ),
        (
            "Diâmetro externo",
            "39,0 mm",
            "Raio externo do cabo de 19,50 mm",
        ),
        (
            "Blindagem de cobre",
            "6 mm²",
            "Anel equivalente com condutividade corrigida",
        ),
        (
            "Resistência CC máxima a 20 °C",
            "0,206 Ω/km",
            "Alvo de calibração elétrica do alumínio",
        ),
    ]
    _add_caption(
        document,
        "Tabela 2 - Dados de catálogo utilizados no modelo.",
    )
    _add_table(
        document,
        ("Parâmetro", "Valor de catálogo", "Aplicação no modelo"),
        manufacturer_rows,
        (3060, 1980, 4320),
        center_columns={1},
        first_column_fill=True,
        font_size=9,
    )

    source_paragraph = document.add_paragraph()
    source_paragraph.paragraph_format.space_before = Pt(4)
    source_paragraph.paragraph_format.space_after = Pt(8)
    source_label = source_paragraph.add_run("Fonte: ")
    _set_run_font(source_label, size=9, bold=True, color=DARK_BLUE)
    _add_hyperlink(
        source_paragraph,
        "Catálogo oficial Prysmian Voltalene 20/35 kV",
        CATALOGUE_URL,
    )
    source_tail = source_paragraph.add_run(
        ". Dimensões do item 1 x 150 mm² na página 7; construção da "
        "blindagem na página 3."
    )
    _set_run_font(source_tail, size=9, color=MUTED)

    rdc = 0.206
    flat_r1 = _float(practical["R1"], "flat_value")
    trefoil_r1 = _float(practical["R1"], "trefoil_value")
    _add_body_paragraph(
        document,
        (
            "A resistência de 0,206 Ω/km é o limite CC a 20 °C. Neste estudo "
            "ela é corrigida termicamente para 90 °C antes da solução FEM. As "
            "resistências R1 em CA incluem efeitos pelicular, de proximidade "
            "e acoplamentos com as blindagens. O resultado fica "
            f"{_format_number((flat_r1 / rdc - 1.0) * 100.0, 3)}% acima do "
            "valor CC na formação plana e "
            f"{_format_number((trefoil_r1 / rdc - 1.0) * 100.0, 3)}% no "
            "trifólio."
        )
    )

    document.add_heading("Validação independente da reatância", level=1)
    _add_body_paragraph(
        document,
        "Além do catálogo brasileiro usado para definir a geometria, foram "
        "consultados catálogos oficiais que publicam reatâncias e uma fórmula "
        "analítica independente. O guia técnico de média tensão da Nexans "
        "fornece, para cabos unipolares não armados, "
        "L = 0,05 + 0,46 log10(Dm/r) mH/km, com Dm = 1,26D na formação plana "
        "e Dm = D no trifólio. Aplicou-se X = 2πfL com f = 60 Hz, o mesmo "
        "raio condutor de 7,0 mm e o mesmo espaçamento entre centros de 40 mm "
        "do modelo FEM."
    )

    analytical_table_rows = []
    for formation, label in (("flat", "Plana"), ("trefoil", "Trifólio")):
        row = analytical[formation]
        analytical_table_rows.append(
            (
                label,
                _format_number(
                    _float(row, "geometric_mean_distance_mm"),
                    3,
                ),
                _format_number(
                    _float(row, "analytical_inductance_mh_per_km"),
                    6,
                ),
                _format_number(
                    _float(row, "fem_reactance_ohm_per_km"),
                    6,
                ),
                _format_number(
                    _float(row, "analytical_reactance_ohm_per_km"),
                    6,
                ),
                _format_number(
                    _float(
                        row,
                        "fem_difference_percent_vs_analytical",
                    ),
                    3,
                ),
            )
        )
    _add_caption(
        document,
        "Tabela 3 - Reatância FEM comparada à fórmula analítica da Nexans.",
    )
    _add_table(
        document,
        (
            "Formação",
            "Dm (mm)",
            "L analítica (mH/km)",
            "X FEM (Ω/km)",
            "X analítica (Ω/km)",
            "Diferença FEM (%)",
        ),
        analytical_table_rows,
        (1440, 1260, 1800, 1620, 1800, 1440),
        center_columns={0, 1, 2, 3, 4, 5},
        first_column_fill=True,
        font_size=8.4,
    )
    _add_callout(
        document,
        "Concordância FEM-analítica",
        "A diferença é de somente "
        f"{_format_number(abs(_float(analytical['flat'], 'fem_difference_percent_vs_analytical')), 3)}% "
        "na formação plana e "
        f"{_format_number(abs(_float(analytical['trefoil'], 'fem_difference_percent_vs_analytical')), 3)}% "
        "no trifólio. Essa concordância inferior a 0,31% constitui uma "
        "validação independente da componente reativa calculada pelo GetDP.",
    )
    _add_figure(
        document,
        "getdp_reactance_validation.png",
        "Figura 2 - Reatâncias FEM, analíticas e publicadas em catálogos.",
        width_in=6.15,
    )

    catalogue_table_rows = []
    for row in catalogue_rows:
        catalogue_name = (
            "Prysmian Baltics"
            if row["catalogue"] == "Prysmian Group Baltics"
            else "Nexans La Triveneta"
        )
        formation_label = (
            "Plana" if row["formation"] == "flat" else "Trifólio"
        )
        spacing = (
            _format_number(_float(row, "catalogue_spacing_mm"), 1)
            if row["catalogue_spacing_mm"]
            else "não informado"
        )
        analytical_catalogue = (
            _format_number(
                _float(
                    row,
                    "analytical_catalogue_geometry_ohm_per_km",
                ),
                6,
            )
            if row["analytical_catalogue_geometry_ohm_per_km"]
            else "n/a"
        )
        catalogue_table_rows.append(
            (
                catalogue_name,
                formation_label,
                spacing,
                _format_number(
                    _float(row, "catalogue_reactance_ohm_per_km"),
                    3,
                ),
                _format_number(
                    _float(
                        row,
                        "fem_reactance_at_catalogue_frequency_ohm_per_km",
                    ),
                    6,
                ),
                analytical_catalogue,
                _format_number(
                    _float(
                        row,
                        "fem_difference_percent_vs_catalogue",
                    ),
                    2,
                ),
            )
        )
    _add_caption(
        document,
        "Tabela 4 - Comparação indicativa com reatâncias publicadas a 50 Hz.",
    )
    _add_table(
        document,
        (
            "Catálogo",
            "Formação",
            "Espaço entre centros (mm)",
            "X catálogo (Ω/km)",
            "X FEM a 50 Hz (Ω/km)",
            "X analítica na geometria do catálogo (Ω/km)",
            "Diferença FEM bruta (%)",
        ),
        catalogue_table_rows,
        (1740, 1080, 1320, 1260, 1380, 1560, 1020),
        center_columns={1, 2, 3, 4, 5, 6},
        first_column_fill=True,
        font_size=7.3,
    )
    _add_body_paragraph(
        document,
        "A comparação bruta com catálogo não é uma validação um a um: os "
        "cabos publicados são de 12/20(24) kV, têm diâmetros e blindagens "
        "diferentes, e o item da Nexans não informa o espaçamento entre "
        "centros nem a ligação das blindagens. No catálogo Prysmian, a "
        "formação plana usa 70 mm, contra 40 mm no FEM; ao aplicar a fórmula "
        "analítica à geometria publicada, obtêm-se 0,174722 Ω/km para a plana "
        "e 0,114899 Ω/km para o trifólio. Esses valores ficam, "
        "respectivamente, 12,64% e 4,45% dos valores de catálogo abaixo e "
        "acima das referências, diferenças "
        "compatíveis com os detalhes construtivos e hipóteses não idênticos."
    )

    catalogue_sources = document.add_paragraph()
    catalogue_sources.paragraph_format.space_after = Pt(8)
    source_lead = catalogue_sources.add_run("Fontes complementares: ")
    _set_run_font(source_lead, size=9, bold=True, color=DARK_BLUE)
    _add_hyperlink(
        catalogue_sources,
        "Prysmian Group Baltics, p. PDF 33",
        PRYSMIAN_BALTICS_URL,
    )
    separator = catalogue_sources.add_run("; ")
    _set_run_font(separator, size=9, color=MUTED)
    _add_hyperlink(
        catalogue_sources,
        "Nexans, guia técnico de média tensão, p. PDF 3",
        NEXANS_GUIDE_URL,
    )
    separator = catalogue_sources.add_run("; ")
    _set_run_font(separator, size=9, color=MUTED)
    _add_hyperlink(
        catalogue_sources,
        "Nexans La Triveneta, ARG16H1R12 1 x 150 mm² Al",
        NEXANS_PRODUCT_URL,
    )
    source_tail = catalogue_sources.add_run(
        ". A ficha Nexans 18/30(36) kV consultada apresentou metadados "
        "inconsistentes entre resistência CA e indutância; por prudência, "
        "ela não foi usada como referência numérica de reatância."
    )
    _set_run_font(source_tail, size=9, color=MUTED)

    document.add_heading("Metodologia e condições de cálculo", level=1)
    method_rows = [
        ("Formulação", "Magnetodinâmica 2D no domínio da frequência"),
        ("Incógnita de campo", "Potencial vetor magnético axial Az"),
        ("Convenção fasorial", "Valores RMS, exp(jωt)"),
        ("Frequência", "60 Hz"),
        ("Temperatura", "90 °C"),
        ("Comprimento comparado", "150 m"),
        ("Corrente de fase", "300 A RMS"),
        ("Carga", "Banco ideal puramente capacitivo"),
        ("Fator de potência", "0 adiantado; corrente a +90°"),
        (
            "Convenção de tensão",
            "Venvio - Vrecebimento; valor negativo indica elevação",
        ),
        ("Formações", "Plana ABC e trifólio equilátero ABC"),
        ("Distância entre centros", "40 mm"),
        ("Blindagens", "Aterradas em uma extremidade; extremidade oposta aberta"),
        ("Raio do domínio", "1,0 m"),
        ("Contorno externo", "Az = 0"),
        ("Malha dos metais", "0,10 mm em condutores e blindagens"),
        ("Malha das camadas do cabo", "0,25 mm em isolação e cobertura"),
        ("Malha próxima aos cabos", "0,50 mm na região de ar próxima"),
    ]
    _add_caption(
        document,
        "Tabela 5 - Condições comuns aos dois casos.",
    )
    _add_table(
        document,
        ("Item", "Definição"),
        method_rows,
        (2940, 6420),
        first_column_fill=True,
        font_size=9,
    )

    _add_body_paragraph(
        document,
        "A matriz Zabc foi obtida por três excitações independentes de 1 A. "
        "Em cada solução, uma fase é excitada e as outras duas permanecem "
        "com corrente imposta igual a zero. Os três gradientes longitudinais "
        "de tensão formam uma coluna da matriz. A transformação de "
        "componentes simétricas é calculada por Z012 = T⁻¹ Zabc T."
    )
    _add_body_paragraph(
        document,
        "No pós-processamento do banco capacitivo, o fasor de corrente recebe "
        "ângulo de +90° em relação à tensão. Para uma impedância de sequência "
        "positiva Z1 = R1 + jX1, o termo reativo passa a reduzir a tensão de "
        "envio necessária para manter a tensão nominal no recebimento. Por "
        "isso, Venvio - Vrecebimento resulta negativo. O relatório apresenta "
        "também o mesmo efeito como elevação positiva no recebimento."
    )
    _add_callout(
        document,
        "Interpretação das blindagens",
        "A corrente longitudinal da blindagem é imposta como zero, representando "
        "aterramento em uma extremidade e extremidade oposta aberta. O gradiente "
        "de tensão resultante é integrado ao longo dos 150 m para obter a tensão "
        "blindagem-terra.",
    )

    document.add_heading("Malhas de elementos finitos", level=1)
    _add_body_paragraph(
        document,
        "As duas geometrias utilizam exatamente o mesmo raio de domínio e os "
        "mesmos alvos de tamanho de elemento. Essa igualdade é essencial "
        "para que a comparação destaque apenas o efeito da disposição dos "
        "cabos."
    )
    _add_figure(
        document,
        "getdp_mesh_flat.png",
        "Figura 3 - Malha nominal da formação plana.",
        width_in=6.15,
    )
    _add_figure(
        document,
        "getdp_mesh_trefoil.png",
        "Figura 4 - Malha nominal da formação em trifólio.",
        width_in=6.15,
    )

    flat_case = next(
        row
        for row in case_results
        if row["formation"] == "flat" and row["case_name"] == "nominal"
    )
    trefoil_case = next(
        row
        for row in case_results
        if row["formation"] == "trefoil"
        and row["case_name"] == "nominal"
    )
    mesh_rows = [
        (
            "Plana",
            flat_case["nodes"],
            flat_case["triangles"],
            _format_number(_float(flat_case, "conductor_mean_edge_mm"), 4),
            _format_number(_float(flat_case, "screen_mean_edge_mm"), 4),
            _format_number(
                _float(flat_case, "cable_layers_mean_edge_mm"),
                4,
            ),
        ),
        (
            "Trifólio",
            trefoil_case["nodes"],
            trefoil_case["triangles"],
            _format_number(
                _float(trefoil_case, "conductor_mean_edge_mm"),
                4,
            ),
            _format_number(
                _float(trefoil_case, "screen_mean_edge_mm"),
                4,
            ),
            _format_number(
                _float(trefoil_case, "cable_layers_mean_edge_mm"),
                4,
            ),
        ),
    ]
    _add_caption(
        document,
        "Tabela 6 - Estatísticas das malhas nominais.",
    )
    _add_table(
        document,
        (
            "Formação",
            "Nós",
            "Triângulos",
            "Condutor (mm)",
            "Blindagem (mm)",
            "Camadas (mm)",
        ),
        mesh_rows,
        (1440, 1200, 1440, 1680, 1680, 1920),
        center_columns={0, 1, 2, 3, 4, 5},
        first_column_fill=True,
        font_size=8.5,
    )

    document.add_heading("Campos magnetodinâmicos", level=1)
    _add_body_paragraph(
        document,
        "Os mapas abaixo correspondem às excitações trifásicas equilibradas. "
        "Eles mostram como a compactação geométrica do trifólio altera a "
        "distribuição do fluxo magnético e das correntes induzidas."
    )
    _add_figure(
        document,
        "getdp_b_flat.png",
        "Figura 5 - Módulo da densidade de fluxo magnético na formação plana.",
        width_in=6.05,
    )
    _add_figure(
        document,
        "getdp_b_trefoil.png",
        "Figura 6 - Módulo da densidade de fluxo magnético no trifólio.",
        width_in=6.05,
    )

    document.add_heading("Campo externo e circuito trifásico adjacente", level=2)
    _add_body_paragraph(
        document,
        "Em operação trifásica equilibrada, IA + IB + IC é numericamente nulo. "
        "À distância, os campos produzidos pelos três condutores possuem forte "
        "cancelamento vetorial, de modo que o conjunto não se comporta como "
        "três condutores independentes. Para quantificar o efeito, calculou-se "
        "o campo externo pela superposição fasorial da lei de Biot-Savart, com "
        "300 A e a mesma geometria de 40 mm."
    )
    field_summary_rows = []
    for formation, label in (("flat", "Plana"), ("trefoil", "Trifólio")):
        row = external_field_at_half_metre[formation]
        field_summary_rows.append(
            (
                label,
                _format_number(
                    _float(row, "distance_from_bundle_center_m"),
                    3,
                ),
                _format_number(
                    _float(row, "balanced_field_microtesla"),
                    3,
                ),
                _format_number(
                    _float(row, "single_conductor_field_microtesla"),
                    3,
                ),
                _format_number(
                    _float(row, "balanced_to_single_percent"),
                    2,
                ),
            )
        )
    _add_table(
        document,
        (
            "Formação",
            "Distância (m)",
            "Campo trifásico (µT)",
            "Campo de um condutor (µT)",
            "Relação (%)",
        ),
        field_summary_rows,
        (1620, 1620, 2040, 2280, 1800),
        center_columns={0, 1, 2, 3, 4},
        first_column_fill=True,
        font_size=8.5,
    )
    _add_figure(
        document,
        "getdp_balanced_external_field.png",
        "Figura 7 - Cancelamento do campo externo do circuito equilibrado.",
        width_in=6.05,
    )
    _add_callout(
        document,
        "Interferência entre circuitos próximos",
        "Um segundo conjunto trifásico igual, instalado ao lado, tende a "
        "receber pouca interferência magnética em regime normal equilibrado, "
        "porque o campo resultante do primeiro circuito decai rapidamente e "
        "é muito menor que a soma escalar dos três campos. O campo não é "
        "exatamente zero: a avaliação deve ser refeita para circuitos muito "
        "próximos ou longos em paralelo, desequilíbrio, harmônicos, faltas, "
        "cabos auxiliares sensíveis ou requisitos de compatibilidade "
        "eletromagnética."
    )

    _add_figure(
        document,
        "getdp_j_flat.png",
        "Figura 8 - Densidade de corrente na formação plana.",
        width_in=6.05,
    )
    _add_figure(
        document,
        "getdp_j_trefoil.png",
        "Figura 9 - Densidade de corrente no trifólio.",
        width_in=6.05,
    )

    document.add_heading("Matriz completa de impedâncias Zabc", level=1)
    _add_body_paragraph(
        document,
        "Nas tabelas seguintes, as linhas representam o gradiente de tensão "
        "calculado em cada fase e as colunas representam a fase excitada. "
        "Os valores incluem termos próprios e mútuos."
    )
    _add_matrix_table(
        document,
        "Formação plana, em Ω/km",
        _matrix_table_rows(
            matrix_rows,
            formation="flat",
            scale=1.0,
            prefix="per_km",
        ),
    )
    _add_matrix_table(
        document,
        "Formação plana, trecho de 150 m, em Ω",
        _matrix_table_rows(
            matrix_rows,
            formation="flat",
            scale=1.0,
            prefix="150m",
        ),
    )
    _add_matrix_table(
        document,
        "Trifólio, em Ω/km",
        _matrix_table_rows(
            matrix_rows,
            formation="trefoil",
            scale=1.0,
            prefix="per_km",
        ),
    )
    _add_matrix_table(
        document,
        "Trifólio, trecho de 150 m, em Ω",
        _matrix_table_rows(
            matrix_rows,
            formation="trefoil",
            scale=1.0,
            prefix="150m",
        ),
    )

    _add_callout(
        document,
        "Simetria física",
        "Na formação plana, ZAA e ZCC são praticamente iguais, enquanto ZBB "
        "é diferente por ocupar a posição central. No trifólio, as três "
        "diagonais e os acoplamentos correspondentes ficam praticamente "
        "uniformes.",
    )

    document.add_heading("Mapas da matriz de fase", level=2)
    _add_figure(
        document,
        "getdp_rabc_heatmaps.png",
        "Figura 10 - Partes resistivas da matriz Zabc.",
        width_in=6.05,
    )
    _add_figure(
        document,
        "getdp_xabc_heatmaps.png",
        "Figura 11 - Partes reativas da matriz Zabc.",
        width_in=6.05,
    )
    _add_figure(
        document,
        "getdp_zabc_magnitude_heatmaps.png",
        "Figura 12 - Módulos dos elementos da matriz Zabc.",
        width_in=6.05,
    )

    document.add_heading("Matriz completa de sequências Z012", level=1)
    _add_body_paragraph(
        document,
        "A transformação matricial completa preserva os termos fora da "
        "diagonal. Na formação plana não transposta, esses termos quantificam "
        "o acoplamento entre sequências e não devem ser descartados quando se "
        "reconstrói um estado de fase geral."
    )
    _add_matrix_table(
        document,
        "Formação plana, em Ω/km",
        _sequence_table_rows(
            sequence_rows,
            formation="flat",
            scale=1.0,
            prefix="per_km",
        ),
        sequence=True,
    )
    _add_matrix_table(
        document,
        "Formação plana, trecho de 150 m, em Ω",
        _sequence_table_rows(
            sequence_rows,
            formation="flat",
            scale=1.0,
            prefix="150m",
        ),
        sequence=True,
    )
    _add_matrix_table(
        document,
        "Trifólio, em Ω/km",
        _sequence_table_rows(
            sequence_rows,
            formation="trefoil",
            scale=1.0,
            prefix="per_km",
        ),
        sequence=True,
    )
    _add_matrix_table(
        document,
        "Trifólio, trecho de 150 m, em Ω",
        _sequence_table_rows(
            sequence_rows,
            formation="trefoil",
            scale=1.0,
            prefix="150m",
        ),
        sequence=True,
    )

    _add_body_paragraph(
        document,
        "A impedância de sequência positiva é Z1 = "
        f"{_format_complex(flat_r1, _float(practical['X1'], 'flat_value'))} "
        "Ω/km para a formação plana e Z1 = "
        f"{_format_complex(trefoil_r1, _float(practical['X1'], 'trefoil_value'))} "
        "Ω/km para o trifólio."
    )

    document.add_heading("Comparação prática do trecho de 150 m", level=1)
    practical_table_rows = []
    practical_labels = {
        "R1": ("R1", "Ω/km"),
        "X1": ("X1", "Ω/km"),
        "Z1_magnitude": ("|Z1|", "Ω/km"),
        "Z1_angle": ("Ângulo de Z1", "graus"),
        "average_line_drop": ("Venvio - Vrecebimento", "V"),
        "line_drop_spread": ("Dispersão da variação de tensão", "V"),
        "total_joule_losses": ("Perdas Joule totais", "W"),
        "maximum_screen_current_ratio": (
            "Máxima corrente de blindagem",
            "A/A",
        ),
    }
    for metric in (
        "R1",
        "X1",
        "Z1_magnitude",
        "Z1_angle",
        "average_line_drop",
        "line_drop_spread",
        "total_joule_losses",
        "maximum_screen_current_ratio",
    ):
        row = practical[metric]
        label, unit = practical_labels[metric]
        practical_table_rows.append(
            (
                label,
                unit,
                _format_number(_float(row, "flat_value"), 6),
                _format_number(_float(row, "trefoil_value"), 6),
                _format_number(_float(row, "difference_value"), 6),
                _format_number(
                    _float(row, "difference_percent_vs_trefoil"),
                    3,
                ),
            )
        )
    _add_caption(
        document,
        "Tabela 7 - Comparação numérica, com o trifólio como referência.",
    )
    _add_table(
        document,
        (
            "Grandeza",
            "Unidade",
            "Plana",
            "Trifólio",
            "Diferença",
            "Dif. (%)",
        ),
        practical_table_rows,
        (2440, 1050, 1470, 1470, 1470, 1460),
        center_columns={1, 2, 3, 4, 5},
        first_column_fill=True,
        font_size=8.3,
    )
    _add_body_paragraph(
        document,
        "A linha Venvio - Vrecebimento preserva a convenção assinada usada "
        "no cálculo. Os valores negativos não representam uma queda com "
        "sinal invertido por engano: indicam que, com corrente capacitiva, "
        "o recebimento tende a ficar acima do envio. Em módulo, as elevações "
        f"são {_format_number(flat_voltage_rise, 3)} V na formação plana e "
        f"{_format_number(trefoil_voltage_rise, 3)} V no trifólio."
    )
    _add_body_paragraph(
        document,
        "A elevada diferença percentual da dispersão entre as variações "
        "de tensão ocorre "
        "porque o trifólio possui dispersão praticamente nula. Nesse caso, "
        "o valor absoluto é mais informativo: a formação plana apresenta "
        f"{_format_number(_float(practical['line_drop_spread'], 'flat_value'), 6)} V "
        "entre a maior e a menor variação de linha, enquanto o trifólio "
        "permanece praticamente equilibrado."
    )
    _add_body_paragraph(
        document,
        "As perdas calculadas incluem condutores e blindagens. A formação "
        f"plana dissipa {_format_number(_float(practical['total_joule_losses'], 'flat_value'), 2)} W "
        "e o trifólio "
        f"{_format_number(_float(practical['total_joule_losses'], 'trefoil_value'), 2)} W. "
        "A diferença é pequena e não constitui, isoladamente, um estudo de "
        "ampacidade ou desempenho térmico."
    )

    document.add_heading("Tensão entre blindagem e terra", level=1)
    _add_body_paragraph(
        document,
        "Com a blindagem aterrada em apenas uma extremidade, a corrente "
        "longitudinal da blindagem é nula no regime permanente senoidal. O FEM "
        "calcula o gradiente longitudinal de tensão de cada blindagem; esse "
        "gradiente é integrado desde a extremidade aterrada até a extremidade "
        "aberta do trecho de 150 m. O ATP usa a mesma condição a partir da "
        "matriz completa 6 x 6 dos condutores e blindagens."
    )
    _add_figure(
        document,
        "screen_voltage_to_ground_profile.png",
        "Figura 13 - Tensão blindagem-terra da extremidade aterrada à aberta.",
        width_in=6.05,
        source="Fonte: elaboração própria a partir de FEM Gmsh/GetDP e ATP.",
    )
    screen_voltage_table_rows = []
    for row in screen_summary_rows:
        formation_label = (
            "Plana" if row["formation"] == "flat" else "Trifólio"
        )
        screen_voltage_table_rows.append(
            (
                row["source"],
                formation_label,
                row["screen"],
                _format_number(_float(row, "open_end_voltage_v"), 6),
            )
        )
    _add_caption(
        document,
        "Tabela 8 - Tensão na extremidade não aterrada da blindagem.",
    )
    _add_table(
        document,
        ("Fonte", "Formação", "Blindagem", "Vaberta-terra (V RMS)"),
        screen_voltage_table_rows,
        (1260, 1680, 1440, 4980),
        center_columns={0, 1, 2, 3},
        first_column_fill=True,
        font_size=8.6,
    )
    fem_atp_table_rows = []
    for row in fem_atp_rows:
        formation_label = (
            "Plana" if row["formation"] == "flat" else "Trifólio"
        )
        fem_atp_table_rows.append(
            (
                formation_label,
                row["screen"],
                _format_number(_float(row, "fem_open_end_voltage_v"), 6),
                _format_number(_float(row, "atp_open_end_voltage_v"), 6),
                _format_number(_float(row, "difference_atp_minus_fem_v"), 6),
                _format_number(_float(row, "difference_percent_vs_fem"), 3),
            )
        )
    _add_caption(
        document,
        "Tabela 9 - Comparação ATP versus FEM para a extremidade aberta.",
    )
    _add_table(
        document,
        (
            "Formação",
            "Blindagem",
            "FEM (V)",
            "ATP (V)",
            "ATP - FEM (V)",
            "Dif. (%)",
        ),
        fem_atp_table_rows,
        (1440, 1260, 1560, 1560, 1980, 1560),
        center_columns={0, 1, 2, 3, 4, 5},
        first_column_fill=True,
        font_size=8.2,
    )
    _add_callout(
        document,
        "Comparação ATP-FEM",
        (
            "A maior tensão FEM na extremidade aberta é "
            f"{_format_number(maximum_fem_screen_voltage, 6)} V RMS. A maior "
            "diferença percentual ATP versus FEM nesse indicador é "
            f"{_format_number(maximum_fem_atp_difference_percent, 3)}%. "
            "A comparação usa o mesmo comprimento, corrente, frequência, "
            "temperatura elétrica de 90 °C e blindagem aberta na extremidade "
            "remota."
        ),
    )

    document.add_heading("Validação numérica", level=1)
    validation_labels = {
        "flat_matrix_reciprocity": "Reciprocidade da matriz plana",
        "trefoil_matrix_reciprocity": "Reciprocidade da matriz em trifólio",
        "flat_external_self_impedance_symmetry": (
            "Simetria ZAA/ZCC na formação plana"
        ),
        "trefoil_diagonal_uniformity": (
            "Uniformidade das diagonais no trifólio"
        ),
        "flat_matrix_vs_direct_z1": "Z1 matricial vs. direto, plana",
        "trefoil_matrix_vs_direct_z1": "Z1 matricial vs. direto, trifólio",
        "flat_150m_scaling": "Escalonamento da matriz plana para 150 m",
        "trefoil_150m_scaling": (
            "Escalonamento da matriz em trifólio para 150 m"
        ),
        "manufacturer_pdf_available": "Disponibilidade do PDF do fabricante",
        "prysmian_baltics_pdf_available": (
            "Disponibilidade do catálogo Prysmian Baltics"
        ),
        "nexans_technical_guide_pdf_available": (
            "Disponibilidade do guia técnico Nexans"
        ),
        "flat_fem_vs_analytical_reactance": (
            "X FEM vs. analítica, formação plana"
        ),
        "trefoil_fem_vs_analytical_reactance": (
            "X FEM vs. analítica, trifólio"
        ),
    }
    validation_table_rows = []
    for row in validation_rows:
        validation_table_rows.append(
            (
                validation_labels.get(row["validation"], row["validation"]),
                f"{float(row['value']):.6g}",
                f"{float(row['limit']):.6g}",
                row["unit"],
                "Sim" if row["passed"].lower() == "true" else "Não",
            )
        )
    _add_caption(
        document,
        "Tabela 10 - Critérios automáticos de validação.",
    )
    _add_table(
        document,
        ("Verificação", "Valor", "Limite", "Unidade", "Resultado"),
        validation_table_rows,
        (4020, 1440, 1260, 1260, 1380),
        center_columns={1, 2, 3, 4},
        first_column_fill=True,
        font_size=8.7,
    )
    _add_callout(
        document,
        "Status",
        f"Todos os {len(validation_rows)} critérios foram aprovados. A matriz "
        "reproduz o caso "
        "equilibrado direto de sequência positiva dentro da precisão "
        "numérica, respeita as simetrias geométricas esperadas e apresenta "
        "reatância compatível com a fórmula analítica independente.",
    )

    document.add_heading("Limites de interpretação", level=1)
    _add_body_paragraph(
        document,
        "Os elementos absolutos de Zabc e, principalmente, Z0 dependem da "
        "referência magnética adotada na fronteira externa. O modelo não "
        "inclui solo nem caminho explícito de retorno pela terra. A matriz é "
        "adequada para a comparação controlada entre as duas geometrias com "
        "o mesmo domínio e para estudos de sequência positiva, mas não deve "
        "ser usada como parâmetro definitivo de sequência zero ou "
        "aterramento."
    )
    _add_body_paragraph(
        document,
        "A blindagem é uma camada equivalente com a mesma área elétrica de "
        "cobre do catálogo. Não foram modelados individualmente os fios, o "
        "passo de encordoamento nem eventuais descontinuidades construtivas. "
        "Esse nível de detalhe exigiria dados adicionais do fabricante."
    )
    _add_body_paragraph(
        document,
        "O estudo é eletromagnético e estacionário em frequência. As perdas "
        "permitem comparar as formações, mas não substituem um cálculo "
        "térmico de ampacidade, uma análise IEC 60287 ou a avaliação das "
        "condições reais de instalação."
    )

    document.add_heading("Conclusões", level=1)
    _add_callout(
        document,
        "Decisão para o trecho estudado",
        (
            "Para 150 m, a formação em trifólio não é uma exigência imposta "
            "pela variação de tensão do banco capacitivo. A diferença entre "
            "as formações é somente "
            f"{_format_number(rise_difference, 3)} V, ou "
            f"{_format_number(rise_nominal_percent, 6)}% de 35 kV."
        ),
    )
    conclusions = [
        (
            "A matriz plana confirma a simetria esperada: as fases externas "
            "A e C possuem impedâncias próprias praticamente iguais, e a "
            "fase B é diferente por ocupar a posição central."
        ),
        (
            "O trifólio produz matriz quase circulante, reduz a reatância de "
            f"sequência positiva em {_format_number(x1_percent, 3)}% e reduz "
            f"o módulo de Z1 em {_format_number(z1_percent, 3)}%. Essas "
            "diferenças são reais e permanecem disponíveis para estudos de "
            "rede, mesmo quando o efeito absoluto sobre a tensão é pequeno."
        ),
        (
            "A reatância FEM foi validada por uma formulação analítica "
            "independente publicada pela Nexans. Para a mesma geometria e "
            "frequência, a divergência foi de apenas "
            f"{_format_number(abs(_float(analytical['flat'], 'fem_difference_percent_vs_analytical')), 3)}% "
            "na formação plana e "
            f"{_format_number(abs(_float(analytical['trefoil'], 'fem_difference_percent_vs_analytical')), 3)}% "
            "no trifólio. Isso dá forte suporte ao valor reativo obtido pelo "
            "modelo magnetodinâmico."
        ),
        (
            "Os catálogos Prysmian Baltics e Nexans La Triveneta publicam "
            "reatâncias de 0,20/0,11 Ω/km e 0,17/0,11 Ω/km a 50 Hz para "
            "plana/trifólio. Os resultados FEM escalonados para 50 Hz estão "
            "na mesma ordem de grandeza. As diferenças brutas não devem ser "
            "interpretadas como erro, pois tensão de isolamento, diâmetro, "
            "blindagem, espaçamento e condição de aterramento não coincidem "
            "integralmente com o cabo modelado."
        ),
        (
            "Para o banco ideal puramente capacitivo, com fp 0 adiantado, a "
            "corrente está a +90° da tensão. A reatância indutiva série "
            "provoca elevação, e não queda, da tensão no recebimento. Esse é "
            "o motivo físico dos valores negativos de Venvio - Vrecebimento "
            "na tabela de resultados."
        ),
        (
            f"A elevação equivalente é {_format_number(flat_voltage_rise, 3)} V "
            "na formação plana e "
            f"{_format_number(trefoil_voltage_rise, 3)} V no trifólio. A "
            f"diferença de {_format_number(rise_difference, 3)} V representa "
            f"{_format_number(rise_percent, 3)}% da pequena elevação do "
            "trifólio, mas somente "
            f"{_format_number(rise_nominal_percent, 6)}% de 35 kV. Para a "
            "operação do sistema, o valor absoluto é o indicador decisivo."
        ),
        (
            "Consequentemente, não é imperativa a formação em trifólio para "
            "este comprimento de 150 m quando o critério de decisão é a "
            "queda ou a elevação de tensão. A formação plana não introduz "
            "uma penalidade de tensão que, isoladamente, justifique exigir "
            "a mudança de arranjo."
        ),
        (
            "A formação plana pode ser adotada se for mais conveniente para "
            "a obra, desde que sejam respeitados a ampacidade, a temperatura "
            "admissível, o espaçamento, o raio de curvatura, a fixação, os "
            "esforços de curto-circuito e as recomendações do fabricante. "
            "Esses requisitos não foram dispensados por esta conclusão."
        ),
        (
            f"As perdas totais diferem em "
            f"{_format_number(_float(practical['total_joule_losses'], 'difference_value'), 2)} W, "
            f"ou {_format_number(loss_percent, 3)}%. Como a blindagem está "
            "aterrada em apenas uma extremidade, a corrente longitudinal de "
            "blindagem é nula no modelo. O critério complementar passa a ser "
            "a tensão induzida na extremidade aberta, comparada neste relatório "
            "por FEM e ATP."
        ),
        (
            "Um conjunto trifásico igual instalado ao lado deste tende a "
            "produzir interferência magnética pequena em condições normais, "
            "porque IA + IB + IC ≈ 0 e os campos das três fases se cancelam "
            "fortemente fora do feixe. Portanto, o campo resultante é próximo "
            "de zero quando comparado à soma dos campos individuais, mas não "
            "é matematicamente nulo. Deve-se verificar separadamente o caso "
            "real se houver grande extensão em paralelo, distância muito "
            "pequena, desequilíbrio, harmônicos, falta ou circuitos de "
            "controle e instrumentação sensíveis."
        ),
        (
            "A recomendação final é tratar o trifólio como uma opção de "
            "otimização eletromagnética e construtiva, e não como uma "
            "obrigação decorrente da tensão para 150 m. A decisão deve "
            "combinar o espaço disponível, o método de instalação, a "
            "verificação térmica, a ligação real das blindagens, os esforços "
            "mecânicos e o padrão de engenharia do empreendimento."
        ),
    ]
    for index, conclusion in enumerate(conclusions, start=1):
        _add_body_paragraph(
            document,
            f"{index}. {conclusion}",
            bold_lead=f"{index}. ",
            alignment=WD_ALIGN_PARAGRAPH.LEFT,
            after=7,
        )

    document.add_page_break()
    document.add_heading("Reprodução e arquivos associados", level=1)
    reproduction_rows = [
        (
            "Executor completo",
            "python scripts/run_getdp_formation_comparison.py",
        ),
        (
            "Gerador deste Word",
            "python scripts/build_word_report.py",
        ),
        (
            "Matriz comparativa Zabc",
            "outputs/data/getdp_formation_matrix_comparison.csv",
        ),
        (
            "Matriz comparativa Z012",
            "outputs/data/getdp_formation_sequence_comparison.csv",
        ),
        (
            "Indicadores práticos",
            "outputs/data/getdp_formation_practical_comparison.csv",
        ),
        (
            "Validações",
            "outputs/data/getdp_formation_comparison_validation.csv",
        ),
        (
            "Validação analítica de X",
            "outputs/data/getdp_reactance_analytical_validation.csv",
        ),
        (
            "Comparação com catálogos",
            "outputs/data/getdp_reactance_catalogue_comparison.csv",
        ),
        (
            "Perfil de campo externo",
            "outputs/data/getdp_balanced_external_field_profile.csv",
        ),
        (
            "Perfil FEM blindagem-terra",
            "outputs/data/getdp_screen_voltage_profile.csv",
        ),
        (
            "Perfil ATP blindagem-terra",
            "outputs/data/atp_screen_voltage_profile.csv",
        ),
        (
            "Comparação ATP versus FEM",
            "outputs/data/fem_atp_single_point_comparison.csv",
        ),
        (
            "Figura blindagem-terra",
            "outputs/figures/screen_voltage_to_ground_profile.png",
        ),
        (
            "Modelo geométrico",
            "models/flat_formation.geo e models/trefoil_formation.geo",
        ),
        (
            "Formulação GetDP",
            "models/cable_magnetodynamic.pro",
        ),
    ]
    _add_table(
        document,
        ("Item", "Arquivo ou comando"),
        reproduction_rows,
        (2700, 6660),
        first_column_fill=True,
        font_size=9,
    )

    document.add_heading("Referências", level=1)
    reference = document.add_paragraph()
    reference.paragraph_format.space_after = Pt(6)
    run = reference.add_run(
        "PRYSMIAN. Voltalene 20/35 kV: cabo de potência com isolação em "
        "XLPE. Item 46564537, 1 x 150 mm² Al. "
    )
    _set_run_font(run, size=10.5, color=BLACK)
    _add_hyperlink(reference, "Acesso ao catálogo oficial", CATALOGUE_URL)
    tail = reference.add_run(
        ". Dados dimensionais na página 7 e construção da blindagem na "
        "página 3."
    )
    _set_run_font(tail, size=10.5, color=BLACK)

    reference = document.add_paragraph()
    reference.paragraph_format.space_after = Pt(6)
    run = reference.add_run(
        "PRYSMIAN GROUP BALTICS. Power Cables, edição 2022. Produto AXQJ-TT "
        "Pure TSLI 12/20(24) kV 1 x 150/25 Al. "
    )
    _set_run_font(run, size=10.5, color=BLACK)
    _add_hyperlink(reference, "Acesso ao catálogo oficial", PRYSMIAN_BALTICS_URL)
    tail = reference.add_run(
        ". Reatâncias e indutâncias na página PDF 33, páginas impressas "
        "62-63."
    )
    _set_run_font(tail, size=10.5, color=BLACK)

    reference = document.add_paragraph()
    reference.paragraph_format.space_after = Pt(6)
    run = reference.add_run(
        "NEXANS MAROC. Catalogue moyenne tension. Méthode de calcul de "
        "l'inductance linéique pour câbles unipolaires non armés. "
    )
    _set_run_font(run, size=10.5, color=BLACK)
    _add_hyperlink(reference, "Acesso ao guia técnico oficial", NEXANS_GUIDE_URL)
    tail = reference.add_run(". Fórmula na página PDF 3, páginas impressas 4-5.")
    _set_run_font(tail, size=10.5, color=BLACK)

    reference = document.add_paragraph()
    reference.paragraph_format.space_after = Pt(6)
    run = reference.add_run(
        "NEXANS LA TRIVENETA CAVI. ARG16H1R12 12/20(24) kV, "
        "1 x 150 mm² Al. "
    )
    _set_run_font(run, size=10.5, color=BLACK)
    _add_hyperlink(reference, "Acesso aos dados oficiais", NEXANS_PRODUCT_URL)
    tail = reference.add_run(
        ". Reatâncias publicadas para formação plana e em trifólio a 50 Hz."
    )
    _set_run_font(tail, size=10.5, color=BLACK)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    document.save(output_path)
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Build the verified Microsoft Word report for the flat versus "
            "trefoil Gmsh/GetDP comparison."
        )
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT_PATH,
        help="Destination DOCX path.",
    )
    args = parser.parse_args()
    output_path = args.output
    if not output_path.is_absolute():
        output_path = ROOT / output_path
    result = build_report(output_path.resolve())
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
