# Estudo magnetodinamico com fontes de tensao em Y

## Configuracao

- Formacao plana A-B-C, espacamento entre eixos de 40 mm.
- Cabo Prysmian Voltalene 20/35 kV, aluminio, 150 mm2.
- Comprimento: 150 m.
- Frequencia: 60 Hz.
- Temperatura: 20 degC.
- Fontes RMS: `1 angle 0 deg`, `1 angle -120 deg` e
  `1 angle +120 deg V`.
- Extremidade receptora em Y flutuante.
- Blindagens aterradas em ambas as extremidades.
- Dominio nominal de raio 1,0 m e malha nominal existente.
- Tempo de solucao GetDP: 4.070209 s.

O modelo 2D trabalha com gradientes por unidade de comprimento. Assim, as
fontes foram impostas no circuito como `Vk/150` V/m. Nenhuma
corrente de fase foi imposta.

## Correntes calculadas

| Fase   |   Modulo Vfonte (V) |   Angulo Vfonte (graus) |   Modulo I (A) |   Angulo I (graus) |   Erro vs matriz (%) |   Modulo Iblind (A) |
|:-------|--------------------:|------------------------:|---------------:|-------------------:|---------------------:|--------------------:|
| A      |                   1 |                       0 |        21.6852 |           -35.7793 |              3.3e-11 |            0.74962  |
| B      |                   1 |                    -120 |        27.0446 |          -152.514  |              4.5e-11 |            0.603712 |
| C      |                   1 |                     120 |        25.9617 |            75.7304 |              2e-11   |            0.860408 |

O residuo de KCL foi
`8.882e-16 A`.

## Ponto estrela receptor

O potencial calculado do ponto estrela receptor, referido ao neutro das
fontes, foi:

`VN = -0.012805445599 + j0.066961739072 V`

ou `0.068175171 angle 100.826260822 deg`.

A maior dispersao entre os tres valores reconstruidos de
`Vk - Gk L` foi `5.118e-16 V`.

## Razoes tensao/corrente

| Fase   |   R Vfonte/I (ohm) |   X Vfonte/I (ohm) |   R Vfonte/I (ohm/km) |   X Vfonte/I (ohm/km) |   R Vcabo/I (ohm) |   X Vcabo/I (ohm) |   R Vcabo/I (ohm/km) |   X Vcabo/I (ohm/km) |
|:-------|-------------------:|-------------------:|----------------------:|----------------------:|------------------:|------------------:|---------------------:|---------------------:|
| A      |          0.0374114 |          0.0269614 |              0.249409 |              0.179743 |         0.0396959 |         0.0248015 |             0.264639 |             0.165343 |
| B      |          0.0311805 |          0.0198746 |              0.20787  |              0.132497 |         0.0319032 |         0.0222896 |             0.212688 |             0.148597 |
| C      |          0.0275815 |          0.0268871 |              0.183877 |              0.179247 |         0.0252034 |         0.0257733 |             0.168023 |             0.171822 |

`Vfonte,k/Ik` e exatamente a razao solicitada, mas inclui o deslocamento do
ponto estrela receptor. A razao fisicamente associada a queda longitudinal
do ramo de cabo e `(Vfonte,k - VN)/Ik = Gk L/Ik`. Como a linha plana nao e
transposta, nenhuma dessas colecoes deve ser chamada de tres impedancias de
sequencia positiva.

## Componentes simetricas

|   Sequencia |   Modulo I (A) |   Angulo I (graus) |   Modulo Vfonte (V) |   Angulo Vfonte (graus) |   Modulo Vcabo (V) |   Angulo Vcabo (graus) |
|------------:|---------------:|-------------------:|--------------------:|------------------------:|-------------------:|-----------------------:|
|           0 |        0       |           -150.255 |                   0 |                     180 |          0.0681752 |               -79.1737 |
|           1 |       24.7995  |            -37.545 |                   1 |                       0 |          1         |                 0      |
|           2 |        3.19519 |            130.384 |                   0 |                     -90 |          0         |                26.5651 |

A fonte e puramente de sequencia positiva, mas a matriz nao transposta gera
corrente de sequencia negativa. Neste caso:

`I2/I1 = 12.884108054%`.

A razao de sequencia positiva no ponto de operacao e:

`V1/I1 = 0.031971427571 + j0.024572452367 ohm`

para 150 m, equivalente a:

`Z1,op = 0.213142850474 + j0.163816349113 ohm/km`.

Esse valor de ponto de operacao inclui a influencia da corrente de sequencia
negativa induzida e nao substitui o elemento diagonal `Z11` da matriz de
sequencias.

## Potencia e perdas

| Grandeza                     |   Potencia ativa (W) |   Potencia reativa (var) |
|:-----------------------------|---------------------:|-------------------------:|
| source_complex_power         |            58.9887   |                  45.3373 |
| cable_terminal_complex_power |            58.9887   |                  45.3373 |
| conductor_joule_losses       |            58.2014   |                   0      |
| screen_joule_losses          |             0.787305 |                   0      |
| total_joule_losses           |            58.9887   |                   0      |

A potencia ativa das fontes foi comparada com:

`(Pcondutores + Pblindagens) * 150 m`.

## Validacao

| Metrica                           |       Valor |   Limite | Aprovado   |
|:----------------------------------|------------:|---------:|:-----------|
| kcl_residual_magnitude_a          | 8.88178e-16 |    1e-09 | True       |
| receiver_star_spread_v            | 5.11788e-16 |    1e-09 | True       |
| receiver_star_matrix_error_v      | 1.30277e-12 |    1e-09 | True       |
| source_zero_sequence_percent      | 8.32667e-15 |    1e-09 | True       |
| source_negative_sequence_percent  | 5.55112e-15 |    1e-09 | True       |
| current_zero_sequence_percent     | 1.44372e-14 |    1e-09 | True       |
| source_active_power_error_percent | 1.96701e-11 |    1e-08 | True       |
| source_cable_power_error_percent  | 1.9101e-14  |    1e-08 | True       |
| matrix_current_A_error_percent    | 3.33709e-11 |    1e-06 | True       |
| matrix_current_B_error_percent    | 4.46777e-11 |    1e-06 | True       |
| matrix_current_C_error_percent    | 1.96749e-11 |    1e-06 | True       |

Todas as validacoes aprovadas:
`True`.

## Arquivos

- Dados por fase:
  `outputs/data/getdp_voltage_source_phase_results.csv`.
- Componentes de sequencia:
  `outputs/data/getdp_voltage_source_sequence_results.csv`.
- Balanco de potencia:
  `outputs/data/getdp_voltage_source_power_balance.csv`.
- Validacao:
  `outputs/data/getdp_voltage_source_validation.csv`.
- Fasores de corrente:
  `outputs/figures/getdp_voltage_source_currents.png`.
- Resultado bruto GetDP:
  `outputs/getdp/voltage_source_y/flat_150m/`.

## Reproducao

`python scripts/run_getdp_voltage_source_study.py`

Para reutilizar uma solucao GetDP existente:

`python scripts/run_getdp_voltage_source_study.py --reuse-existing`
