# Comparacao das matrizes de impedancia: plana e trifolio

## Resumo executivo

Foram reexecutados os modelos magnetodinamicos 2D no Gmsh/GetDP para tres
cabos Prysmian Voltalene 20/35 kV, 1x150 mm2 Al, codigo 46564537. O trecho
comparado possui 150 m, espacamento entre centros de 40 mm, frequencia de
60 Hz, temperatura de 20 C e blindagens aterradas nas duas extremidades.
O dominio nominal e circular, com raio de 1,0 m e condicao `Az = 0`.

O ponto de operacao foi refeito para um banco ideal puramente capacitivo:
**300 A, fator de potencia 0 adiantado**, isto e, a corrente adianta a tensao
em 90 graus. Nessa condicao, a grandeza assinada
`V_envio - V_recebimento` e **-13.012600 V na formacao
plana** e **-11.673878 V no trifolio**. Os sinais
negativos indicam elevacao, e nao queda, da tensao no recebimento.

Expressa como elevacao positiva, o resultado e
**13.012600 V na formacao plana** e
**11.673878 V no trifolio**. A formacao plana acrescenta
somente **1.338721 V**, ou
**11.467667%** da elevacao no trifolio e apenas
**0.003824919%** de 35 kV.

Na pratica, para este trecho de 150 m, a diferenca de tensao entre as
formacoes e desprezivel. A maior reatancia da formacao plana aumenta um pouco
a elevacao causada pela corrente capacitiva, mas o comprimento e curto e a
impedancia serie total continua muito pequena diante de 35 kV. O trifolio
reduz `X1` em **11.464831%**, uma
diferenca relevante para parametrizacao, sem tornar sua adocao imperativa
pelo criterio de tensao neste comprimento.

## Dados do fabricante e correspondencia com o modelo

