# Matriz de impedancias de fase com blindagens aterradas

## Objetivo

Este estudo evolui o modelo magnetodinamico 2D Gmsh/GetDP para separar
impedancias proprias e mutuas. Foram usados cabos Prysmian Voltalene 20/35 kV,
1x150 mm2 Al, codigo 46564537, a 60 Hz e 20 C. As blindagens equivalentes de
6 mm2 de cobre permanecem com gradiente longitudinal de tensao nulo,
representando ligacao solida nas duas extremidades.

Fonte: [catalogo oficial Prysmian](https://latam.prysmian.com/sites/latam.prysmian.com/files/media/documents/MV_003_02_PT_Voltalene_XLPE_90.pdf).

## Metodologia

Foram executadas tres excitacoes RMS independentes:

- A: `(IA, IB, IC) = (1, 0, 0) A`;
- B: `(IA, IB, IC) = (0, 1, 0) A`;
- C: `(IA, IB, IC) = (0, 0, 1) A`.

Os vetores de gradiente de tensao formam as colunas de `Zabc`. A transformacao
de componentes simetricas usa:

`Z012 = inverse(T) Zabc T`

com a ordem de sequencias `(0, 1, 2)`.

## Formacao plana - Zabc (ohm/km)

| linha/coluna   | IA                   | IB                   | IC                   |
|:---------------|:---------------------|:---------------------|:---------------------|
| VA             | 0.268773 + j0.376195 | 0.063561 + j0.225297 | 0.056586 + j0.174692 |
| VB             | 0.063561 + j0.225297 | 0.276248 + j0.373895 | 0.063562 + j0.225298 |
| VC             | 0.056586 + j0.174692 | 0.063562 + j0.225298 | 0.268775 + j0.376201 |

## Formacao plana - Z012 (ohm/km)

| linha/coluna   | I0                    | I1                   | I2                    |
|:---------------|:----------------------|:---------------------|:----------------------|
| V0             | 0.393738 + j0.792288  | 0.011534 - j0.012223 | -0.016352 - j0.003882 |
| V1             | -0.016352 - j0.003882 | 0.210029 + j0.167002 | -0.028803 + j0.019121 |
| V2             | 0.011534 - j0.012223  | 0.030962 + j0.015382 | 0.210029 + j0.167002  |

## Formacao em trifolio - Zabc (ohm/km)

| linha/coluna   | IA                   | IB                   | IC                   |
|:---------------|:---------------------|:---------------------|:---------------------|
| VA             | 0.275841 + j0.373224 | 0.067195 + j0.223404 | 0.067194 + j0.223403 |
| VB             | 0.067195 + j0.223404 | 0.275844 + j0.373231 | 0.067195 + j0.223406 |
| VC             | 0.067194 + j0.223403 | 0.067195 + j0.223406 | 0.275843 + j0.373231 |

## Formacao em trifolio - Z012 (ohm/km)

| linha/coluna   | I0                    | I1                    | I2                    |
|:---------------|:----------------------|:----------------------|:----------------------|
| V0             | 0.410232 + j0.820037  | -0.000001 - j0.000003 | -0.000001 - j0.000003 |
| V1             | -0.000001 - j0.000003 | 0.208648 + j0.149824  | -0.000001 - j0.000000 |
| V2             | -0.000001 - j0.000003 | 0.000001 - j0.000001  | 0.208648 + j0.149824  |

## Simetria e reconstrucao

| Formacao   | Metrica                         |    Erro (%) |   Tolerancia (%) | Passou   |
|:-----------|:--------------------------------|------------:|-----------------:|:---------|
| flat       | ZAA_vs_ZCC                      | 0.00130105  |              0.1 | sim      |
| flat       | ZAB_vs_ZBC                      | 0.000780143 |              0.1 | sim      |
| flat       | ZAC_vs_ZCA                      | 0           |              0.1 | sim      |
| flat       | ZAB_vs_ZBA                      | 0           |              0.1 | sim      |
| flat       | ZBC_vs_ZCB                      | 0           |              0.1 | sim      |
| flat       | matrix_reciprocity              | 0           |              0.1 | sim      |
| flat       | Z1_matrix_vs_direct             | 0           |              0.1 | sim      |
| flat       | balanced_voltage_reconstruction | 0           |              0.1 | sim      |
| trefoil    | ZAA_vs_ZBB                      | 0.00142704  |              0.1 | sim      |
| trefoil    | ZBB_vs_ZCC                      | 0.000159833 |              0.1 | sim      |
| trefoil    | ZAB_vs_ZBC                      | 0.000844336 |              0.1 | sim      |
| trefoil    | ZBC_vs_ZCA                      | 0.00132335  |              0.1 | sim      |
| trefoil    | matrix_reciprocity              | 0           |              0.1 | sim      |
| trefoil    | Z1_matrix_vs_direct             | 0           |              0.1 | sim      |
| trefoil    | balanced_voltage_reconstruction | 0           |              0.1 | sim      |

Na formacao plana, a simetria geometrica deve produzir `ZAA = ZCC` e
acoplamentos adjacentes equivalentes. Isso nao exige que as impedancias
operacionais `Vfase/Ifase` sejam iguais sob sequencia ABC, pois estas incluem
os termos mutuos com angulos de corrente diferentes.

## Impedancias operacionais da excitacao equilibrada

| Formacao   | Fase   |   Rop (ohm/km) |   Xop (ohm/km) |   Modulo Zop (ohm/km) |
|:-----------|:-------|---------------:|---------------:|----------------------:|
| flat       | A      |       0.252525 |       0.17016  |              0.304505 |
| flat       | B      |       0.212688 |       0.148597 |              0.259456 |
| flat       | C      |       0.164874 |       0.182247 |              0.245759 |
| trefoil    | A      |       0.208648 |       0.149821 |              0.256866 |
| trefoil    | B      |       0.20865  |       0.149825 |              0.256871 |
| trefoil    | C      |       0.208646 |       0.149827 |              0.256868 |

## Sensibilidade ao dominio e retorno de corrente

| Formacao   |   Maior delta Zabc (%) |   Delta Z0 (%) |   Delta Z1 (%) |
|:-----------|-----------------------:|---------------:|---------------:|
| flat       |                13.3864 |        8.76766 |      0.022162  |
| trefoil    |                10.8053 |        8.4379  |      0.0124858 |

Os elementos absolutos de Zabc apresentaram dependencia superior a 0,1% com o raio do dominio. A matriz deve ser interpretada como referenciada a fronteira Az=0; sem solo ou outro retorno explicito, ela nao e um conjunto definitivo de parametros de modo comum.

O componente de sequencia positiva e a reconstrucao do caso equilibrado sao
as verificacoes mais robustas para este modelo sem solo. Nao se deve usar Z0
ou os elementos absolutos de modo comum em estudos de aterramento sem incluir
um caminho fisico de retorno.

## Correntes nas blindagens

| Formacao   | Excitacao   |   Maior modulo Iblind (A/A) |
|:-----------|:------------|----------------------------:|
| flat       | A           |                    0.103709 |
| flat       | B           |                    0.103505 |
| flat       | C           |                    0.103711 |
| trefoil    | A           |                    0.103244 |
| trefoil    | B           |                    0.103247 |
| trefoil    | C           |                    0.103246 |

Os valores completos, incluindo fase, blindagem, raio de dominio e excitacao,
estao em `outputs/data/getdp_basis_screen_currents.csv`.

## Malha e condicoes de contorno

- Condutores de aluminio: alvo de 0,10 mm.
- Blindagens equivalentes: alvo de 0,10 mm.
- Isolacao e cobertura: alvo de 1,0 mm.
- Raios externos avaliados: 0,75 m, 1,0 m e 1,5 m.
- Fronteira externa: `Az = 0`.
- Blindagens: gradiente longitudinal de tensao igual a zero.

## Conclusao

Na formacao plana, o resultado confirma a simetria esperada:

- `ZAA = 0.268773 + j0.376195 ohm/km`;
- `ZCC = 0.268775 + j0.376201 ohm/km`;
- erro relativo entre `ZAA` e `ZCC`: `0.001301053%`;
- `ZBB = 0.276248 + j0.373895 ohm/km`, distinto
  dos termos proprios externos.

Assim, as fases externas possuem impedancias proprias praticamente iguais.
Os valores diferentes de `VA/IA` e `VC/IC` no caso ABC sao impedancias
operacionais e resultam da combinacao dos termos proprios e mutuos.

O valor matricial de sequencia positiva e
`0.210029 + j0.167002 ohm/km` para a formacao
plana e `0.208648 + j0.149824 ohm/km` para o
trifolio. Ambos reproduzem a solucao equilibrada direta dentro da precisao
numerica.

A matriz completa sem solo deve permanecer identificada como referenciada a
fronteira. Para estudos de sequencia zero, aterramento ou correntes de retorno,
o proximo refinamento fisico necessario e incluir explicitamente o solo e o
caminho de retorno.

## Reproducao

Execute:

`python scripts/run_getdp_matrix_study.py`

Para reutilizar solucoes existentes:

`python scripts/run_getdp_matrix_study.py --reuse-existing`
