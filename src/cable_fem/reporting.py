from __future__ import annotations

from pathlib import Path
from typing import Mapping

import pandas as pd

from cable_fem.fem import HarmonicSolution
from cable_fem.models import SystemSpec
from cable_fem.results import CaseResults


CATALOGUE_URL = (
    "https://latam.prysmian.com/sites/latam.prysmian.com/files/media/"
    "documents/MV_003_02_PT_Voltalene_XLPE_90.pdf"
)


def _phasor_text(value: complex, scale: float = 1.0) -> str:
    scaled = value * scale
    sign = "+" if scaled.imag >= 0.0 else "-"
    return f"{scaled.real:.6f} {sign} j{abs(scaled.imag):.6f}"


def _markdown_table(dataframe: pd.DataFrame) -> str:
    if dataframe.empty:
        return "_Sem dados._"
    return dataframe.to_markdown(index=False)


def write_engineering_report(
    output_path: Path,
    system: SystemSpec,
    case_results: Mapping[str, CaseResults],
    solutions: Mapping[str, HarmonicSolution],
    sensitivity: pd.DataFrame,
    validation: pd.DataFrame,
    method_comparison: pd.DataFrame,
) -> None:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    dc_20 = case_results["dc_20c"]
    ac_20 = case_results["ac_20c"]
    ac_90 = case_results["ac_90c"]
    ac_solution = solutions["ac_20c"]

    case_table = pd.DataFrame(
        [
            {
                "Caso": "DC, 20 C",
                "R (ohm/km)": f"{dc_20.resistance_ohm_per_km:.6f}",
                "X (ohm/km)": f"{dc_20.reactance_ohm_per_km:.6f}",
                "Modulo Z (ohm/km)": (
                    f"{dc_20.impedance_magnitude_ohm_per_km:.6f}"
                ),
            },
            {
                "Caso": "60 Hz, 20 C",
                "R (ohm/km)": f"{ac_20.resistance_ohm_per_km:.6f}",
                "X (ohm/km)": f"{ac_20.reactance_ohm_per_km:.6f}",
                "Modulo Z (ohm/km)": (
                    f"{ac_20.impedance_magnitude_ohm_per_km:.6f}"
                ),
            },
            {
                "Caso": "60 Hz, 90 C",
                "R (ohm/km)": f"{ac_90.resistance_ohm_per_km:.6f}",
                "X (ohm/km)": f"{ac_90.reactance_ohm_per_km:.6f}",
                "Modulo Z (ohm/km)": (
                    f"{ac_90.impedance_magnitude_ohm_per_km:.6f}"
                ),
            },
        ]
    )

    phase_rows = []
    for phase, impedance in ac_20.phase_impedances_ohm_per_m.items():
        phase_rows.append(
            {
                "Fase": phase,
                "Zfase (ohm/km)": _phasor_text(impedance, 1000.0),
                "Modulo Zfase (ohm/km)": (
                    f"{abs(impedance) * 1000.0:.6f}"
                ),
            }
        )
    phase_table = pd.DataFrame(phase_rows)

    screen_rows = []
    for region_name, current in ac_solution.screen_currents_a.items():
        screen_rows.append(
            {
                "Blindagem": region_name,
                "I (A por 1 A de fase)": _phasor_text(current),
                "|I|/|Ifase| (%)": f"{abs(current) * 100.0:.4f}",
                "Perda (W/m)": (
                    f"{ac_solution.screen_losses_w_per_m[region_name]:.9f}"
                ),
            }
        )
    screen_table = pd.DataFrame(screen_rows)

    sensitivity_view = sensitivity[
        [
            "study",
            "parameter",
            "nodes",
            "resistance_ohm_per_km",
            "reactance_ohm_per_km",
            "impedance_delta_percent",
        ]
    ].copy()
    sensitivity_view.columns = [
        "Estudo",
        "Parametro",
        "Nos",
        "R (ohm/km)",
        "X (ohm/km)",
        "Delta modulo Z (%)",
    ]
    for column in (
        "R (ohm/km)",
        "X (ohm/km)",
        "Delta modulo Z (%)",
    ):
        sensitivity_view[column] = sensitivity_view[column].map(
            lambda value: f"{float(value):.6f}"
        )

    validation_view = validation[["check", "value", "limit", "passed"]].copy()
    validation_view.columns = ["Verificacao", "Valor", "Limite", "Aprovado"]
    validation_view["Aprovado"] = validation_view["Aprovado"].map(
        lambda value: "sim" if bool(value) else "nao"
    )
    comparison_view = method_comparison.copy()
    if not comparison_view.empty:
        comparison_view.columns = [
            "Metodo",
            "R1 (ohm/km)",
            "X1 (ohm/km)",
            "Modulo Z1 (ohm/km)",
            "Delta modulo Z1 vs. FEM (%)",
        ]
        for column in comparison_view.columns[1:]:
            comparison_view[column] = comparison_view[column].map(
                lambda value: f"{float(value):.6f}"
            )

    report = f"""# Relatorio de impedancia distribuida de cabos 20/35 kV

## Resumo executivo

Foi modelado um circuito trifasico com tres cabos unipolares de aluminio de
150 mm2, um por fase, na sequencia plana `A-B-C`. Os cabos possuem diametro
externo de 39,0 mm e foram posicionados com folga de 1,0 mm, resultando em
passo entre centros de 40,0 mm. As blindagens metalicas foram consideradas
aterradas em ambas as extremidades.

Para 60 Hz e 20 C, a impedancia distribuida de sequencia positiva calculada e:

`Z1 = {_phasor_text(ac_20.positive_sequence_impedance_ohm_per_m, 1000.0)} ohm/km`

O modulo e `{ac_20.impedance_magnitude_ohm_per_km:.6f} ohm/km`, com angulo de
`{ac_20.impedance_angle_deg:.4f} graus`.

## Cabo selecionado e fonte

Produto selecionado: **{system.cable.product_name}**, codigo
**{system.cable.part_number}**.

Fonte primaria: Prysmian, catalogo oficial *Voltalene - Cabos de media tensao*,
documento `MV_003_02_PT_Voltalene_XLPE_90`.

- [Catalogo oficial Prysmian]({CATALOGUE_URL})
- Copia local: `docs/sources/prysmian_voltalene_20_35kv.pdf`
- Construcao e blindagem de cobre de 6 mm2: pagina 3 do PDF.
- Linha do cabo de aluminio 20/35 kV, 150 mm2, codigo 46564537: pagina 7.

| Grandeza de catalogo | Valor |
|---|---:|
| Tensao de isolamento | 20/35 kV |
| Secao nominal do condutor | 150 mm2 |
| Diametro do condutor | 14,0 mm |
| Espessura nominal da isolacao XLPE | 8,8 mm |
| Diametro sobre a isolacao | 33,1 mm |
| Diametro externo | 39,0 mm |
| Blindagem metalica | fios de cobre nu, 6 mm2 |
| Resistencia DC a 20 C | 0,206 ohm/km |
| Massa aproximada | 1500 kg/km |

## Modelo numerico

O dominio bidimensional usa potencial vetor magnetico axial complexo,
`A = Az(x,y) ez`, com convencao fasorial `exp(j omega t)`. Em cada regiao
condutora:

`Jz = sigma (Ck - j omega Az)`.

A forma fraca resolvida e:

`int(nu grad(Az).grad(w)) + j omega int(sigma Az w)
 - sum(Ck int(sigma w)) = 0`.

As correntes RMS impostas foram `IA = 1 ang 0 A`, `IB = 1 ang -120 A` e
`IC = 1 ang +120 A`. Como o sistema e linear, a impedancia independe da
amplitude escolhida. Para cada blindagem aterrada nas duas extremidades,
adotou-se gradiente longitudinal de tensao nulo, `Cscreen = 0`; sua corrente
surge por inducao.

A blindagem de fios foi homogeneizada como um anel continuo de 0,5 mm. A
condutividade do anel foi ajustada para preservar exatamente a condutancia
axial dos 6 mm2 de cobre. A condutividade do aluminio foi calibrada pelo
valor de resistencia DC do catalogo. O ar, XLPE e cobertura foram tratados
como regioes nao condutoras e com permeabilidade relativa unitaria.

A geometria e a malha foram geradas com Gmsh 4.15.2. O sistema harmonico foi
montado com elementos triangulares lineares e resolvido em Python com
matrizes esparsas SciPy. O executavel GetDP nao estava instalado neste
ambiente; portanto, nenhum resultado foi atribuido ao GetDP.

## Resultados

{_markdown_table(case_table)}

A formacao plana nao transposta produz pequenas diferencas entre as tensoes
longitudinais das fases. A grandeza recomendada para o circuito equilibrado e
a componente de sequencia positiva apresentada acima.

{_markdown_table(phase_table)}

## Blindagens aterradas em ambas as extremidades

{_markdown_table(screen_table)}

A maior corrente de blindagem foi
`{ac_20.maximum_screen_current_ratio * 100.0:.4f}%` da corrente de fase. Para
a normalizacao de 1 A por fase, as perdas totais foram
`{ac_20.conductor_losses_w_per_m:.9f} W/m` nos condutores e
`{ac_20.screen_losses_w_per_m:.9f} W/m` nas blindagens.

## Sensibilidade numerica

{_markdown_table(sensitivity_view)}

`Delta |Z|` e calculado em relacao ao caso nominal com raio externo de 1,0 m
e escala de malha 1,0.

## Validacao

{_markdown_table(validation_view)}

### Comparacao independente com ATP/EMTP

{_markdown_table(comparison_view)}

O ATP usa a rotina `CABLE PARAMETERS`, solo homogeneo de 100 ohm.m e
profundidade de 1,0 m, enquanto o FEM usa dominio de ar com fronteira magnetica
afastada. A proximidade dos valores de sequencia positiva e uma verificacao
cruzada, nao uma identidade entre os modelos.

Todos os testes automatizados do nucleo devem ser executados com
`python -m pytest -v`. Os arquivos `outputs/data/validation.csv` e
`outputs/data/sensitivity.csv` preservam os valores numericos completos.

## Limites de aplicacao

- Modelo 2D de cabos retos, paralelos e infinitamente longos.
- Sem terminacoes, transposicao, cross-bonding, armadura ou helicidade dos fios.
- Solo e caminho detalhado de retorno pela terra nao foram modelados.
- A blindagem e um anel equivalente, nao fios discretos.
- O resultado principal e a impedancia serie de sequencia positiva para
  operacao trifasica equilibrada.
- Estudos de sequencia zero exigem modelo explicito de solo e retorno.

## Arquivos reproduziveis

- Configuracao: `config/cable_system.yaml`
- Malha nominal: `outputs/mesh/flat_cables.msh`
- Tabelas: `outputs/data/*.csv`
- Resultado FEM estruturado: `outputs/data/fem_study_results.json`
- Comparacao FEM/ATP: `outputs/data/fem_atp_comparison.csv`
- Figuras: `outputs/figures/*.png`
- Grafico interativo: `outputs/figures/impedance_summary.html`
"""
    output_path.write_text(report, encoding="utf-8")