Fonte: [catalogo oficial Prysmian Voltalene 20/35 kV](https://latam.prysmian.com/sites/latam.prysmian.com/files/media/documents/MV_003_02_PT_Voltalene_XLPE_90.pdf).
Os dados dimensionais do item 1x150 mm2 foram retirados da pagina 7 do PDF;
a construcao da blindagem de cobre foi conferida na pagina 3.

| Parametro                    | Unidade   | Catalogo   | Modelo      |   Pagina PDF | Observacao                                                                   |
|:-----------------------------|:----------|:-----------|:------------|-------------:|:-----------------------------------------------------------------------------|
| rated_voltage                | kV        | 20/35      | 20/35       |            3 | Cable class used in the study                                                |
| nominal_conductor_area       | mm2       | 150        | 153.938040  |            7 | 14 mm circular geometry; electrical conductivity calibrated to catalogue Rdc |
| conductor_diameter           | mm        | 14.0       | 14.0        |            7 | Exact geometric input                                                        |
| diameter_over_insulation     | mm        | 33.1       | 33.1        |            7 | Exact geometric input                                                        |
| overall_diameter             | mm        | 39.0       | 39.0        |            7 | Exact geometric input                                                        |
| copper_screen_area           | mm2       | 6          | 6           |            3 | Equivalent annulus with conductivity scaling                                 |
| maximum_dc_resistance_20c    | ohm/km    | 0.206      | 0.206       |            7 | Electrical calibration target                                                |
| calculated_flat_R1_ac_20c    | ohm/km    | not listed | 0.210029097 |            7 | Gmsh/GetDP result at 60 Hz                                                   |
| calculated_trefoil_R1_ac_20c | ohm/km    | not listed | 0.208647801 |            7 | Gmsh/GetDP result at 60 Hz                                                   |

A resistencia de catalogo, 0,206 ohm/km, e uma resistencia CC maxima a
20 C. Ela foi usada para calibrar a condutividade equivalente do aluminio.
As resistencias `R1` calculadas em CA incluem efeito pelicular, proximidade e
perdas refletidas pelas blindagens: ficam
1.955872% acima do valor CC na formacao plana e
1.285340% acima no trifolio.

## Validacao independente da reatancia

O guia tecnico oficial da Nexans fornece, para cabos sem armadura metalica,
a expressao:

`L = 0,05 + 0,46 log10(Dm/r) mH/km`

e mostra `Dm = 1,26 D` para tres cabos em formacao plana e `Dm = D` para
trifolio. Aplicando essa formula ao mesmo raio condutor de 7 mm, espacamento
de 40 mm e frequencia de 60 Hz usados no FEM:

| Formacao   |   Dm (mm) |   L analitica (mH/km) |   X analitica (ohm/km) |   X FEM (ohm/km) |   FEM vs. analitico (%) |
|:-----------|----------:|----------------------:|-----------------------:|-----------------:|------------------------:|
| flat       |   50.3968 |              0.44436  |               0.16752  |         0.167002 |               -0.309456 |
| trefoil    |   40      |              0.398202 |               0.150119 |         0.149824 |               -0.196103 |

As diferencas FEM versus formula analitica sao inferiores a 1%, o que
confirma que a diferenca entre as reatancias plana e trifolio e explicada
principalmente pela geometria. A formula foi retirada do
[guia tecnico de cabos de media tensao Nexans](https://www.nexans.ma/.rest/eservice/dam/v1/file/246830/Catalogue%20MT_Nexans.pdf), pagina
PDF 3, paginas impressas 4 e 5.

Foram encontrados ainda catalogos que publicam reatancia para cabos de
aluminio de 150 mm2:

| Catalogo                 | Formacao   |   Frequencia (Hz) |   Espacamento catalogo (mm) |   X catalogo (ohm/km) |   X FEM na frequencia (ohm/km) |   FEM vs. catalogo (%) |
|:-------------------------|:-----------|------------------:|----------------------------:|----------------------:|-------------------------------:|-----------------------:|
| Prysmian Group Baltics   | flat       |                50 |                          70 |                  0.2  |                       0.139168 |               -30.416  |
| Prysmian Group Baltics   | trefoil    |                50 |                          34 |                  0.11 |                       0.124854 |                13.5033 |
| Nexans La Triveneta Cavi | flat       |                50 |                         nan |                  0.17 |                       0.139168 |               -18.1365 |
| Nexans La Triveneta Cavi | trefoil    |                50 |                         nan |                  0.11 |                       0.124854 |                13.5033 |

O [catalogo Prysmian Group Baltics](https://baltics.prysmiangroup.com/sites/default/files/atoms/files/Prysmian-Group-Baltics_Catalogue_PowerCables_EN-2022-april.pdf) informa, para o
AXQJ-TT Pure TSLI 12/20(24) kV 1x150/25 Al, `0,11 ohm/km` em trifolio e
`0,20 ohm/km` em formacao plana a 50 Hz; o espacamento plano declarado e
70 mm. O [catalogo online Nexans ARG16H1R12](https://latrivenetacavi.nexans.com/en/products/industrial-and-logistics/industrial-nocpr/ARG16H1R1238563/product~ID540493416~.html) informa
`0,11 ohm/km` em trifolio e `0,17 ohm/km` em formacao plana a 50 Hz, mas nao
declara nessa pagina o espacamento nem a ligacao das blindagens.

A coluna FEM da tabela foi escalada linearmente de 60 Hz para 50 Hz apenas
para permitir a leitura lado a lado. Ela **nao constitui comparacao direta**
porque o FEM usa 40 mm entre centros, enquanto o Prysmian usa 70 mm no caso
plano e os produtos de referencia possuem classe de tensao, diametro externo
e area de blindagem diferentes. Quando a formula analitica e aplicada a
geometria declarada pelo catalogo Prysmian, ela resulta em
0.174722
ohm/km no plano e
0.114899
ohm/km no trifolio, coerentes com a ordem de grandeza publicada.

![Validacao da reatancia](../figures/getdp_reactance_validation.png)

## Modelo numerico

- Formulacao: magnetodinamica 2D em frequencia, potencial vetor `A-z` com
  gradientes longitudinais de tensao.
- Frequencia e temperatura: 60 Hz e 20 C.
- Operacao: 300 A, fator de potencia 0 adiantado; corrente a +90 graus.
- Malha nos condutores de aluminio e blindagens: 0,10 mm.
- Malha na isolacao e cobertura: 1,0 mm.
- Distancia entre centros: 40 mm; diametro externo: 39 mm.
- Raio do dominio de calculo: 1.0 m.
- Blindagens: gradiente longitudinal nulo, representando aterramento solido
  em ambas as extremidades.
- Matriz: tres excitacoes independentes de 1 A, uma por fase; cada coluna de
  `Zabc` resulta dos tres gradientes de tensao calculados.

### Malhas

![Malha plana](../figures/getdp_mesh_flat.png)

![Malha em trifolio](../figures/getdp_mesh_trefoil.png)

### Campo magnetico

![Campo B na formacao plana](../figures/getdp_b_flat.png)

![Campo B no trifolio](../figures/getdp_b_trefoil.png)

### Campo externo e circuito trifasico adjacente

Em regime trifasico equilibrado, `IA + IB + IC = 0`. Assim, o termo dominante
do campo de um condutor isolado, que decai aproximadamente com `1/r`, e
cancelado no campo distante do conjunto. O residuo do agrupamento decai mais
rapidamente e a interferencia magnetica sobre outro circuito equilibrado
tende a ser pequena quando a distancia entre os conjuntos e grande em
relacao aos 40 mm entre fases.

No calculo idealizado por condutores retilineos infinitos, a aproximadamente
0,5 m do centro do conjunto, o campo equilibrado corresponde a
14.200% do campo de um
unico condutor na formacao plana e
9.975% no
trifolio.

![Campo externo equilibrado](../figures/getdp_balanced_external_field.png)

O campo nao e rigorosamente zero. Circuitos muito proximos, trechos paralelos
longos, assimetrias geometricas, harmonicos, correntes de blindagem,
desequilibrios e faltas podem produzir acoplamento mutuo relevante. Portanto,
a conclusao correta e de **forte cancelamento em operacao normal
equilibrada**, e nao de ausencia universal de interferencia.

### Densidade de corrente

![Densidade de corrente na formacao plana](../figures/getdp_j_flat.png)

![Densidade de corrente no trifolio](../figures/getdp_j_trefoil.png)

## Matriz completa Zabc

As linhas representam os gradientes de tensao de A, B e C; as colunas
representam a fase excitada. As unidades sao ohm/km.

### Formacao plana, por km

| linha/coluna   | IA                   | IB                   | IC                   |
|:---------------|:---------------------|:---------------------|:---------------------|
| VA             | 0.268773 + j0.376195 | 0.063561 + j0.225297 | 0.056586 + j0.174692 |
| VB             | 0.063561 + j0.225297 | 0.276248 + j0.373895 | 0.063562 + j0.225298 |
| VC             | 0.056586 + j0.174692 | 0.063562 + j0.225298 | 0.268775 + j0.376201 |

### Formacao plana, trecho de 150 m

| linha/coluna   | IA                   | IB                   | IC                   |
|:---------------|:---------------------|:---------------------|:---------------------|
| VA             | 0.040316 + j0.056429 | 0.009534 + j0.033794 | 0.008488 + j0.026204 |
| VB             | 0.009534 + j0.033794 | 0.041437 + j0.056084 | 0.009534 + j0.033795 |
| VC             | 0.008488 + j0.026204 | 0.009534 + j0.033795 | 0.040316 + j0.056430 |

### Trifolio, por km

| linha/coluna   | IA                   | IB                   | IC                   |
|:---------------|:---------------------|:---------------------|:---------------------|
| VA             | 0.275841 + j0.373224 | 0.067195 + j0.223404 | 0.067194 + j0.223403 |
| VB             | 0.067195 + j0.223404 | 0.275844 + j0.373231 | 0.067195 + j0.223406 |
| VC             | 0.067194 + j0.223403 | 0.067195 + j0.223406 | 0.275843 + j0.373231 |

### Trifolio, trecho de 150 m

| linha/coluna   | IA                   | IB                   | IC                   |
|:---------------|:---------------------|:---------------------|:---------------------|
| VA             | 0.041376 + j0.055984 | 0.010079 + j0.033511 | 0.010079 + j0.033510 |
| VB             | 0.010079 + j0.033511 | 0.041377 + j0.055985 | 0.010079 + j0.033511 |
| VC             | 0.010079 + j0.033510 | 0.010079 + j0.033511 | 0.041376 + j0.055985 |

![Mapa de resistencias](../figures/getdp_rabc_heatmaps.png)

![Mapa de reatancias](../figures/getdp_xabc_heatmaps.png)

![Mapa dos modulos](../figures/getdp_zabc_magnitude_heatmaps.png)

Na formacao plana, `ZAA` e `ZCC` sao praticamente iguais, como exige a
simetria geometrica. A fase central possui impedancia propria diferente.
No trifolio, as tres diagonais e os tres acoplamentos ficam praticamente
uniformes.

## Matriz completa Z012

Mesmo em uma geometria nao transposta, a transformacao matricial completa
`Z012 = inverse(T) Zabc T` deve ser preservada: os termos fora da diagonal
quantificam o acoplamento entre sequencias.

### Formacao plana, por km

| linha/coluna   | I0                    | I1                   | I2                    |
|:---------------|:----------------------|:---------------------|:----------------------|
| V0             | 0.393738 + j0.792288  | 0.011534 - j0.012223 | -0.016352 - j0.003882 |
| V1             | -0.016352 - j0.003882 | 0.210029 + j0.167002 | -0.028803 + j0.019121 |
| V2             | 0.011534 - j0.012223  | 0.030962 + j0.015382 | 0.210029 + j0.167002  |

### Formacao plana, trecho de 150 m

| linha/coluna   | I0                    | I1                   | I2                    |
|:---------------|:----------------------|:---------------------|:----------------------|
| V0             | 0.059061 + j0.118843  | 0.001730 - j0.001833 | -0.002453 - j0.000582 |
| V1             | -0.002453 - j0.000582 | 0.031504 + j0.025050 | -0.004320 + j0.002868 |
| V2             | 0.001730 - j0.001833  | 0.004644 + j0.002307 | 0.031504 + j0.025050  |

### Trifolio, por km

| linha/coluna   | I0                    | I1                    | I2                    |
|:---------------|:----------------------|:----------------------|:----------------------|
| V0             | 0.410232 + j0.820037  | -0.000001 - j0.000003 | -0.000001 - j0.000003 |
| V1             | -0.000001 - j0.000003 | 0.208648 + j0.149824  | -0.000001 - j0.000000 |
| V2             | -0.000001 - j0.000003 | 0.000001 - j0.000001  | 0.208648 + j0.149824  |

### Trifolio, trecho de 150 m

| linha/coluna   | I0                    | I1                    | I2                    |
|:---------------|:----------------------|:----------------------|:----------------------|
| V0             | 0.061535 + j0.123006  | -0.000000 - j0.000000 | -0.000000 - j0.000000 |
| V1             | -0.000000 - j0.000000 | 0.031297 + j0.022474  | -0.000000 - j0.000000 |
| V2             | -0.000000 - j0.000000 | 0.000000 - j0.000000  | 0.031297 + j0.022474  |

Os termos de sequencia positiva sao:

- plana: `Z1 = 0.210029097 + j0.167001534 ohm/km`;
- trifolio: `Z1 = 0.208647801 + j0.149824418 ohm/km`.

## Comparacao pratica para 150 m

| Grandeza                     | Unidade   |        Plana |       Trifolio |   Plana - trifolio |   Diferenca vs. trifolio (%) |
|:-----------------------------|:----------|-------------:|---------------:|-------------------:|-----------------------------:|
| R1                           | ohm/km    |    0.210029  |    0.208648    |          0.0013813 |                  0.662023    |
| X1                           | ohm/km    |    0.167002  |    0.149824    |          0.0171771 |                 11.4648      |
| Z1_magnitude                 | ohm/km    |    0.268331  |    0.256868    |          0.0114632 |                  4.46268     |
| Z1_angle                     | deg       |   38.4894    |   35.6811      |          2.80833   |                  7.87063     |
| average_line_drop            | V         |  -13.0126    |  -11.6739      |         -1.33872   |                 11.4677      |
| line_drop_spread             | V         |    4.18086   |    0.000108761 |          4.18075   |                  3.84397e+06 |
| total_joule_losses           | W         | 8506.18      | 8450.24        |         55.9425    |                  0.662023    |
| maximum_screen_current_ratio | A/A       |    0.0369051 |    0.0226605   |          0.0142447 |                 62.8614      |

![Comparacao pratica](../figures/getdp_formation_practical_comparison.png)

Na tabela, `Queda media` conserva a convencao assinada
`V_envio - V_recebimento`. Por isso, os valores negativos representam
elevacao da tensao no recebimento. Em modulo, as elevacoes sao
13.012600 V na formacao plana e
11.673878 V no trifolio. O calculo usa a matriz completa
no dominio de fases; nao e apenas a aproximacao escalar por `R1` e `X1`.

As perdas Joule totais, incluindo condutores e blindagens, sao
8506.178 W na formacao plana e
8450.236 W no trifolio. A diferenca e
55.943 W, ou
0.662023% com o trifolio como referencia.
As maiores correntes de blindagem por ampere de fase sao
0.036905130 A/A e 0.022660453 A/A,
respectivamente.

## Validacao

| Validacao                             |       Valor |   Limite | Unidade   | Passou   |
|:--------------------------------------|------------:|---------:|:----------|:---------|
| flat_matrix_reciprocity               | 2.38821e-14 |    0.001 | %         | sim      |
| trefoil_matrix_reciprocity            | 3.17867e-14 |    0.001 | %         | sim      |
| flat_external_self_impedance_symmetry | 0.00130105  |    0.01  | %         | sim      |
| trefoil_diagonal_uniformity           | 0.00095273  |    0.01  | %         | sim      |
| flat_matrix_vs_direct_z1              | 3.10313e-14 |    0.001 | %         | sim      |
| trefoil_matrix_vs_direct_z1           | 3.24161e-14 |    0.001 | %         | sim      |
| flat_150m_scaling                     | 0           |    1e-12 | ohm       | sim      |
| trefoil_150m_scaling                  | 0           |    1e-12 | ohm       | sim      |
| manufacturer_pdf_available            | 1           |    1     | boolean   | sim      |
| prysmian_baltics_pdf_available        | 1           |    1     | boolean   | sim      |
| nexans_technical_guide_pdf_available  | 1           |    1     | boolean   | sim      |
| flat_fem_vs_analytical_reactance      | 0.309456    |    1     | %         | sim      |
| trefoil_fem_vs_analytical_reactance   | 0.196103    |    1     | %         | sim      |

Todos os criterios acima devem resultar em `sim`. A reproducao do caso
equilibrado direto pela matriz completa confirma a consistencia entre as
excitacoes de base e o calculo de sequencia positiva.

## Limites de interpretacao

Os elementos absolutos de `Zabc` e, principalmente, `Z0` dependem da
referencia magnetica na fronteira externa. Este modelo nao inclui solo nem
um caminho explicito de retorno pela terra. Por isso, a matriz e adequada
para a comparacao controlada entre as duas geometrias com o mesmo dominio e
para sequencia positiva, mas nao deve ser usada como parametro definitivo de
sequencia zero ou aterramento.

O estudo tambem nao e termico: as perdas permitem comparar as formacoes, mas
nao substituem um calculo de ampacidade, temperatura de operacao ou IEC 60287.

## Conclusao

A matriz completa confirma a simetria fisica esperada. Na formacao plana, as
fases externas A e C possuem impedancias proprias praticamente iguais e a
fase B difere por ocupar a posicao central. No trifolio, as diagonais e os
acoplamentos ficam praticamente uniformes.

Com a carga puramente capacitiva, a corrente adiantada interage com a
reatancia indutiva serie dos cabos e produz elevacao de tensao no
recebimento. Como a formacao plana possui `X1` maior, sua elevacao e um pouco
maior: 13.012600 V contra 11.673878 V.
Ainda assim, a diferenca absoluta entre as formacoes e de apenas
1.338721 V em 150 m, equivalente a
0.003824919% da tensao de 35 kV.

Assim, **nao e imperativa a instalacao em trifolio para o comprimento de
150 m quando o criterio analisado e a variacao de tensao**. A formacao plana
pode ser tecnicamente aceitavel para alimentar o banco de capacitores, desde
que sejam atendidos os requisitos de ampacidade, temperatura, espacamento,
raio de curvatura, esforcos eletrodinamicos, instalacao mecanica e
recomendacoes do fabricante.

Isso nao significa que as formacoes sejam eletricamente identicas. O
trifolio reduz a reatancia de sequencia positiva, o modulo de `Z1` e a maior
corrente induzida nas blindagens. Essas vantagens podem justificar sua
adocao por criterios termicos, magneticos, construtivos, de perdas, de
forcas de curto-circuito ou de padronizacao da instalacao. Tais criterios
devem ser verificados em estudos especificos e nao sao substituidos por esta
comparacao magnetodinamica.

As reatancias FEM foram confirmadas pela expressao analitica publicada pela
Nexans para a mesma geometria, com diferencas inferiores a 1%. Os valores de
catalogos Prysmian e Nexans permanecem na mesma ordem de grandeza, mas nao
devem ser usados como substitutos diretos porque adotam 50 Hz, outros
espacamentos e outras construcoes de blindagem e isolacao.

Um segundo conjunto trifasico equilibrado ao lado deste tende a produzir
pouca interferencia magnetica em operacao normal quando a separacao entre os
conjuntos e suficientemente maior que o passo entre fases. Isso ocorre
porque `IA + IB + IC = 0` cancela o termo dominante do campo distante.
Entretanto, o campo residual nao e exatamente zero; a interferencia deve ser
reavaliada para circuitos muito proximos, paralelismo longo, desequilibrio,
harmonicos ou faltas.

Para a decisao pratica deste trecho, a recomendacao e tratar o trifolio como
uma opcao de otimizacao, e nao como uma exigencia decorrente da queda ou
elevacao de tensao. A escolha final deve considerar conjuntamente o arranjo
fisico disponivel, a verificacao termica e as condicoes reais de ligacao das
blindagens.

## Arquivos reproduziveis

- Matrizes `Zabc`: `outputs/data/getdp_formation_matrix_comparison.csv`.
- Matrizes `Z012`: `outputs/data/getdp_formation_sequence_comparison.csv`.
- Indicadores praticos: `outputs/data/getdp_formation_practical_comparison.csv`.
- Dados de fabricante: `outputs/data/getdp_manufacturer_comparison.csv`.
- Validacao analitica: `outputs/data/getdp_reactance_analytical_validation.csv`.
- Comparacao com catalogos: `outputs/data/getdp_reactance_catalogue_comparison.csv`.
- Campo externo equilibrado: `outputs/data/getdp_balanced_external_field_profile.csv`.
- Validacoes: `outputs/data/getdp_formation_comparison_validation.csv`.

Execute tudo novamente com:

`python scripts/run_getdp_formation_comparison.py`

Para apenas recompor tabelas, figuras e relatorio a partir das solucoes
existentes:

`python scripts/run_getdp_formation_comparison.py --reuse-existing`
