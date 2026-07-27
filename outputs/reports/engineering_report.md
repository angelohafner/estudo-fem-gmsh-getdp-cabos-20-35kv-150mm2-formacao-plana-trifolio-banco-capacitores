# Relatorio de impedancia distribuida de cabos 20/35 kV

## Resumo executivo

Foi modelado um circuito trifasico com tres cabos unipolares de aluminio de
150 mm2, um por fase, na sequencia plana `A-B-C`. Os cabos possuem diametro
externo de 39,0 mm e foram posicionados com folga de 1,0 mm, resultando em
passo entre centros de 40,0 mm. As blindagens metalicas foram consideradas
aterradas em ambas as extremidades.

Para 60 Hz e 20 C, a impedancia distribuida de sequencia positiva calculada e:

`Z1 = 0.210025 + j0.167187 ohm/km`

O modulo e `0.268444 ohm/km`, com angulo de
`38.5210 graus`.

## Cabo selecionado e fonte

Produto selecionado: **Prysmian Voltalene 20/35 kV 1x150 mm2 Al**, codigo
**46564537**.

Fonte primaria: Prysmian, catalogo oficial *Voltalene - Cabos de media tensao*,
documento `MV_003_02_PT_Voltalene_XLPE_90`.

- [Catalogo oficial Prysmian](https://latam.prysmian.com/sites/latam.prysmian.com/files/media/documents/MV_003_02_PT_Voltalene_XLPE_90.pdf)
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

| Caso        |   R (ohm/km) |   X (ohm/km) |   Modulo Z (ohm/km) |
|:------------|-------------:|-------------:|--------------------:|
| DC, 20 C    |     0.206    |     0        |            0.206    |
| 60 Hz, 20 C |     0.210025 |     0.167187 |            0.268444 |
| 60 Hz, 90 C |     0.267273 |     0.167282 |            0.315306 |

A formacao plana nao transposta produz pequenas diferencas entre as tensoes
longitudinais das fases. A grandeza recomendada para o circuito equilibrado e
a componente de sequencia positiva apresentada acima.

| Fase   | Zfase (ohm/km)       |   Modulo Zfase (ohm/km) |
|:-------|:---------------------|------------------------:|
| A      | 0.252565 + j0.170343 |                0.304641 |
| B      | 0.212695 + j0.148748 |                0.259548 |
| C      | 0.164815 + j0.182471 |                0.245885 |

## Blindagens aterradas em ambas as extremidades

| Blindagem   | I (A por 1 A de fase)   |   |I|/|Ifase| (%) |   Perda (W/m) |
|:------------|:------------------------|------------------:|--------------:|
| screen_0_A  | -0.016001 - j0.029749   |            3.378  |     3.416e-06 |
| screen_1_B  | -0.018190 + j0.012958   |            2.2334 |     1.961e-06 |
| screen_2_C  | 0.022147 + j0.029572    |            3.6946 |     4.057e-06 |

A maior corrente de blindagem foi
`3.6946%` da corrente de fase. Para
a normalizacao de 1 A por fase, as perdas totais foram
`0.000620536 W/m` nos condutores e
`0.000009433 W/m` nas blindagens.

## Sensibilidade numerica

| Estudo         | Parametro           |   Nos |   R (ohm/km) |   X (ohm/km) |   Delta modulo Z (%) |
|:---------------|:--------------------|------:|-------------:|-------------:|---------------------:|
| mesh           | mesh_scale=1.4      | 15489 |     0.210009 |     0.167067 |             0.0327   |
| mesh           | mesh_scale=1.0      | 21545 |     0.210025 |     0.167187 |             0        |
| mesh           | mesh_scale=0.8      | 27026 |     0.21003  |     0.167228 |             0.01089  |
| outer_boundary | outer_radius_m=0.75 | 19838 |     0.210013 |     0.167046 |             0.036366 |
| outer_boundary | outer_radius_m=1.00 | 21545 |     0.210025 |     0.167187 |             0        |

`Delta |Z|` e calculado em relacao ao caso nominal com raio externo de 1,0 m
e escala de malha 1,0.

## Validacao

| Verificacao                                       | Valor                                 | Limite     | Aprovado   |
|:--------------------------------------------------|:--------------------------------------|:-----------|:-----------|
| DC resistance versus catalogue                    | 1.347358e-14 %                        | <= 0.2 %   | sim        |
| Maximum imposed-current error                     | 1.023575e-15 A                        | <= 1e-7 A  | sim        |
| Maximum linear-system residual                    | 1.578907e-13                          | <= 1e-8    | sim        |
| AC resistance not below DC resistance             | 0.210025274 versus 0.206000000 ohm/km | Rac >= Rdc | sim        |
| Loss-based resistance agreement                   | 1.683345e-02 %                        | <= 0.2 %   | sim        |
| Mesh sensitivity of impedance magnitude           | 0.032700 %                            | <= 0.5 %   | sim        |
| Outer-boundary sensitivity of impedance magnitude | 0.036366 %                            | <= 0.5 %   | sim        |

### Comparacao independente com ATP/EMTP

| Metodo                    |   R1 (ohm/km) |   X1 (ohm/km) |   Modulo Z1 (ohm/km) |   Delta modulo Z1 vs. FEM (%) |
|:--------------------------|--------------:|--------------:|---------------------:|------------------------------:|
| FEM magnetodinamico 2D    |      0.210025 |      0.167187 |             0.268444 |                      0        |
| ATP/EMTP CABLE PARAMETERS |      0.209476 |      0.167431 |             0.268167 |                      0.103348 |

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
