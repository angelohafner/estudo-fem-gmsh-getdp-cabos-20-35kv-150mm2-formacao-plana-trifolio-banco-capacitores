# Comparacao entre formacao plana e trifolio

## Resumo

Foram executados dois modelos magnetodinamicos 2D nativos em Gmsh/GetDP para
tres cabos Prysmian Voltalene 20/35 kV, aluminio, 1x150 mm2, codigo 46564537.
As blindagens equivalentes de 6 mm2 de cobre foram modeladas com corrente
longitudinal nula, representando aterramento em apenas uma extremidade. A
frequencia foi 60 Hz e a temperatura eletrica foi 90 C.

Fonte: [catalogo oficial Prysmian](https://latam.prysmian.com/sites/latam.prysmian.com/files/media/documents/MV_003_02_PT_Voltalene_XLPE_90.pdf).

| Formacao   |   R1 (ohm/km) |   X1 (ohm/km) |   Modulo Z1 (ohm/km) |   Maior Iblind/Ifase |    Nos |   Triangulos |
|:-----------|--------------:|--------------:|---------------------:|---------------------:|-------:|-------------:|
| flat       |      0.265023 |      0.167384 |             0.313456 |                    0 | 149921 |       299724 |
| trefoil    |      0.265035 |      0.150071 |             0.304573 |                    0 | 148582 |       297046 |

O trifolio reduz principalmente X1, pois iguala as distancias mutuas entre as
tres fases. R1 muda pouco: material, secao, comprimento e temperatura sao os
mesmos, e a pequena diferenca vem das correntes induzidas e das perdas nas
blindagens.

## Impedancia por fase e de sequencia

| Formacao   | Fase   |   Rop (ohm/km) |   Xop (ohm/km) |   Modulo Zop (ohm/km) |
|:-----------|:-------|---------------:|---------------:|----------------------:|
| flat       | A      |       0.310067 |       0.175617 |              0.356346 |
| flat       | B      |       0.26503  |       0.150156 |              0.30461  |
| flat       | C      |       0.219973 |       0.176379 |              0.281954 |
| trefoil    | A      |       0.265036 |       0.150071 |              0.304575 |
| trefoil    | B      |       0.265033 |       0.150072 |              0.304572 |
| trefoil    | C      |       0.265035 |       0.15007  |              0.304573 |

Na formacao plana, `Vfase/Ifase` nao e igual nas tres fases porque as distancias
mutuas e os acoplamentos com as blindagens nao sao ciclicamente simetricos. A
fase B ocupa a posicao central, enquanto A e C ocupam as extremidades. Esses
valores sao impedancias operacionais para a excitacao trifasica equilibrada,
e nao tres impedancias de sequencia positiva.

Por definicao, a impedancia de sequencia positiva e unica:

`Z1 = V1 / I1`

Ela e obtida aplicando a transformacao de componentes simetricas aos tres
fasores calculados. Para o trifolio, a simetria geometrica faz as impedancias
operacionais das fases praticamente coincidirem.

## Malha

Os condutores e as blindagens usam alvo de 0,10 mm. Isolacao e cobertura usam
0,25 mm. A blindagem equivalente tem 0,5 mm de espessura radial, portanto recebe
cinco elementos atraves da espessura. O ar cresce de 0,5 mm perto dos cabos ate
55 mm na fronteira distante.

| Formacao   |   h cond medio (mm) |   h cond p95 (mm) |   h blind medio (mm) |   h blind p95 (mm) |   h camadas medio (mm) |   h camadas p95 (mm) |   Aspecto p95 |   Aspecto max |
|:-----------|--------------------:|------------------:|---------------------:|-------------------:|-----------------------:|---------------------:|--------------:|--------------:|
| flat       |            0.100308 |          0.100479 |             0.103092 |           0.116713 |               0.243727 |             0.277174 |       1.23806 |       2.23092 |
| trefoil    |            0.100302 |          0.100406 |             0.103164 |           0.1172   |               0.24371  |             0.27719  |       1.23707 |       2.23237 |

## Convergencia

| Formacao   | Estudo       | Parametro           |    Nos |   R1 (ohm/km) |   X1 (ohm/km) |   Delta modulo Z1 (%) | Referencia   |
|:-----------|:-------------|:--------------------|-------:|--------------:|--------------:|----------------------:|:-------------|
| flat       | mesh         | h_metal_mm=0.150    | 107785 |      0.265034 |      0.167385 |            0.00416775 | mesh_fine    |
| flat       | mesh         | h_metal_mm=0.100    | 149921 |      0.265023 |      0.167384 |            0.0011223  | mesh_fine    |
| flat       | mesh         | h_metal_mm=0.075    | 208151 |      0.265019 |      0.167384 |            0          | mesh_fine    |
| flat       | outer_domain | outer_radius_m=0.75 | 149387 |      0.265022 |      0.167289 |            0.027507   | domain_large |
| flat       | outer_domain | outer_radius_m=1.00 | 149921 |      0.265023 |      0.167384 |            0.0111019  | domain_large |
| flat       | outer_domain | outer_radius_m=1.50 | 151482 |      0.265024 |      0.167448 |            0          | domain_large |
| trefoil    | mesh         | h_metal_mm=0.150    | 106341 |      0.265046 |      0.150072 |            0.00438612 | mesh_fine    |
| trefoil    | mesh         | h_metal_mm=0.100    | 148582 |      0.265035 |      0.150071 |            0.00118272 | mesh_fine    |
| trefoil    | mesh         | h_metal_mm=0.075    | 206801 |      0.265031 |      0.150071 |            0          | mesh_fine    |
| trefoil    | outer_domain | outer_radius_m=0.75 | 148087 |      0.265034 |      0.150025 |            0.0133936  | domain_large |
| trefoil    | outer_domain | outer_radius_m=1.00 | 148582 |      0.265035 |      0.150071 |            0.00567701 | domain_large |
| trefoil    | outer_domain | outer_radius_m=1.50 | 150163 |      0.265036 |      0.150105 |            0          | domain_large |

A diferenca maxima da malha nominal em relacao a malha fina foi
0.001183%. A diferenca maxima do raio nominal de 1,0 m em
relacao ao raio de 1,5 m foi 0.011102%.

## Queda de tensao em 150 m

A queda exata foi calculada em dominio de fases:

`Vs_abc - Vr_abc = L Zabc Iabc`

Tambem foi conferida pela aproximacao equilibrada:

`DeltaV_LL = sqrt(3) I L (R1 cos(phi) + X1 sin(phi))`

|   I (A) |   fp |   Queda plana (V) |   Queda trifolio (V) |   Diferenca (V) |   Diferenca / queda plana (%) |   Diferenca / 35 kV (%) | Criterio duplo   |
|--------:|-----:|------------------:|---------------------:|----------------:|------------------------------:|------------------------:|:-----------------|
|     100 |  1   |           6.88578 |              6.88603 |    -0.000248282 |                   -0.00360572 |            -7.09e-07    | sim              |
|     200 |  1   |          13.7721  |             13.7725  |    -0.00037908  |                   -0.00275252 |            -1.083e-06   | sim              |
|     300 |  1   |          20.659   |             20.6594  |    -0.000392462 |                   -0.00189972 |            -1.121e-06   | sim              |
|     100 |  0.9 |           8.09255 |              7.89675 |     0.1958      |                    2.41951    |             0.000559429 | nao              |
|     200 |  0.9 |          16.1851  |             15.7935  |     0.391628    |                    2.41968    |             0.00111894  | nao              |
|     300 |  0.9 |          24.2778  |             23.6903  |     0.587484    |                    2.41984    |             0.00167853  | nao              |
|     100 |  0.8 |           8.11767 |              7.84804 |     0.26963     |                    3.32152    |             0.000770372 | nao              |
|     200 |  0.8 |          16.2354  |             15.6961  |     0.539255    |                    3.32148    |             0.00154073  | nao              |
|     300 |  0.8 |          24.3531  |             23.5442  |     0.808874    |                    3.32145    |             0.00231107  | nao              |

No exemplo de 300 A e fator de potencia 0,9, a diferenca entre as formacoes e
0.587484 V, equivalente a
0.001678526% de 35 kV e a
2.419844% da propria
queda no cabo plano.

Portanto, a diferenca e desprezivel quando avaliada contra a tensao do sistema:
fica muito abaixo de 0,1% de 35 kV. Ela nao e sempre inferior a 1% da propria
queda do cabo, pois o trifolio reduz de modo perceptivel a parcela reativa,
especialmente com fator de potencia indutivo. A queda total ja e pequena por
causa do trecho curto de 150 m e da tensao elevada do sistema.

Este estudo mantem a mesma temperatura nos dois arranjos. Diferencas termicas
de ampacidade nao foram modeladas. Em instalacao real, o trifolio pode ter
dissipacao termica diferente e operar a outra temperatura, alterando R1.

## Arquivos nativos

- `models/flat_formation.geo`
- `models/trefoil_formation.geo`
- `models/cable_geometry_common.geo`
- `models/cable_magnetodynamic.pro`
- `outputs/mesh/flat_formation.msh`
- `outputs/mesh/trefoil_formation.msh`
- `outputs/getdp/flat_nominal/result.res`
- `outputs/getdp/trefoil_nominal/result.res`

GetDP utilizado: 4.0.0-git-8850e98c, snapshot oficial de 2026.

## Reproducao

Execute:

`python scripts/run_getdp_comparison.py`

Os logs completos de Gmsh e GetDP permanecem em cada pasta de caso dentro de
`outputs/getdp/`.
