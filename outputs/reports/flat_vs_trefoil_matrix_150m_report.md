# Comparacao das matrizes de impedancia: plana e trifolio

## Resumo executivo

Foram reexecutados os modelos magnetodinamicos 2D no Gmsh/GetDP para tres
cabos Prysmian Voltalene 20/35 kV, 1x150 mm2 Al, codigo 46564537. O trecho
comparado possui 150 m, espacamento entre centros de 40 mm, frequencia de
60 Hz, temperatura eletrica de 90 C e blindagens aterradas em apenas uma
extremidade.
O dominio nominal e circular, com raio de 1,0 m e condicao `Az = 0`.

O ponto de operacao foi refeito para um banco ideal puramente capacitivo:
**300 A, fator de potencia 0 adiantado**, isto e, a corrente adianta a tensao
em 90 graus. Nessa condicao, a grandeza assinada
`V_envio - V_recebimento` e **-13.040142 V na formacao
plana** e **-11.690800 V no trifolio**. Os sinais
negativos indicam elevacao, e nao queda, da tensao no recebimento.

Expressa como elevacao positiva, o resultado e
**13.040142 V na formacao plana** e
**11.690800 V no trifolio**. A formacao plana acrescenta
somente **1.349342 V**, ou
**11.541915%** da elevacao no trifolio e apenas
**0.003855263%** de 35 kV.

Na pratica, para este trecho de 150 m, a diferenca de tensao entre as
formacoes e desprezivel. A maior reatancia da formacao plana aumenta um pouco
a elevacao causada pela corrente capacitiva, mas o comprimento e curto e a
impedancia serie total continua muito pequena diante de 35 kV. O trifolio
reduz `X1` em **11.536339%**, uma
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
| calculated_flat_R1_ac_20c    | ohm/km    | not listed | 0.265023068 |            7 | Gmsh/GetDP result at 60 Hz                                                   |
| calculated_trefoil_R1_ac_20c | ohm/km    | not listed | 0.265034886 |            7 | Gmsh/GetDP result at 60 Hz                                                   |

A resistencia de catalogo, 0,206 ohm/km, e uma resistencia CC maxima a
20 C. Ela foi usada como referencia de calibracao e corrigida termicamente
para 90 C no estudo atual. As resistencias `R1` calculadas em CA incluem
efeito pelicular, proximidade e perdas refletidas pelas blindagens: ficam
28.651975% acima do valor CC na formacao plana e
28.657712% acima no trifolio.

## Validacao independente da reatancia

O guia tecnico oficial da Nexans fornece, para cabos sem armadura metalica,
a expressao:

`L = 0,05 + 0,46 log10(Dm/r) mH/km`

e mostra `Dm = 1,26 D` para tres cabos em formacao plana e `Dm = D` para
trifolio. Aplicando essa formula ao mesmo raio condutor de 7 mm, espacamento
de 40 mm e frequencia de 60 Hz usados no FEM:

| Formacao   |   Dm (mm) |   L analitica (mH/km) |   X analitica (ohm/km) |   X FEM (ohm/km) |   FEM vs. analitico (%) |
|:-----------|----------:|----------------------:|-----------------------:|-----------------:|------------------------:|
| flat       |   50.3968 |              0.44436  |               0.16752  |         0.167384 |              -0.0811421 |
| trefoil    |   40      |              0.398202 |               0.150119 |         0.150071 |              -0.0316616 |

