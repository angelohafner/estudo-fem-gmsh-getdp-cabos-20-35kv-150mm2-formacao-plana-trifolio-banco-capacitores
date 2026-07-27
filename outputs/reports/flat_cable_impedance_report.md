# Estudo ATP - impedancia distribuida de tres cabos 20/35 kV

## Fonte do cabo

O cabo escolhido foi o Prysmian Voltalene 20/35 kV aluminio unipolar, part number 46564537. A tabela do catalogo informa, para 150 mm2: diametro nominal do condutor 14,0 mm, espessura nominal da isolacao 8,8 mm, diametro sobre isolacao 33,1 mm, diametro externo 39,0 mm, massa aproximada 1500 kg/km e Rcc a 20 graus Celsius de 0,206 ohm/km.

Fonte: https://latam.prysmian.com/sites/latam.prysmian.com/files/media/documents/MV_003_02_PT_Voltalene_XLPE_90.pdf

## Geometria usada

- Formacao plana horizontal ABC.
- Diametro externo do cabo: 39.0 mm.
- Folga entre coberturas: 1.0 mm.
- Distancia centro-centro entre cabos adjacentes: 40.0 mm.
- Profundidade assumida ate o centro do cabo: 1.000 m.
- Resistividade do solo assumida: 100.0 ohm.m.
- Blindagem metalica: 6 mm2 de fios de cobre, representada no ATP por anel condutor equivalente de 0.0576 mm de espessura radial.

## Modelo ATP

Foi usada a rotina `CABLE PARAMETERS` do ATP/EMTP. Cada cabo foi modelado como cabo coaxial com dois condutores longitudinais: alma de aluminio e blindagem metalica de cobre. O caso de comparacao com o FEM usa a matriz completa 6x6 sem reducao das blindagens; a condicao de blindagem aterrada em apenas uma extremidade e obtida impondo corrente longitudinal nula na blindagem e integrando o gradiente de tensao calculado.

A resistividade efetiva do aluminio foi calibrada para reproduzir a resistencia de catalogo com o diametro compacto informado:

- rho Al efetivo a 90 C: 4.065698e-08 ohm.m.
- rho Cu usado na blindagem a 90 C: 2.198400e-08 ohm.m.

## Matriz de impedancia de fase

Valores em ohm/km, matriz `Zabc` reduzida com blindagens aterradas:

| A | B | C |
|---:|---:|---:|
| 0.622713 + j0.655041 | 0.363285 + j0.499696 | 0.354286 + j0.452706 |
| 0.363285 + j0.499696 | 0.636108 + j0.644562 | 0.363285 + j0.499696 |
| 0.354286 + j0.452706 | 0.363285 + j0.499696 | 0.622713 + j0.655041 |

## Componentes de sequencia

- Z1 = 0.266893 + j0.167515 ohm/km.
- R1 = 0.266893 ohm/km.
- X1 = 0.167515 ohm/km.
- Z0 = 1.347749 + j1.619613 ohm/km.
- R0 = 1.347749 ohm/km.
- X0 = 1.619613 ohm/km.

Como a formacao plana nao e perfeitamente transposta, a matriz em componentes simetricas tem pequenos termos fora da diagonal. Os valores acima sao as entradas diagonais `Z11` e `Z00` da transformacao de sequencia.

## Correntes induzidas nas blindagens

Para corrente positiva balanceada de 1 A RMS por fase, as correntes calculadas nas blindagens aterradas sao:

- SA: 0.026198 A.
- SB: 0.016814 A.
- SC: 0.030246 A.

Para corrente zero-sequencia de 1 A RMS por fase, as correntes de blindagem ficam muito maiores:

- SA: 0.509059 A.
- SB: 0.520726 A.
- SC: 0.509059 A.

## Arquivos gerados

- Deck ATP aterrado: `outputs\atp\flat_cables_20_35kv_150al_90c_grounded_screens.dat`
- Listagem ATP aterrada: `outputs\atp\flat_cables_20_35kv_150al_90c_grounded_screens.lis`
- Deck ATP completo 6x6: `outputs\atp\flat_cables_20_35kv_150al_90c_full_6x6.dat`
- Matriz de impedancia: `outputs\data\phase_impedance_matrix_grounded_screens.csv`
- Componentes de sequencia: `outputs\data\sequence_impedance_matrix_grounded_screens.csv`
- Correntes nas blindagens: `outputs\data\screen_currents_grounded_screens.csv`
- JSON consolidado: `outputs\data\study_results.json`
- Figura de geometria: `outputs\figures\flat_formation_geometry.png`

## Limitacoes

- A profundidade de 1,0 m e a resistividade do solo de 100 ohm.m foram assumidas porque nao foram especificadas no pedido.
- A blindagem de fios foi convertida para um anel continuo com a mesma area axial de cobre; o ATP nao representa a helice discreta dos fios neste deck.
- O resultado de zero-sequencia depende fortemente do solo, profundidade e aterramento real das extremidades.
- O estudo e por unidade de comprimento, em regime senoidal de 60 Hz, e nao inclui terminais, emendas, transposicao, cross-bonding ou trechos com geometria diferente.
