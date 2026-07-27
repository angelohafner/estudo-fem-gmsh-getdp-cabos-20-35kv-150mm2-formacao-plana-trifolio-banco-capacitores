# Matriz de impedancias de fase com blindagens aterradas

## Objetivo

Este estudo evolui o modelo magnetodinamico 2D Gmsh/GetDP para separar
impedancias proprias e mutuas. Foram usados cabos Prysmian Voltalene 20/35 kV,
1x150 mm2 Al, codigo 46564537, a 60 Hz e 90 C. As blindagens equivalentes de
6 mm2 de cobre permanecem com corrente longitudinal nula, representando
aterramento em apenas uma extremidade.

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

| linha/coluna   | IA                    | IB                   | IC                    |
|:---------------|:----------------------|:---------------------|:----------------------|
| VA             | 0.264949 + j0.392219  | 0.000152 + j0.242227 | -0.000291 + j0.190211 |
| VB             | 0.000152 + j0.242227  | 0.265183 + j0.392382 | 0.000152 + j0.242225  |
| VC             | -0.000291 + j0.190211 | 0.000152 + j0.242225 | 0.264949 + j0.392214  |

## Formacao plana - Z012 (ohm/km)

| linha/coluna   | I0                    | I1                   | I2                    |
|:---------------|:----------------------|:---------------------|:----------------------|
| V0             | 0.265035 + j0.842047  | 0.014952 - j0.008890 | -0.015177 - j0.008500 |
| V1             | -0.015177 - j0.008500 | 0.265023 + j0.167384 | -0.029874 + j0.017499 |
| V2             | 0.014952 - j0.008890  | 0.030092 + j0.017123 | 0.265023 + j0.167384  |

## Formacao em trifolio - Zabc (ohm/km)

| linha/coluna   | IA                   | IB                   | IC                   |
|:---------------|:---------------------|:---------------------|:---------------------|
| VA             | 0.265181 + j0.392287 | 0.000147 + j0.242217 | 0.000146 + j0.242215 |
| VB             | 0.000147 + j0.242217 | 0.265181 + j0.392288 | 0.000146 + j0.242215 |
| VC             | 0.000146 + j0.242215 | 0.000146 + j0.242215 | 0.265181 + j0.392285 |

## Formacao em trifolio - Z012 (ohm/km)

| linha/coluna   | I0                    | I1                   | I2                    |
|:---------------|:----------------------|:---------------------|:----------------------|
| V0             | 0.265474 + j0.876718  | 0.000001 + j0.000001 | -0.000001 + j0.000001 |
| V1             | -0.000001 + j0.000001 | 0.265035 + j0.150071 | -0.000000 - j0.000000 |
| V2             | 0.000001 + j0.000001  | 0.000000 - j0.000000 | 0.265035 + j0.150071  |

## Simetria e reconstrucao

| Formacao   | Metrica                         |    Erro (%) |   Tolerancia (%) | Passou   |
|:-----------|:--------------------------------|------------:|-----------------:|:---------|
| flat       | ZAA_vs_ZCC                      | 0.000900186 |              0.1 | sim      |
| flat       | ZAB_vs_ZBC                      | 0.00071568  |              0.1 | sim      |
| flat       | ZAC_vs_ZCA                      | 0           |              0.1 | sim      |
| flat       | ZAB_vs_ZBA                      | 0           |              0.1 | sim      |
| flat       | ZBC_vs_ZCB                      | 0           |              0.1 | sim      |
| flat       | matrix_reciprocity              | 0           |              0.1 | sim      |
| flat       | Z1_matrix_vs_direct             | 0           |              0.1 | sim      |
| flat       | balanced_voltage_reconstruction | 0           |              0.1 | sim      |
| trefoil    | ZAA_vs_ZBB                      | 8.7456e-05  |              0.1 | sim      |
| trefoil    | ZBB_vs_ZCC                      | 0.000490865 |              0.1 | sim      |
| trefoil    | ZAB_vs_ZBC                      | 0.000729862 |              0.1 | sim      |
| trefoil    | ZBC_vs_ZCA                      | 9.1176e-05  |              0.1 | sim      |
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
| flat       | A      |       0.310067 |       0.175617 |              0.356346 |
| flat       | B      |       0.26503  |       0.150156 |              0.30461  |
| flat       | C      |       0.219973 |       0.176379 |              0.281954 |
| trefoil    | A      |       0.265036 |       0.150071 |              0.304575 |
| trefoil    | B      |       0.265033 |       0.150072 |              0.304572 |
| trefoil    | C      |       0.265035 |       0.15007  |              0.304573 |

## Sensibilidade ao dominio e retorno de corrente

| Formacao   |   Maior delta Zabc (%) |   Delta Z0 (%) |   Delta Z1 (%) |
|:-----------|-----------------------:|---------------:|---------------:|
| flat       |                13.8183 |        9.4463  |      0.0204074 |
| trefoil    |                11.2057 |        9.13501 |      0.0110559 |

Os elementos absolutos de Zabc apresentaram dependencia superior a 0,1% com o raio do dominio. A matriz deve ser interpretada como referenciada a fronteira Az=0; sem solo ou outro retorno explicito, ela nao e um conjunto definitivo de parametros de modo comum.

O componente de sequencia positiva e a reconstrucao do caso equilibrado sao
as verificacoes mais robustas para este modelo sem solo. Nao se deve usar Z0
ou os elementos absolutos de modo comum em estudos de aterramento sem incluir
um caminho fisico de retorno.

## Correntes nas blindagens

| Formacao   | Excitacao   |   Maior modulo Iblind (A/A) |
|:-----------|:------------|----------------------------:|
| flat       | A           |                           0 |
| flat       | B           |                           0 |
| flat       | C           |                           0 |
| trefoil    | A           |                           0 |
| trefoil    | B           |                           0 |
| trefoil    | C           |                           0 |

Os valores completos, incluindo fase, blindagem, raio de dominio e excitacao,
estao em `outputs/data/getdp_basis_screen_currents.csv`.

## Malha e condicoes de contorno

- Condutores de aluminio: alvo de 0,10 mm.
- Blindagens equivalentes: alvo de 0,10 mm.
- Isolacao e cobertura: alvo de 0,25 mm.
- Regiao de ar proxima aos cabos: alvo inicial de 0,50 mm.
- Raios externos avaliados: 0,75 m, 1,0 m e 1,5 m.
- Fronteira externa: `Az = 0`.
- Blindagens: corrente longitudinal imposta igual a zero.

## Conclusao

Na formacao plana, o resultado confirma a simetria esperada:

- `ZAA = 0.264949 + j0.392219 ohm/km`;
- `ZCC = 0.264949 + j0.392214 ohm/km`;
- erro relativo entre `ZAA` e `ZCC`: `0.000900186%`;
- `ZBB = 0.265183 + j0.392382 ohm/km`, distinto
  dos termos proprios externos.

Assim, as fases externas possuem impedancias proprias praticamente iguais.
Os valores diferentes de `VA/IA` e `VC/IC` no caso ABC sao impedancias
operacionais e resultam da combinacao dos termos proprios e mutuos.

O valor matricial de sequencia positiva e
`0.265023 + j0.167384 ohm/km` para a formacao
plana e `0.265035 + j0.150071 ohm/km` para o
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