As diferencas FEM versus formula analitica sao inferiores a 1%, o que
confirma que a diferenca entre as reatancias plana e trifolio e explicada
principalmente pela geometria. A formula foi retirada do
[guia tecnico de cabos de media tensao Nexans](https://www.nexans.ma/.rest/eservice/dam/v1/file/246830/Catalogue%20MT_Nexans.pdf), pagina
PDF 3, paginas impressas 4 e 5.

Foram encontrados ainda catalogos que publicam reatancia para cabos de
aluminio de 150 mm2:

| Catalogo                 | Formacao   |   Frequencia (Hz) |   Espacamento catalogo (mm) |   X catalogo (ohm/km) |   X FEM na frequencia (ohm/km) |   FEM vs. catalogo (%) |
|:-------------------------|:-----------|------------------:|----------------------------:|----------------------:|-------------------------------:|-----------------------:|
| Prysmian Group Baltics   | flat       |                50 |                          70 |                  0.2  |                       0.139487 |               -30.2567 |
| Prysmian Group Baltics   | trefoil    |                50 |                          34 |                  0.11 |                       0.125059 |                13.6904 |
| Nexans La Triveneta Cavi | flat       |                50 |                         nan |                  0.17 |                       0.139487 |               -17.949  |
| Nexans La Triveneta Cavi | trefoil    |                50 |                         nan |                  0.11 |                       0.125059 |                13.6904 |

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
- Frequencia e temperatura: 60 Hz e 90 C.
- Operacao: 300 A, fator de potencia 0 adiantado; corrente a +90 graus.
- Malha nos condutores de aluminio e blindagens: 0,10 mm.
- Malha na isolacao e cobertura: 0,25 mm.
- Regiao de ar proxima aos cabos: 0,50 mm.
- Distancia entre centros: 40 mm; diametro externo: 39 mm.
- Raio do dominio de calculo: 1.0 m.
- Blindagens: corrente longitudinal nula, representando aterramento em apenas
  uma extremidade e extremidade oposta aberta.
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

| linha/coluna   | IA                    | IB                   | IC                    |
|:---------------|:----------------------|:---------------------|:----------------------|
| VA             | 0.264949 + j0.392219  | 0.000152 + j0.242227 | -0.000291 + j0.190211 |
| VB             | 0.000152 + j0.242227  | 0.265183 + j0.392382 | 0.000152 + j0.242225  |
| VC             | -0.000291 + j0.190211 | 0.000152 + j0.242225 | 0.264949 + j0.392214  |

### Formacao plana, trecho de 150 m

| linha/coluna   | IA                    | IB                   | IC                    |
|:---------------|:----------------------|:---------------------|:----------------------|
| VA             | 0.039742 + j0.058833  | 0.000023 + j0.036334 | -0.000044 + j0.028532 |
| VB             | 0.000023 + j0.036334  | 0.039777 + j0.058857 | 0.000023 + j0.036334  |
| VC             | -0.000044 + j0.028532 | 0.000023 + j0.036334 | 0.039742 + j0.058832  |

### Trifolio, por km

| linha/coluna   | IA                   | IB                   | IC                   |
|:---------------|:---------------------|:---------------------|:---------------------|
| VA             | 0.265181 + j0.392287 | 0.000147 + j0.242217 | 0.000146 + j0.242215 |
| VB             | 0.000147 + j0.242217 | 0.265181 + j0.392288 | 0.000146 + j0.242215 |
| VC             | 0.000146 + j0.242215 | 0.000146 + j0.242215 | 0.265181 + j0.392285 |

### Trifolio, trecho de 150 m

| linha/coluna   | IA                   | IB                   | IC                   |
|:---------------|:---------------------|:---------------------|:---------------------|
| VA             | 0.039777 + j0.058843 | 0.000022 + j0.036332 | 0.000022 + j0.036332 |
| VB             | 0.000022 + j0.036332 | 0.039777 + j0.058843 | 0.000022 + j0.036332 |
| VC             | 0.000022 + j0.036332 | 0.000022 + j0.036332 | 0.039777 + j0.058843 |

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
| V0             | 0.265035 + j0.842047  | 0.014952 - j0.008890 | -0.015177 - j0.008500 |
| V1             | -0.015177 - j0.008500 | 0.265023 + j0.167384 | -0.029874 + j0.017499 |
| V2             | 0.014952 - j0.008890  | 0.030092 + j0.017123 | 0.265023 + j0.167384  |

### Formacao plana, trecho de 150 m

| linha/coluna   | I0                    | I1                   | I2                    |
|:---------------|:----------------------|:---------------------|:----------------------|
| V0             | 0.039755 + j0.126307  | 0.002243 - j0.001334 | -0.002277 - j0.001275 |
| V1             | -0.002277 - j0.001275 | 0.039753 + j0.025108 | -0.004481 + j0.002625 |
| V2             | 0.002243 - j0.001334  | 0.004514 + j0.002568 | 0.039753 + j0.025108  |

### Trifolio, por km

| linha/coluna   | I0                    | I1                   | I2                    |
|:---------------|:----------------------|:---------------------|:----------------------|
| V0             | 0.265474 + j0.876718  | 0.000001 + j0.000001 | -0.000001 + j0.000001 |
| V1             | -0.000001 + j0.000001 | 0.265035 + j0.150071 | -0.000000 - j0.000000 |
| V2             | 0.000001 + j0.000001  | 0.000000 - j0.000000 | 0.265035 + j0.150071  |

### Trifolio, trecho de 150 m

| linha/coluna   | I0                    | I1                   | I2                    |
|:---------------|:----------------------|:---------------------|:----------------------|
| V0             | 0.039821 + j0.131508  | 0.000000 + j0.000000 | -0.000000 + j0.000000 |
| V1             | -0.000000 + j0.000000 | 0.039755 + j0.022511 | -0.000000 - j0.000000 |
| V2             | 0.000000 + j0.000000  | 0.000000 - j0.000000 | 0.039755 + j0.022511  |

Os termos de sequencia positiva sao:

- plana: `Z1 = 0.265023068 + j0.167384006 ohm/km`;
- trifolio: `Z1 = 0.265034886 + j0.150071275 ohm/km`.

## Comparacao pratica para 150 m

| Grandeza                     | Unidade   |        Plana |       Trifolio |   Plana - trifolio |   Diferenca vs. trifolio (%) |
|:-----------------------------|:----------|-------------:|---------------:|-------------------:|-----------------------------:|
| R1                           | ohm/km    |     0.265023 |     0.265035   |        -1.1818e-05 |                 -0.00445913  |
| X1                           | ohm/km    |     0.167384 |     0.150071   |         0.0173127  |                 11.5363      |
| Z1_magnitude                 | ohm/km    |     0.313456 |     0.304573   |         0.00888268 |                  2.91643     |
| Z1_angle                     | deg       |    32.2758   |    29.5199     |         2.75587    |                  9.33561     |
| average_line_drop            | V         |   -13.0401   |   -11.6908     |        -1.34934    |                 11.5419      |
| line_drop_spread             | V         |     4.06381  |     6.3489e-05 |         4.06375    |                  6.40071e+06 |
| total_joule_losses           | W         | 10733.4      | 10733.9        |        -0.478639   |                 -0.00445913  |
| maximum_screen_current_ratio | A/A       |     0        |     0          |         0          |                  0           |

![Comparacao pratica](../figures/getdp_formation_practical_comparison.png)

Na tabela, `Queda media` conserva a convencao assinada
`V_envio - V_recebimento`. Por isso, os valores negativos representam
elevacao da tensao no recebimento. Em modulo, as elevacoes sao
13.040142 V na formacao plana e
11.690800 V no trifolio. O calculo usa a matriz completa
no dominio de fases; nao e apenas a aproximacao escalar por `R1` e `X1`.

As perdas Joule totais, incluindo condutores e blindagens, sao
10733.434 W na formacao plana e
10733.913 W no trifolio. A diferenca e
-0.479 W, ou
-0.004459% com o trifolio como referencia.
As maiores correntes de blindagem por ampere de fase sao
0.000000000 A/A e 0.000000000 A/A,
respectivamente.

## Tensao blindagem-terra e comparacao ATP

Para representar a blindagem aterrada em apenas uma extremidade, a corrente
longitudinal da blindagem foi imposta como zero no FEM. O gradiente de tensao
obtido em cada blindagem foi integrado linearmente de `x = 0`, extremidade
aterrada, ate `x = 150 m`, extremidade aberta. O mesmo procedimento
foi aplicado a matriz 6x6 calculada pelo ATP `CABLE PARAMETERS`, mantendo as
correntes das blindagens iguais a zero.

| Fonte   | Formacao   | Blindagem   |   V na extremidade aberta (V) |
|:--------|:-----------|:------------|------------------------------:|
| FEM     | flat       | A           |                       4.56933 |
| FEM     | flat       | B           |                       2.93934 |
| FEM     | flat       | C           |                       4.58215 |
| FEM     | trefoil    | A           |                       2.93553 |
| FEM     | trefoil    | B           |                       2.93555 |
| FEM     | trefoil    | C           |                       2.93548 |
| ATP     | flat       | A           |                       4.63486 |
| ATP     | flat       | B           |                       2.98714 |
| ATP     | flat       | C           |                       4.63425 |
| ATP     | trefoil    | A           |                       2.98743 |
| ATP     | trefoil    | B           |                       2.98722 |
| ATP     | trefoil    | C           |                       2.98724 |

![Tensao blindagem-terra](../figures/screen_voltage_to_ground_profile.png)

Na extremidade aberta, a maior tensao FEM entre blindagem e terra e
4.582146 V RMS. A comparacao direta ATP versus FEM para
os mesmos 150 m, 300 A, 60 Hz e 90 C e:

| Formacao   | Blindagem   |   FEM (V) |   ATP (V) |   ATP - FEM (V) |   Diferenca (%) |
|:-----------|:------------|----------:|----------:|----------------:|----------------:|
| flat       | A           |   4.56933 |   4.63486 |        0.065521 |         1.43393 |
| flat       | B           |   2.93934 |   2.98714 |        0.0478   |         1.62623 |
| flat       | C           |   4.58215 |   4.63425 |        0.052105 |         1.13713 |
| trefoil    | A           |   2.93553 |   2.98743 |        0.051896 |         1.76787 |
| trefoil    | B           |   2.93555 |   2.98722 |        0.05167  |         1.76013 |
| trefoil    | C           |   2.93548 |   2.98724 |        0.051751 |         1.76294 |

A maior diferenca percentual ATP versus FEM nesse indicador e
1.767867%. As diferencas refletem as hipoteses
distintas de retorno e parametrizacao de cabo: o ATP inclui o solo homogeneo
do `CABLE PARAMETERS`, enquanto o FEM 2D usa a fronteira magnetica externa como
referencia do dominio.

## Validacao

| Validacao                             |       Valor |   Limite | Unidade   | Passou   |
|:--------------------------------------|------------:|---------:|:----------|:---------|
| flat_matrix_reciprocity               | 4.68856e-14 |    0.001 | %         | sim      |
| trefoil_matrix_reciprocity            | 6.44785e-14 |    0.001 | %         | sim      |
| flat_external_self_impedance_symmetry | 0.000900186 |    0.01  | %         | sim      |
| trefoil_diagonal_uniformity           | 0.000298097 |    0.01  | %         | sim      |
| flat_matrix_vs_direct_z1              | 3.19261e-14 |    0.001 | %         | sim      |
| trefoil_matrix_vs_direct_z1           | 5.83513e-14 |    0.001 | %         | sim      |
| flat_150m_scaling                     | 0           |    1e-12 | ohm       | sim      |
| trefoil_150m_scaling                  | 0           |    1e-12 | ohm       | sim      |
| manufacturer_pdf_available            | 1           |    1     | boolean   | sim      |
| prysmian_baltics_pdf_available        | 1           |    1     | boolean   | sim      |
| nexans_technical_guide_pdf_available  | 1           |    1     | boolean   | sim      |
| flat_fem_vs_analytical_reactance      | 0.0811421   |    1     | %         | sim      |
| trefoil_fem_vs_analytical_reactance   | 0.0316616   |    1     | %         | sim      |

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
maior: 13.040142 V contra 11.690800 V.
Ainda assim, a diferenca absoluta entre as formacoes e de apenas
1.349342 V em 150 m, equivalente a
0.003855263% da tensao de 35 kV.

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
- Perfil FEM da tensao blindagem-terra: `outputs/data/getdp_screen_voltage_profile.csv`.
- Perfil ATP da tensao blindagem-terra: `outputs/data/atp_screen_voltage_profile.csv`.
- Comparacao ATP versus FEM: `outputs/data/fem_atp_single_point_comparison.csv`.
- Validacoes: `outputs/data/getdp_formation_comparison_validation.csv`.

Execute tudo novamente com:

`python scripts/run_getdp_formation_comparison.py`

Para apenas recompor tabelas, figuras e relatorio a partir das solucoes
existentes:

`python scripts/run_getdp_formation_comparison.py --reuse-existing`
