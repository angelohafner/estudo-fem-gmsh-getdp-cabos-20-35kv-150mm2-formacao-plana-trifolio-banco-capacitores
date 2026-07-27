# Comparacao entre formacao plana e trifolio

## Resumo

Foram executados dois modelos magnetodinamicos 2D nativos em Gmsh/GetDP para
tres cabos Prysmian Voltalene 20/35 kV, aluminio, 1x150 mm2, codigo 46564537.
As blindagens equivalentes de 6 mm2 de cobre foram aterradas nas duas
extremidades. A frequencia foi 60 Hz e a temperatura eletrica foi 20 C.

Fonte: [catalogo oficial Prysmian](https://latam.prysmian.com/sites/latam.prysmian.com/files/media/documents/MV_003_02_PT_Voltalene_XLPE_90.pdf).

| Formacao   |   R1 (ohm/km) |   X1 (ohm/km) |   Modulo Z1 (ohm/km) |   Maior Iblind/Ifase |   Nos |   Triangulos |
|:-----------|--------------:|--------------:|---------------------:|---------------------:|------:|-------------:|
| flat       |      0.210029 |      0.167002 |             0.268331 |            0.0369051 | 85483 |       170848 |
| trefoil    |      0.208648 |      0.149824 |             0.256868 |            0.0226605 | 85248 |       170378 |

O trifolio reduz principalmente X1, pois iguala as distancias mutuas entre as
tres fases. R1 muda pouco: material, secao, comprimento e temperatura sao os
mesmos, e a pequena diferenca vem das correntes induzidas e das perdas nas
blindagens.

## Impedancia por fase e de sequencia

| Formacao   | Fase   |   Rop (ohm/km) |   Xop (ohm/km) |   Modulo Zop (ohm/km) |
|:-----------|:-------|---------------:|---------------:|----------------------:|
| flat       | A      |       0.252525 |       0.17016  |              0.304505 |
| flat       | B      |       0.212688 |       0.148597 |              0.259456 |
| flat       | C      |       0.164874 |       0.182247 |              0.245759 |
| trefoil    | A      |       0.208648 |       0.149821 |              0.256866 |
| trefoil    | B      |       0.20865  |       0.149825 |              0.256871 |
| trefoil    | C      |       0.208646 |       0.149827 |              0.256868 |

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
1,0 mm. A blindagem equivalente tem 0,5 mm de espessura radial, portanto recebe
cinco elementos atraves da espessura. O ar cresce de 2 mm perto dos cabos ate
55 mm na fronteira distante.

| Formacao   |   h cond medio (mm) |   h cond p95 (mm) |   h blind medio (mm) |   h blind p95 (mm) |   h camadas medio (mm) |   h camadas p95 (mm) |   Aspecto p95 |   Aspecto max |
|:-----------|--------------------:|------------------:|---------------------:|-------------------:|-----------------------:|---------------------:|--------------:|--------------:|
| flat       |            0.100308 |          0.100479 |             0.103092 |           0.116713 |               0.593592 |              1.12415 |       1.48807 |       4.95147 |
| trefoil    |            0.100302 |          0.100406 |             0.103164 |           0.1172   |               0.592915 |              1.11922 |       1.49394 |       4.95147 |

## Convergencia

| Formacao   | Estudo       | Parametro           |    Nos |   R1 (ohm/km) |   X1 (ohm/km) |   Delta modulo Z1 (%) | Referencia   |
|:-----------|:-------------|:--------------------|-------:|--------------:|--------------:|----------------------:|:-------------|
| flat       | mesh         | h_metal_mm=0.150    |  43732 |      0.210038 |      0.167006 |           0.00445928  | mesh_fine    |
| flat       | mesh         | h_metal_mm=0.100    |  85483 |      0.210029 |      0.167002 |           0.000894168 | mesh_fine    |
| flat       | mesh         | h_metal_mm=0.075    | 143963 |      0.210026 |      0.167002 |           0           | mesh_fine    |
| flat       | outer_domain | outer_radius_m=0.75 |  84926 |      0.210021 |      0.166906 |           0.039585    | domain_large |
| flat       | outer_domain | outer_radius_m=1.00 |  85483 |      0.210029 |      0.167002 |           0.0150062   | domain_large |
| flat       | outer_domain | outer_radius_m=1.50 |  87022 |      0.210033 |      0.167061 |           0           | domain_large |
| trefoil    | mesh         | h_metal_mm=0.150    |  43486 |      0.208656 |      0.149828 |           0.00451507  | mesh_fine    |
| trefoil    | mesh         | h_metal_mm=0.100    |  85248 |      0.208648 |      0.149824 |           0.00109193  | mesh_fine    |
| trefoil    | mesh         | h_metal_mm=0.075    | 143685 |      0.208645 |      0.149824 |           0           | mesh_fine    |
| trefoil    | outer_domain | outer_radius_m=0.75 |  84718 |      0.208644 |      0.149778 |           0.0196619   | domain_large |
| trefoil    | outer_domain | outer_radius_m=1.00 |  85248 |      0.208648 |      0.149824 |           0.00803184  | domain_large |
| trefoil    | outer_domain | outer_radius_m=1.50 |  86779 |      0.20865  |      0.149856 |           0           | domain_large |

A diferenca maxima da malha nominal em relacao a malha fina foi
0.001092%. A diferenca maxima do raio nominal de 1,0 m em
relacao ao raio de 1,5 m foi 0.015006%.

## Queda de tensao em 150 m

A queda exata foi calculada em dominio de fases:

`Vs_abc - Vr_abc = L Zabc Iabc`

Tambem foi conferida pela aproximacao equilibrada:

`DeltaV_LL = sqrt(3) I L (R1 cos(phi) + X1 sin(phi))`

|   I (A) |   fp |   Queda plana (V) |   Queda trifolio (V) |   Diferenca (V) |   Diferenca / queda plana (%) |   Diferenca / 35 kV (%) | Criterio duplo   |
|--------:|-----:|------------------:|---------------------:|----------------:|------------------------------:|------------------------:|:-----------------|
|     100 |  1   |           5.45699 |              5.42105 |       0.0359454 |                      0.658703 |             0.000102701 | sim              |
|     200 |  1   |          10.9145  |             10.8425  |       0.0720072 |                      0.659737 |             0.000205735 | sim              |
|     300 |  1   |          16.3726  |             16.2644  |       0.108185  |                      0.66077  |             0.000309101 | sim              |
|     100 |  0.9 |           6.80233 |              6.57549 |       0.226845  |                      3.33482  |             0.00064813  | nao              |
|     200 |  0.9 |          13.6047  |             13.151   |       0.453732  |                      3.3351   |             0.00129638  | nao              |
|     300 |  0.9 |          20.4072  |             19.7266  |       0.680659  |                      3.33538  |             0.00194474  | nao              |
|     100 |  0.8 |           6.96868 |              6.67219 |       0.29648   |                      4.25447  |             0.000847087 | nao              |
|     200 |  0.8 |          13.9374  |             13.3444  |       0.592973  |                      4.25456  |             0.00169421  | nao              |
|     300 |  0.8 |          20.9061  |             20.0166  |       0.889478  |                      4.25464  |             0.00254136  | nao              |

No exemplo de 300 A e fator de potencia 0,9, a diferenca entre as formacoes e
0.680659 V, equivalente a
0.001944740% de 35 kV e a
3.335381% da propria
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
