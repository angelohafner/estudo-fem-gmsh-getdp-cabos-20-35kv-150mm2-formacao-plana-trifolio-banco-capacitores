# Ligacao Y flutuante e sequencia positiva

## Configuracao

Foram simulados os mesmos cabos Prysmian Voltalene 20/35 kV, 1x150 mm2 Al,
nas formacoes plana e trifolio, a 60 Hz e 20 C. As blindagens permanecem
aterradas nas duas extremidades. A malha usa alvo de 0,10 mm nos metais e
1,0 mm nas demais camadas.

Fonte: [catalogo oficial Prysmian](https://latam.prysmian.com/sites/latam.prysmian.com/files/media/documents/MV_003_02_PT_Voltalene_XLPE_90.pdf).

No terminal receptor, os tres condutores foram ligados a um no estrela
flutuante. Duas fontes ideais impuseram:

- `IA = 1 angulo 0 graus A`;
- `IB = 1 angulo -120 graus A`.

A corrente de C nao foi prescrita. Um ramo de retorno de tensao nula fecha o
circuito no terminal emissor, e a equacao de rede do GetDP calcula `IC`.

## Correntes calculadas

| Formacao   | Fase   |   Re(I) A |   Im(I) A |   Modulo I (A) |   Angulo (graus) |
|:-----------|:-------|----------:|----------:|---------------:|-----------------:|
| flat       | A      |       1   |  0        |              1 |                0 |
| flat       | B      |      -0.5 | -0.866025 |              1 |             -120 |
| flat       | C      |      -0.5 |  0.866025 |              1 |              120 |
| trefoil    | A      |       1   |  0        |              1 |                0 |
| trefoil    | B      |      -0.5 | -0.866025 |              1 |             -120 |
| trefoil    | C      |      -0.5 |  0.866025 |              1 |              120 |

A fase C resultou em modulo `1.000000000000 A` e angulo
`120.000000000000 graus`, conforme a KCL do no flutuante.

## Componentes simetricas

| Formacao   |   Residuo KCL (A) |   I0/I1 (%) |   I2/I1 (%) |   R1 (ohm/km) |   X1 (ohm/km) |   Modulo Z1 (ohm/km) |
|:-----------|------------------:|------------:|------------:|--------------:|--------------:|---------------------:|
| flat       |                 0 |           0 |           0 |      0.210029 |      0.167002 |             0.268331 |
| trefoil    |                 0 |           0 |           0 |      0.208648 |      0.149824 |             0.256868 |

Fasores de corrente e gradiente:

| Formacao   |   Sequencia | Corrente (A)                      | Gradiente (V/m)                   |   Modulo I (A) |   Modulo G (V/m) |
|:-----------|------------:|:----------------------------------|:----------------------------------|---------------:|-----------------:|
| flat       |           0 | -0.000000000000 - j0.000000000000 | 0.000011534059 - j0.000012223164  |              0 |      1.6806e-05  |
| flat       |           1 | 1.000000000000 + j0.000000000000  | 0.000210029097 + j0.000167001534  |              1 |      0.000268331 |
| flat       |           2 | -0.000000000000 - j0.000000000000 | 0.000030961625 + j0.000015382076  |              0 |      3.45721e-05 |
| trefoil    |           0 | 0.000000000000 - j0.000000000000  | -0.000000000682 - j0.000000003242 |              0 |      3.313e-09   |
| trefoil    |           1 | 1.000000000000 + j0.000000000000  | 0.000208647801 + j0.000149824418  |              1 |      0.000256868 |
| trefoil    |           2 | -0.000000000000 - j0.000000000000 | 0.000000000605 - j0.000000000581  |              0 |      8.39e-10    |

O valor correto de sequencia positiva e unico e foi calculado por
`Z1 = G1/I1`. Para a formacao plana:
`Z1 = 0.210029097 +
j0.167001534 ohm/km`.
Para o trifolio:
`Z1 = 0.208647801 +
j0.149824418 ohm/km`.

## Impedancias operacionais

| Formacao   | Fase   |   Rop (ohm/km) |   Xop (ohm/km) |   Modulo Zop (ohm/km) |   Angulo (graus) |
|:-----------|:-------|---------------:|---------------:|----------------------:|-----------------:|
| flat       | A      |       0.252525 |       0.17016  |              0.304505 |          33.9735 |
| flat       | B      |       0.212688 |       0.148597 |              0.259456 |          34.9406 |
| flat       | C      |       0.164874 |       0.182247 |              0.245759 |          47.8651 |
| trefoil    | A      |       0.208648 |       0.149821 |              0.256866 |          35.6804 |
| trefoil    | B      |       0.20865  |       0.149825 |              0.256871 |          35.681  |
| trefoil    | C      |       0.208646 |       0.149827 |              0.256868 |          35.682  |

Os valores `Gk/Ik` sao impedancias operacionais. Eles combinam termos proprios
e mutuos e nao representam tres impedancias de sequencia positiva. Na
formacao plana, a geometria nao e ciclicamente simetrica e os tres valores
operacionais podem ser diferentes. No trifolio, eles praticamente coincidem.

## Campo eletrico longitudinal

| Formacao   | Fase   |   Re(Ez medio) V/m |   Im(Ez medio) V/m |   Modulo Ez medio (V/m) |   Re de Ezmedio/I (ohm/km) |   Modulo gradiente terminal (V/m) |   Diferenca Ez vs G (%) |
|:-----------|:-------|-------------------:|-------------------:|------------------------:|---------------------------:|----------------------------------:|------------------------:|
| flat       | A      |        0.000206007 |       -0           |             0.000206007 |                   0.206007 |                       0.000304505 |                 57.9315 |
| flat       | B      |       -0.000103004 |       -0.000178407 |             0.000206007 |                   0.206007 |                       0.000259456 |                 57.3305 |
| flat       | C      |       -0.000103004 |        0.000178407 |             0.000206007 |                   0.206007 |                       0.000245759 |                 76.022  |
| trefoil    | A      |        0.000206007 |        0           |             0.000206007 |                   0.206007 |                       0.000256866 |                 58.3354 |
| trefoil    | B      |       -0.000103004 |       -0.000178407 |             0.000206007 |                   0.206007 |                       0.000256871 |                 58.3362 |
| trefoil    | C      |       -0.000103004 |        0.000178407 |             0.000206007 |                   0.206007 |                       0.000256868 |                 58.3376 |

O mapa `Ez(x,y)` e um campo local na secao transversal. Sua media complexa
esta relacionada a `I/(sigma A)` e, portanto, reproduz principalmente a
parcela resistiva interna. O gradiente terminal `Gk=-Uk` inclui tambem a fem
indutiva associada ao potencial vetor. Por isso, a impedancia serie deve ser
calculada com `Gk/Ik`, e nao dividindo pontualmente `Ez` pela corrente total.

Como o modelo e 2D e invariante em z, o gradiente e constante ao longo de um
trecho uniforme. A queda em um comprimento L e obtida por `DeltaVk=Gk L`.

## Sensibilidade ao dominio

| Formacao   |   Raio externo (m) |   R1 (ohm/km) |   X1 (ohm/km) |   Modulo Z1 (ohm/km) |
|:-----------|-------------------:|--------------:|--------------:|---------------------:|
| flat       |               0.75 |      0.210021 |      0.166906 |             0.268265 |
| flat       |               1    |      0.210029 |      0.167002 |             0.268331 |
| flat       |               1.5  |      0.210033 |      0.167061 |             0.268372 |
| trefoil    |               0.75 |      0.208644 |      0.149778 |             0.256838 |
| trefoil    |               1    |      0.208648 |      0.149824 |             0.256868 |
| trefoil    |               1.5  |      0.20865  |      0.149856 |             0.256889 |

O modo positivo permanece pouco sensivel a fronteira `Az=0`. O modelo nao
possui solo ou retorno explicito pela terra; portanto, componentes de modo
comum e sequencia zero nao devem ser usadas em estudos de aterramento.

## Validacao

| Formacao   |   Raio (m) | Metrica                         |     Valor |   Limite | Passou   |
|:-----------|-----------:|:--------------------------------|----------:|---------:|:---------|
| flat       |       0.75 | kcl_residual_magnitude_a        | 0         |    1e-06 | sim      |
| flat       |       0.75 | phase_c_magnitude_error_percent | 0         |    0.1   | sim      |
| flat       |       0.75 | phase_c_angle_error_deg         | 0         |    0.1   | sim      |
| flat       |       0.75 | i0_over_i1_percent              | 0         |    0.1   | sim      |
| flat       |       0.75 | i2_over_i1_percent              | 0         |    0.1   | sim      |
| flat       |       0.75 | z1_reference_error_percent      | 0.035809  |    0.1   | sim      |
| flat       |       1    | kcl_residual_magnitude_a        | 0         |    1e-06 | sim      |
| flat       |       1    | phase_c_magnitude_error_percent | 0         |    0.1   | sim      |
| flat       |       1    | phase_c_angle_error_deg         | 0         |    0.1   | sim      |
| flat       |       1    | i0_over_i1_percent              | 0         |    0.1   | sim      |
| flat       |       1    | i2_over_i1_percent              | 0         |    0.1   | sim      |
| flat       |       1    | z1_reference_error_percent      | 2.2e-11   |    0.1   | sim      |
| flat       |       1.5  | kcl_residual_magnitude_a        | 0         |    1e-06 | sim      |
| flat       |       1.5  | phase_c_magnitude_error_percent | 0         |    0.1   | sim      |
| flat       |       1.5  | phase_c_angle_error_deg         | 0         |    0.1   | sim      |
| flat       |       1.5  | i0_over_i1_percent              | 0         |    0.1   | sim      |
| flat       |       1.5  | i2_over_i1_percent              | 0         |    0.1   | sim      |
| flat       |       1.5  | z1_reference_error_percent      | 0.022162  |    0.1   | sim      |
| trefoil    |       0.75 | kcl_residual_magnitude_a        | 0         |    1e-06 | sim      |
| trefoil    |       0.75 | phase_c_magnitude_error_percent | 0         |    0.1   | sim      |
| trefoil    |       0.75 | phase_c_angle_error_deg         | 0         |    0.1   | sim      |
| trefoil    |       0.75 | i0_over_i1_percent              | 0         |    0.1   | sim      |
| trefoil    |       0.75 | i2_over_i1_percent              | 0         |    0.1   | sim      |
| trefoil    |       0.75 | z1_reference_error_percent      | 0.0180995 |    0.1   | sim      |
| trefoil    |       1    | kcl_residual_magnitude_a        | 0         |    1e-06 | sim      |
| trefoil    |       1    | phase_c_magnitude_error_percent | 0         |    0.1   | sim      |
| trefoil    |       1    | phase_c_angle_error_deg         | 0         |    0.1   | sim      |
| trefoil    |       1    | i0_over_i1_percent              | 0         |    0.1   | sim      |
| trefoil    |       1    | i2_over_i1_percent              | 0         |    0.1   | sim      |
| trefoil    |       1    | z1_reference_error_percent      | 2.3e-11   |    0.1   | sim      |
| trefoil    |       1.5  | kcl_residual_magnitude_a        | 0         |    1e-06 | sim      |
| trefoil    |       1.5  | phase_c_magnitude_error_percent | 0         |    0.1   | sim      |
| trefoil    |       1.5  | phase_c_angle_error_deg         | 0         |    0.1   | sim      |
| trefoil    |       1.5  | i0_over_i1_percent              | 0         |    0.1   | sim      |
| trefoil    |       1.5  | i2_over_i1_percent              | 0         |    0.1   | sim      |
| trefoil    |       1.5  | z1_reference_error_percent      | 0.0124858 |    0.1   | sim      |

## Arquivos e reproducao

Execute:

`python scripts/run_getdp_y_sequence_study.py`

Para reutilizar as solucoes:

`python scripts/run_getdp_y_sequence_study.py --reuse-existing`
