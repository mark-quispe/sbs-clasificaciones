# Auditoría de datos — `Data/`

_Generado el 2026-10-05 00:02 con `python -m sbs_clasificaciones auditoria`. Los archivos originales no se modifican._

## 1. Resumen

- `Data/` contiene **29 reportes semestrales** (2012-03 → 2026-03) y **129 boletines mensuales** de la banca múltiple (2015-09 → 2026-05); no hay otros archivos.
- Ninguna extensión es confiable: los reportes semestrales son HTML y los boletines son xlsx o BIFF.
- Clasificadoras: **Class y Asociados S.A.** deja de calificar tras 2022-09; mayor traspaso de cartera: 30 entidades de Class y Asociados S.A. a Moodys Local PE Clasificadora de Riesgo en 2023-03.
- Reportes semestrales: 4,081 calificaciones de 104 entidades por 6 clasificadoras, escala de 13 niveles más `RET`; formato idéntico en todos los años y sin duplicados.
- **Persistencia del 94.0%** entre reportes consecutivos: el riesgo de un modelo que solo repite la calificación anterior es real y se medirá explícitamente.
- Boletines: la numeración de hojas cambia entre años; los bancos tienen hasta 7 grafías distintas; el Ratio de Capital Global llega con 1 mes(es) de rezago en 115 de 129 boletines (máximo 7); 11 boletines repiten un corte previo (11 declarados en la etiqueta).
- Solo los **bancos** tienen variables financieras: 42 de 151 pares a pronosticar para 2026-09.
- Corte de información para 2026-09: reporte 2026-03 + boletín 2026-05.

## 2. Inventario de archivos

Se encontraron **158 archivos** en `Data/`. La extensión declarada no coincide con el formato real en **145** de ellos (la detección se hace por firma de bytes, ver `fuentes/formato.py`).


| categoria | formato_real | archivos | extension | extension_coincide | desde | hasta | mb |
|---|---|---|---|---|---|---|---|
| boletin_mensual | xls_biff | 13 | .XLS | 13 | 2015-12 | 2017-02 | 31.3 |
| boletin_mensual | xlsx | 116 | .XLS | 0 | 2015-09 | 2026-05 | 185.7 |
| reporte_semestral | html | 29 | .xls | 0 | 2012-03 | 2026-03 | 1.2 |


**Clasificación de las fuentes**

1. **Reportes semestrales** — `Data/reportes_semestrales/<año>/<marzo|septiembre><año>.xls`.
2. **Boletines mensuales** — `Data/BM-00101_Boletin_Informativo_Mensual/<año>/BM-00101-<mm><año>.XLS` (Boletín Informativo Mensual de la **Banca Múltiple**).
3. **Archivos auxiliares** — 0 archivos independientes. No hay otros archivos en `Data/`; el material auxiliar está *dentro* de los boletines (hojas Carátula, Índice, Nota metodológica / Agregación EEFF).

Detalle por archivo: `inventario_archivos.csv`; detalle por hoja: `inventario_hojas_boletin.csv`.

## 3. Reportes semestrales

### 3.1 Formato y estructura

- Los 29 archivos `.xls` son **HTML** exportado por la web de la SBS (una tabla `gridStyle`). Se leen con BeautifulSoup (`fuentes/semestral.py`).
- Cabeceras distintas entre archivos: **1** — el formato no cambió entre 2012 y 2026.
- Columnas: `Tipo de Entidad | Entidad | Apoyo y Asociados Internacionales | Class y Asociados S.A. | JCR Latino America | Microrate | Moodys Local PE Clasificadora de Riesgo | PCR (Pacific Credit Rating)`.
- Cada celda de clasificadora contiene la **categoría** y una **flecha** de cambio (↑/↓) respecto del reporte anterior.
- Registros: 2,018 filas entidad-reporte → **4,081 calificaciones** (una por entidad × clasificadora × periodo).

### 3.2 Rango temporal

- Periodos: **2012-03 → 2026-03** (29 reportes semestrales, marzo y septiembre). Faltantes en el rango: **ninguno**.
- Las instrucciones mencionan 2015-2026; `Data/` incluye además 2012-2014 en los reportes semestrales.

### 3.3 Volumen por periodo


| periodo | entidades | calificaciones | pares_posibles | pct_celdas_vacias | entidades_nuevas | entidades_que_salen |
|---|---|---|---|---|---|---|
| 2012-03 | 67 | 134 | 402 | 66.7 | 67 | 1 |
| 2012-09 | 68 | 137 | 408 | 66.4 | 2 | 1 |
| 2013-03 | 67 | 135 | 402 | 66.4 | 0 | 1 |
| 2013-09 | 69 | 143 | 414 | 65.5 | 3 | 0 |
| 2014-03 | 70 | 144 | 420 | 65.7 | 1 | 1 |
| 2014-09 | 73 | 148 | 438 | 66.2 | 4 | 0 |
| 2015-03 | 73 | 147 | 438 | 66.4 | 0 | 2 |
| 2015-09 | 73 | 144 | 438 | 67.1 | 2 | 2 |
| 2016-03 | 72 | 145 | 432 | 66.4 | 1 | 3 |
| 2016-09 | 70 | 145 | 420 | 65.5 | 1 | 0 |
| 2017-03 | 72 | 150 | 432 | 65.3 | 2 | 0 |
| 2017-09 | 72 | 150 | 432 | 65.3 | 0 | 1 |
| 2018-03 | 69 | 145 | 414 | 65 | 0 | 1 |
| 2018-09 | 70 | 143 | 420 | 66 | 0 | 0 |
| 2019-03 | 69 | 144 | 414 | 65.2 | 0 | 1 |
| 2019-09 | 69 | 142 | 414 | 65.7 | 0 | 1 |
| 2020-03 | 68 | 138 | 408 | 66.2 | 1 | 1 |
| 2020-09 | 68 | 140 | 408 | 65.7 | 0 | 1 |
| 2021-03 | 67 | 136 | 402 | 66.2 | 0 | 0 |
| 2021-09 | 68 | 138 | 408 | 66.2 | 1 | 1 |
| 2022-03 | 69 | 136 | 414 | 67.1 | 2 | 1 |
| 2022-09 | 69 | 135 | 414 | 67.4 | 1 | 2 |
| 2023-03 | 68 | 135 | 408 | 66.9 | 1 | 0 |
| 2023-09 | 68 | 134 | 408 | 67.2 | 0 | 2 |
| 2024-03 | 68 | 136 | 408 | 66.7 | 2 | 1 |
| 2024-09 | 68 | 136 | 408 | 66.7 | 1 | 1 |
| 2025-03 | 67 | 135 | 402 | 66.4 | 0 | 0 |
| 2025-09 | 67 | 135 | 402 | 66.4 | 0 | 0 |
| 2026-03 | 79 | 151 | 474 | 68.1 | 12 | 0 |

`pct_celdas_vacias`: proporción de la matriz entidad × 6 clasificadoras sin calificación. Es estructural: cada entidad es calificada por 1-3 clasificadoras, no por todas.

### 3.4 Empresas clasificadoras

Calificaciones publicadas por clasificadora y periodo:


| periodo | Apoyo y Asociados Internacionales | Class y Asociados S.A. | JCR Latino America | Microrate | Moodys Local PE Clasificadora de Riesgo | PCR (Pacific Credit Rating) |
|---|---|---|---|---|---|---|
| 2012-03 | 24 | 49 | 0 | 2 | 34 | 25 |
| 2012-09 | 27 | 50 | 0 | 0 | 35 | 25 |
| 2013-03 | 26 | 49 | 0 | 0 | 35 | 25 |
| 2013-09 | 30 | 50 | 0 | 2 | 36 | 25 |
| 2014-03 | 30 | 50 | 0 | 3 | 36 | 25 |
| 2014-09 | 30 | 51 | 0 | 5 | 36 | 26 |
| 2015-03 | 30 | 50 | 0 | 7 | 35 | 25 |
| 2015-09 | 32 | 47 | 0 | 8 | 33 | 24 |
| 2016-03 | 32 | 48 | 0 | 8 | 32 | 25 |
| 2016-09 | 32 | 48 | 0 | 7 | 31 | 27 |
| 2017-03 | 33 | 51 | 0 | 7 | 31 | 28 |
| 2017-09 | 36 | 52 | 0 | 6 | 28 | 28 |
| 2018-03 | 33 | 49 | 0 | 5 | 28 | 30 |
| 2018-09 | 33 | 48 | 0 | 5 | 26 | 31 |
| 2019-03 | 33 | 49 | 1 | 5 | 27 | 29 |
| 2019-09 | 32 | 47 | 2 | 4 | 28 | 29 |
| 2020-03 | 30 | 46 | 2 | 4 | 28 | 28 |
| 2020-09 | 29 | 47 | 4 | 5 | 27 | 28 |
| 2021-03 | 29 | 45 | 4 | 6 | 25 | 27 |
| 2021-09 | 31 | 42 | 6 | 6 | 26 | 27 |
| 2022-03 | 30 | 41 | 5 | 6 | 26 | 28 |
| 2022-09 | 31 | 32 | 9 | 7 | 25 | 31 |
| 2023-03 | 31 | 0 | 9 | 8 | 55 | 32 |
| 2023-09 | 31 | 0 | 10 | 7 | 52 | 34 |
| 2024-03 | 32 | 0 | 9 | 7 | 53 | 35 |
| 2024-09 | 33 | 0 | 9 | 6 | 52 | 36 |
| 2025-03 | 36 | 0 | 11 | 6 | 51 | 31 |
| 2025-09 | 37 | 0 | 14 | 5 | 51 | 28 |
| 2026-03 | 39 | 0 | 23 | 7 | 51 | 31 |


Actividad de cada clasificadora:


| clasificadora | desde | hasta | reportes | activa_en_ultimo_reporte |
|---|---|---|---|---|
| Apoyo y Asociados Internacionales | 2012-03 | 2026-03 | 29 | True |
| Class y Asociados S.A. | 2012-03 | 2022-09 | 22 | False |
| JCR Latino America | 2019-03 | 2026-03 | 15 | True |
| Microrate | 2012-03 | 2026-03 | 27 | True |
| Moodys Local PE Clasificadora de Riesgo | 2012-03 | 2026-03 | 29 | True |
| PCR (Pacific Credit Rating) | 2012-03 | 2026-03 | 29 | True |


- **Class y Asociados S.A.** no publica calificaciones después de **2022-09**.


Traspasos de cartera (entidades que en un mismo reporte pierden una clasificadora y ganan otra; flujos de 3 o más entidades):


| periodo | de | a | entidades | ejemplos |
|---|---|---|---|---|
| 2022-09 | Class y Asociados S.A. | JCR Latino America | 3 | AVLA Perú, CMAC HUANCAYO, Liberty Seguros |
| 2022-09 | Class y Asociados S.A. | PCR (Pacific Credit Rating) | 4 | BANCO RIPLEY, BANK OF CHINA (PERU), Interseguro, Protecta |
| 2023-03 | Class y Asociados S.A. | Moodys Local PE Clasificadora de Riesgo | 30 | BANBIF, BANCO BCI, BANCO EFECTIVA, BANCO FALABELLA |
| 2025-03 | PCR (Pacific Credit Rating) | Apoyo y Asociados Internacionales | 3 | EMP.CRED.SANTANDER, La Positiva, La Positiva Vida |


Un traspaso corta la historia del par (entidad, clasificadora): la calificación previa *de la misma clasificadora* no existe, pero sí la de la clasificadora anterior. Los nombres de columna son los vigentes (p.ej. *Moodys Local PE* figura desde 2012).

### 3.5 Tipos de entidad


| tipo_entidad | entidades | calificaciones | ultimo_periodo |
|---|---|---|---|
| Banco | 24 | 1339 | 2026-03 |
| Seguros | 22 | 1035 | 2026-03 |
| Caja Municipal de Ahorro y Crédito | 13 | 738 | 2026-03 |
| Caja Rural de Ahorro y Crédito | 13 | 431 | 2026-03 |
| Financiera | 10 | 394 | 2026-03 |
| Empresa de Créditos | 8 | 68 | 2026-03 |
| Fondo | 1 | 54 | 2026-03 |
| Afianzadora y de Garantías | 1 | 10 | 2026-03 |
| Cooperativa de Ahorro y Crédito - Nivel 3 | 7 | 7 | 2026-03 |
| Cooperativa de Ahorro y Crédito - Nivel 2 B | 3 | 3 | 2026-03 |
| Cooperativa de Ahorro y Crédito - Nivel 2 A | 2 | 2 | 2026-03 |

Último reporte (2026-03):


| tipo_entidad | entidades |
|---|---|
| Afianzadora y de Garantías | 1 |
| Banco | 23 |
| Caja Municipal de Ahorro y Crédito | 11 |
| Caja Rural de Ahorro y Crédito | 5 |
| Cooperativa de Ahorro y Crédito - Nivel 2 A | 2 |
| Cooperativa de Ahorro y Crédito - Nivel 2 B | 3 |
| Cooperativa de Ahorro y Crédito - Nivel 3 | 7 |
| Empresa de Créditos | 3 |
| Financiera | 6 |
| Fondo | 1 |
| Seguros | 17 |

### 3.6 Categorías de clasificación

Escala ordinal de 13 niveles (A+ mejor … E peor). Categorías fuera de la escala: **RET** (`RET` = calificación retirada).


| categoria | calificaciones |
|---|---|
| A+ | 595 |
| A | 1054 |
| A- | 633 |
| B+ | 492 |
| B | 280 |
| B- | 346 |
| C+ | 171 |
| C | 246 |
| C- | 130 |
| D+ | 73 |
| D | 44 |
| D- | 8 |
| E | 6 |
| RET | 3 |


Por clasificadora:


| clasificadora | A+ | A | A- | B+ | B | B- | C+ | C | C- | D+ | D | D- | E | RET |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Apoyo y Asociados Internacionales | 190 | 238 | 117 | 139 | 50 | 51 | 17 | 61 | 28 | 16 | 5 | 0 | 0 | 0 |
| Class y Asociados S.A. | 82 | 216 | 169 | 135 | 87 | 142 | 61 | 76 | 36 | 24 | 7 | 4 | 2 | 0 |
| JCR Latino America | 0 | 22 | 29 | 10 | 12 | 22 | 6 | 8 | 1 | 2 | 4 | 0 | 2 | 0 |
| Microrate | 0 | 0 | 0 | 3 | 14 | 28 | 16 | 28 | 21 | 31 | 12 | 1 | 0 | 0 |
| Moodys Local PE Clasificadora de Riesgo | 194 | 296 | 167 | 123 | 67 | 74 | 44 | 35 | 27 | 0 | 3 | 0 | 0 | 3 |
| PCR (Pacific Credit Rating) | 129 | 282 | 151 | 82 | 50 | 29 | 27 | 38 | 17 | 0 | 13 | 3 | 2 | 0 |

### 3.7 Identificadores y duplicados

- No existe código SBS, RUC ni otro identificador: la llave natural es **(periodo, entidad, clasificadora)**.
- Duplicados de esa llave: **0**. Entidades repetidas dentro de un mismo reporte: **0**.
- Filas de entidad sin ninguna calificación: **1**.

| periodo | tipo_entidad | entidad |
|---|---|---|
| 2012-03 | Banco | BANPRUEBA S.A. |

### 3.8 Nomenclatura de instituciones

- Ninguna entidad cambia de `tipo_entidad` a lo largo de la historia (entidades con más de un tipo: **0**), y los nombres son los vigentes: por ejemplo *ALFIN BANCO* aparece desde 2012 aunque hasta 2021 se llamaba Banco Azteca, y *COMPARTAMOS BANCO* figura como `Banco` desde 2012 aunque era financiera hasta 2025 (ver §4.4). **La SBS exporta la historia con la denominación y el tipo actuales.** Esto unifica los nombres entre años (no hay que conciliar renombres dentro de esta fuente), pero `tipo_entidad` refleja información posterior a cada periodo (§6).
- Nombres parecidos que corresponden a entidades distintas o absorbidas (revisión manual; no se fusionan):


| nombre_a | nombre_b | similitud |
|---|---|---|
| Pacifico Seguros-Abs | Pacífico Seguros | 0.89 |
| La Positiva | La Positiva Vida | 0.81 |
| CMAC CUSCO | CMAC PISCO | 0.8 |
| Mapfre Peru (Abs) | Mapfre Perú | 0.79 |
| CMAC ICA | CMAC TACNA | 0.78 |
| CMAC ICA | CMAC PIURA | 0.78 |
| BANCO BCI | BANCO GNB | 0.78 |
| CMAC ICA | CMAC PAITA | 0.78 |
| CMAC ICA | CMAC PISCO | 0.78 |
| BANCOM | MIBANCO | 0.77 |
| CMAC MAYNAS | CMAC TACNA | 0.76 |
| CITIBANK DEL PERU | SCOTIABANK PERU | 0.75 |

- Entidades con 1-2 reportes de historia: **15** de 104 (p.ej. las cooperativas que debutan en 2026-03). Detalle: `semestral_ciclo_vida_entidades.csv`.

### 3.9 Dinámica de las calificaciones (riesgo de persistencia)

- Pares consecutivos (misma entidad y clasificadora, reporte anterior): **3,745**.
- **Persistencia: 94.0%**. Solo **226** pares cambian de categoría. Un modelo que repite la calificación anterior obtiene esa exactitud sin aprender nada; las métricas del proyecto deben medirse **contra ese baseline** y sobre los cambios.

Magnitud del cambio (niveles; positivo = baja de calificación):


| delta_niveles | pares |
|---|---|
| -6 | 1 |
| -4 | 1 |
| -2 | 2 |
| -1 | 99 |
| 0 | 3519 |
| 1 | 107 |
| 2 | 10 |
| 3 | 2 |
| 4 | 1 |
| 5 | 2 |
| 6 | 1 |


Cambios por periodo destino:


| periodo | pares | suben | bajan | pct_cambio |
|---|---|---|---|---|
| 2012-09 | 131 | 1 | 2 | 2.3 |
| 2013-03 | 135 | 2 | 7 | 6.7 |
| 2013-09 | 131 | 6 | 8 | 10.7 |
| 2014-03 | 139 | 11 | 7 | 12.9 |
| 2014-09 | 137 | 0 | 4 | 2.9 |
| 2015-03 | 144 | 2 | 8 | 6.9 |
| 2015-09 | 137 | 5 | 4 | 6.6 |
| 2016-03 | 140 | 5 | 3 | 5.7 |
| 2016-09 | 139 | 2 | 3 | 3.6 |
| 2017-03 | 141 | 5 | 3 | 5.7 |
| 2017-09 | 143 | 3 | 4 | 4.9 |
| 2018-03 | 140 | 5 | 3 | 5.7 |
| 2018-09 | 139 | 5 | 6 | 7.9 |
| 2019-03 | 138 | 10 | 3 | 9.4 |
| 2019-09 | 138 | 1 | 2 | 2.2 |
| 2020-03 | 137 | 0 | 7 | 5.1 |
| 2020-09 | 133 | 0 | 4 | 3 |
| 2021-03 | 133 | 2 | 3 | 3.8 |
| 2021-09 | 129 | 4 | 10 | 10.9 |
| 2022-03 | 133 | 3 | 7 | 7.5 |
| 2022-09 | 124 | 4 | 4 | 6.5 |
| 2023-03 | 102 | 5 | 3 | 7.8 |
| 2023-09 | 131 | 4 | 6 | 7.6 |
| 2024-03 | 130 | 2 | 1 | 2.3 |
| 2024-09 | 131 | 3 | 6 | 6.9 |
| 2025-03 | 129 | 5 | 2 | 5.4 |
| 2025-09 | 128 | 0 | 2 | 1.6 |
| 2026-03 | 133 | 8 | 1 | 6.8 |


Coherencia de la flecha publicada con el cambio observado:


| cambio | baja | mantiene | sube |
|---|---|---|---|
| baja | 123 | 0 | 0 |
| mantiene | 0 | 3519 | 0 |
| sube | 0 | 0 | 103 |

La flecha del periodo **t** se deriva de comparar t con t-1: usarla para predecir t es **fuga**. La flecha de t-1 sí es información disponible.

Calificaciones retiradas (`RET`):


| periodo | entidad | clasificadora | categoria_previa | categoria |
|---|---|---|---|---|
| 2024-03 | CMAC SULLANA | Moodys Local PE Clasificadora de Riesgo | C | RET |
| 2024-09 | FINANC. CREDINKA | Moodys Local PE Clasificadora de Riesgo | C- | RET |
| 2026-03 | CMAC CUSCO | Moodys Local PE Clasificadora de Riesgo | B+ | RET |

### 3.10 Discrepancia entre clasificadoras

- Entidad-periodo con 2 o más calificaciones: 94.2%. De ellas, 25.7% tienen al menos una diferencia de nivel.


| rango_niveles | entidad_periodo |
|---|---|
| 0 | 1413 |
| 1 | 464 |
| 2 | 21 |
| 3 | 3 |

## 4. Boletines mensuales (BM-00101, Banca Múltiple)

### 4.1 Formato

- 129 libros con extensión `.XLS`: formato real por año:


| anio | xls_biff | xlsx |
|---|---|---|
| 2015 | 1 | 3 |
| 2016 | 11 | 1 |
| 2017 | 1 | 11 |
| 2018 | 0 | 12 |
| 2019 | 0 | 12 |
| 2020 | 0 | 12 |
| 2021 | 0 | 12 |
| 2022 | 0 | 12 |
| 2023 | 0 | 12 |
| 2024 | 0 | 12 |
| 2025 | 0 | 12 |
| 2026 | 0 | 5 |

Se leen con `openpyxl` (xlsx) o `xlrd` (BIFF) según la firma del archivo.

### 4.2 Cobertura temporal

- Meses: **2015-09 → 2026-05**. Meses faltantes en el rango: **ninguno**.
- Fecha de corte impresa en la hoja de indicadores distinta del mes del nombre de archivo: **0** libros.

### 4.3 Estructura de hojas

- Hojas por libro: mín 56, mediana 62, máx 84 (moda 62). Libros con un número de hojas distinto de la moda:


| archivo | periodo | hojas |
|---|---|---|
| BM-00101-ab2016.XLS | 2016-04 | 60 |
| BM-00101-ab2017.XLS | 2017-04 | 60 |
| BM-00101-ab2018.XLS | 2018-04 | 60 |
| BM-00101-ab2019.XLS | 2019-04 | 60 |
| BM-00101-ab2025.XLS | 2025-04 | 63 |
| BM-00101-ag2016.XLS | 2016-08 | 60 |
| BM-00101-ag2017.XLS | 2017-08 | 60 |
| BM-00101-ag2018.XLS | 2018-08 | 60 |
| BM-00101-ag2019.XLS | 2019-08 | 60 |
| BM-00101-di2015.XLS | 2015-12 | 60 |
| BM-00101-di2016.XLS | 2016-12 | 60 |
| BM-00101-di2017.XLS | 2017-12 | 60 |
| BM-00101-di2018.XLS | 2018-12 | 60 |
| BM-00101-di2019.XLS | 2019-12 | 60 |
| BM-00101-di2025.XLS | 2025-12 | 61 |
| BM-00101-en2016.XLS | 2016-01 | 60 |
| BM-00101-en2017.XLS | 2017-01 | 60 |
| BM-00101-en2018.XLS | 2018-01 | 60 |
| BM-00101-en2019.XLS | 2019-01 | 60 |
| BM-00101-en2026.XLS | 2026-01 | 56 |
| BM-00101-fe2016.XLS | 2016-02 | 60 |
| BM-00101-fe2017.XLS | 2017-02 | 60 |
| BM-00101-fe2018.XLS | 2018-02 | 60 |
| BM-00101-fe2019.XLS | 2019-02 | 60 |
| BM-00101-fe2026.XLS | 2026-02 | 61 |
| BM-00101-jl2016.XLS | 2016-07 | 60 |
| BM-00101-jl2017.XLS | 2017-07 | 60 |
| BM-00101-jl2018.XLS | 2018-07 | 60 |
| BM-00101-jl2019.XLS | 2019-07 | 60 |
| BM-00101-jn2016.XLS | 2016-06 | 60 |
| BM-00101-jn2017.XLS | 2017-06 | 60 |
| BM-00101-jn2018.XLS | 2018-06 | 60 |
| BM-00101-jn2019.XLS | 2019-06 | 60 |
| BM-00101-jn2025.XLS | 2025-06 | 63 |
| BM-00101-ma2016.XLS | 2016-03 | 60 |
| BM-00101-ma2017.XLS | 2017-03 | 60 |
| BM-00101-ma2018.XLS | 2018-03 | 60 |
| BM-00101-ma2019.XLS | 2019-03 | 60 |
| BM-00101-ma2026.XLS | 2026-03 | 84 |
| BM-00101-my2016.XLS | 2016-05 | 60 |
| BM-00101-my2017.XLS | 2017-05 | 60 |
| BM-00101-my2018.XLS | 2018-05 | 60 |
| BM-00101-my2019.XLS | 2019-05 | 60 |
| BM-00101-no2015.XLS | 2015-11 | 60 |
| BM-00101-no2016.XLS | 2016-11 | 60 |
| BM-00101-no2017.XLS | 2017-11 | 60 |
| BM-00101-no2018.XLS | 2018-11 | 60 |
| BM-00101-no2019.XLS | 2019-11 | 60 |
| BM-00101-oc2015.XLS | 2015-10 | 60 |
| BM-00101-oc2016.XLS | 2016-10 | 60 |
| BM-00101-oc2017.XLS | 2017-10 | 60 |
| BM-00101-oc2018.XLS | 2018-10 | 60 |
| BM-00101-oc2019.XLS | 2019-10 | 60 |
| BM-00101-se2015.XLS | 2015-09 | 60 |
| BM-00101-se2016.XLS | 2016-09 | 60 |
| BM-00101-se2017.XLS | 2017-09 | 60 |
| BM-00101-se2018.XLS | 2018-09 | 60 |
| BM-00101-se2019.XLS | 2019-09 | 60 |
| BM-00101-se2025.XLS | 2025-09 | 63 |

- **15 hojas** que aparecen en ≥100 libros **cambian de número** a lo largo del tiempo (se insertan hojas como *Agregación EEFF* o *Estructura de Inversiones* y el orden varía). Por eso las hojas se identifican **por título**, nunca por número.


| titulo | libros | desde | hasta | nombres_de_hoja |
|---|---|---|---|---|
| Distribución de Oficinas de las Empresas Bancarias en el Departamento de Lima y | 129 | 2015-09 | 2026-05 | 48, 49 |
| Distribución de Oficinas por Zona Geográfica de las Empresas Bancarias | 129 | 2015-09 | 2026-05 | 47, 48 |
| Estructura de los Créditos Directos por Departamento y Empresa Bancaria | 129 | 2015-09 | 2026-05 | 50, 51 |
| Nuevos créditos corporativos, a grandes, medianas, pequeñas y a micro empresas por sector económico y Empresa Bancaria | 129 | 2015-09 | 2026-05 | 58, 59 |
| Nuevos Créditos Hipotecarios para Vivienda por Empresa Bancaria | 129 | 2015-09 | 2026-05 | 57, 58, 57  |
| Número de Personas por Tipo de Depósito y Empresa Bancaria | 129 | 2015-09 | 2026-05 | 53, 54 |
| Número de Tarjetas de Crédito por Tipo de Crédito y Empresa Bancaria | 129 | 2015-09 | 2026-05 | 56, 57 |
| Número de tarjetas de débito por Empresa Bancaria | 129 | 2015-09 | 2026-05 | 54, 55 |
| Ranking de Créditos Directos por Tipo de Crédito | 129 | 2015-09 | 2026-05 | 44, 45 |
| Ranking de Créditos, Depósitos y Patrimonio | 129 | 2015-09 | 2026-05 | 43, 44 |
| Ranking de Depósitos por Tipo | 129 | 2015-09 | 2026-05 | 46, 47 |
| Ranking de Principales Modalidades de Créditos Directos | 129 | 2015-09 | 2026-05 | 45, 46 |
| Depósitos y Créditos por Oficina y Empresa Bancaria | 128 | 2015-09 | 2026-05 | 49, 50 |
| Estructura de los Depósitos por Departamento y Empresa Bancaria | 128 | 2015-09 | 2026-05 | 51, 52 |
| Número de Deudores con Crédito Directo por Empresa Bancaria | 128 | 2015-09 | 2026-05 | 55, 56 |

- Las tablas *por empresa bancaria* tienen bancos en columnas en **bloques horizontales** que repiten la columna de etiquetas; Balance y Resultados añaden sub-columnas MN / ME / TOTAL y bloques verticales (Activo / Pasivo). Catálogo completo de títulos: `boletin_titulos_hoja.csv`.

### 4.4 Nomenclatura de bancos entre años

Grafías originales por entidad canónica (solo entidades con más de una grafía). Incluye notas al pie pegadas al nombre (`*`, `**`, `1/`), renombres y la coletilla *con sucursales en el exterior*:


| entidad | entidad_original | desde | hasta | meses | hojas |
|---|---|---|---|---|---|
| ALFIN BANCO | B. Azteca Perú | 2015-09 | 2021-10 | 74 | indicadores |
| ALFIN BANCO | Banco Azteca Perú | 2015-09 | 2021-10 | 74 | balance, resultados |
| ALFIN BANCO | Alfin Banco* 1/ | 2021-11 | 2021-11 | 1 | resultados |
| ALFIN BANCO | Alfin Banco* 2/ | 2021-11 | 2021-11 | 1 | balance |
| ALFIN BANCO | Alfin Banco*** 1/ | 2021-11 | 2021-11 | 1 | indicadores |
| ALFIN BANCO | Alfin Banco | 2021-12 | 2026-05 | 54 | balance, indicadores, resultados |
| BANBIF | B. Interamericano de Finanzas | 2015-09 | 2026-05 | 129 | indicadores |
| BANBIF | Banco Interamericano de Finanzas | 2015-09 | 2026-05 | 129 | balance, resultados |
| BANCO BCI | B. BCI Perú*** | 2022-07 | 2022-09 | 3 | indicadores |
| BANCO BCI | Banco BCI Perú* | 2022-07 | 2022-09 | 3 | balance, resultados |
| BANCO BCI | B. BCI Perú | 2022-10 | 2026-05 | 44 | indicadores |
| BANCO BCI | Banco BCI Perú | 2022-10 | 2026-05 | 44 | balance, resultados |
| BANCO DE CREDITO | B. De Crédito del Perú (con sucursales en el exterior) | 2015-09 | 2026-05 | 129 | indicadores |
| BANCO DE CREDITO | Banco de Crédito con Sucursales en el Exterior | 2015-09 | 2026-05 | 129 | balance, resultados |
| BANCO DE CREDITO | Banco de Crédito del Perú | 2018-10 | 2018-10 | 1 | balance |
| BANCO FALABELLA | B. Falabella Perú | 2015-09 | 2026-05 | 129 | indicadores |
| BANCO FALABELLA | Banco Falabella Perú | 2015-09 | 2026-05 | 129 | balance, resultados |
| BANCO GNB | B. GNB HSBC Bank Perú | 2015-09 | 2026-05 | 128 | indicadores |
| BANCO GNB | Banco GNB | 2015-09 | 2026-05 | 128 | balance, resultados |
| BANCO GNB | B. GNB** HSBC Bank Perú | 2017-12 | 2017-12 | 1 | indicadores |
| BANCO GNB | Banco GNB* | 2017-12 | 2017-12 | 1 | balance, resultados |
| BANCO PICHINCHA | B. Financiero | 2015-09 | 2018-11 | 38 | indicadores |
| BANCO PICHINCHA | Banco Financiero | 2015-09 | 2018-11 | 38 | balance, resultados |
| BANCO PICHINCHA | B. Pichincha** | 2018-08 | 2018-08 | 1 | indicadores |
| BANCO PICHINCHA | Banco Pichincha* | 2018-08 | 2018-08 | 1 | balance, resultados |
| BANCO PICHINCHA | B. Pichincha | 2018-12 | 2026-05 | 90 | indicadores |
| BANCO PICHINCHA | Banco Pichincha | 2018-12 | 2026-05 | 90 | balance, resultados |
| BANCO RIPLEY | B. Ripley | 2015-09 | 2026-05 | 129 | indicadores |
| BANCO RIPLEY | Banco Ripley | 2015-09 | 2026-05 | 129 | balance, resultados |
| BANCOM | B. De Comercio | 2015-09 | 2023-07 | 95 | indicadores |
| BANCOM | Banco de Comercio | 2015-09 | 2026-05 | 124 | balance, resultados |
| BANCOM | BANCOM | 2023-08 | 2026-05 | 34 | balance, indicadores, resultados |
| BANK OF CHINA (PERU) | Bank of China* | 2020-07 | 2020-07 | 1 | balance, resultados |
| BANK OF CHINA (PERU) | Bank of China*** | 2020-07 | 2020-07 | 1 | indicadores |
| BANK OF CHINA (PERU) | B. China Perú | 2020-08 | 2024-06 | 47 | indicadores |
| BANK OF CHINA (PERU) | Banco de China Perú | 2020-08 | 2020-08 | 1 | balance, resultados |
| BANK OF CHINA (PERU) | Bank of China | 2020-09 | 2026-05 | 69 | balance, indicadores, resultados |
| BBVA | B. Continental | 2015-09 | 2019-05 | 45 | indicadores |
| BBVA | Banco Continental | 2015-09 | 2019-05 | 45 | balance, resultados |
| BBVA | B. BBVA Perú* | 2019-06 | 2019-06 | 1 | indicadores |
| BBVA | Banco BBVA Perú* | 2019-06 | 2019-06 | 1 | balance, resultados |
| BBVA | B. BBVA Perú | 2019-07 | 2026-05 | 83 | indicadores |
| BBVA | Banco BBVA Perú | 2019-07 | 2026-05 | 83 | balance, resultados |
| BN. SANTANDER CONS. | Santander Consumer Bank | 2025-06 | 2026-05 | 12 | balance, indicadores, resultados |
| BN. SANTANDER CONS. | Santander Consumer Bank* | 2025-06 | 2026-05 | 11 | balance, resultados |
| CITIBANK DEL PERU | Citibank | 2015-09 | 2026-05 | 126 | balance, indicadores, resultados |
| CITIBANK DEL PERU | Citibank*** | 2023-08 | 2023-10 | 3 | balance, indicadores, resultados |
| COMPARTAMOS BANCO | Compartamos Banco | 2025-01 | 2026-05 | 17 | balance, indicadores, resultados |
| COMPARTAMOS BANCO | Compartamos Banco* | 2025-01 | 2025-05 | 5 | balance, resultados |
| COMPARTAMOS BANCO | Compartamos Banco*** | 2025-01 | 2025-04 | 3 | indicadores |
| CRAC CENCOSUD SCOTIA | B. Cencosud | 2015-09 | 2019-02 | 42 | indicadores |
| CRAC CENCOSUD SCOTIA | Banco Cencosud | 2015-09 | 2019-02 | 42 | balance, resultados |
| DEUTSCHE BANK PERU | Deutsche Bank Perù | 2015-09 | 2016-06 | 10 | balance |
| DEUTSCHE BANK PERU | Deutsche Bank Perú | 2015-09 | 2016-06 | 10 | indicadores, resultados |
| ICBC PERU BANK S.A. | B. ICBC | 2015-09 | 2026-05 | 129 | indicadores |
| ICBC PERU BANK S.A. | Banco ICBC | 2015-09 | 2026-05 | 129 | balance, resultados |
| INTERBANK | Interbank (con sucursales en el exterior) | 2015-09 | 2020-12 | 64 | indicadores |
| INTERBANK | Interbank Perú con Sucursales en el Exterior | 2015-09 | 2020-12 | 64 | balance, resultados |
| INTERBANK | Interbank | 2021-01 | 2026-05 | 65 | balance, indicadores, resultados |
| INTERBANK | Interbank*** | 2021-01 | 2021-01 | 1 | indicadores |
| SANTANDER PERU | B. Santander Perú | 2015-09 | 2026-05 | 129 | indicadores |
| SANTANDER PERU | Banco Santander Perú | 2015-09 | 2026-05 | 129 | balance, resultados |
| SCOTIABANK PERU | Scotiabank Perú (con Sucursales en el Exterior) | 2015-09 | 2016-12 | 16 | indicadores |
| SCOTIABANK PERU | Scotiabank Perú con Sucursales en el Exterior | 2015-09 | 2016-12 | 16 | balance, resultados |
| SCOTIABANK PERU | Scotiabank Perú* | 2017-01 | 2017-11 | 9 | balance, resultados |
| SCOTIABANK PERU | Scotiabank Perú** | 2017-01 | 2017-01 | 1 | indicadores |
| SCOTIABANK PERU | Scotiabank Perú | 2017-02 | 2026-05 | 112 | balance, indicadores, resultados |
| __SISTEMA_BANCA_MULTIPLE__ | Total Banca Múltiple (con sucursales en el exterior) | 2015-09 | 2025-12 | 124 | indicadores |
| __SISTEMA_BANCA_MULTIPLE__ | Total Banca Múltiple Incluye Sucursales en el Exterior | 2015-09 | 2026-05 | 128 | balance, resultados |
| __SISTEMA_BANCA_MULTIPLE__ | Total Banca Múltiple Incluye Sucursales en el Exterior* | 2017-01 | 2017-01 | 1 | balance |
| __SISTEMA_BANCA_MULTIPLE__ | Total Banca Múltiple | 2018-10 | 2018-10 | 1 | balance |
| __SISTEMA_BANCA_MULTIPLE__ | Total Banca Múltiple Incluye Sucursales en el Exterior** | 2021-01 | 2021-01 | 1 | balance |
| __SISTEMA_BANCA_MULTIPLE__ | Total Banca Múltiple* Incluye Sucursales en el Exterior | 2021-01 | 2021-01 | 1 | resultados |
| __SISTEMA_BANCA_MULTIPLE__ | Total Banca Múltiple (con sucursales en el exterior) 1/ | 2026-01 | 2026-05 | 5 | indicadores |

Cuando una hoja publica la entidad **con y sin** sucursales en el exterior (BCP, Interbank, Scotiabank y el total del sistema en Balance/Resultados), se conserva la versión **con sucursales**, que es la entidad legal completa y la única publicada en Indicadores. Filas descartadas por esa regla:

- `indicadores`: ninguna
- `balance`: Banco de Crédito del Perú (35,990 filas, 2015-09→2026-05); Interbank (17,856 filas, 2015-09→2020-12); Scotiabank Perú (4,464 filas, 2015-09→2016-12); Total Banca Múltiple (35,990 filas, 2015-09→2026-05)
- `resultados`: Banco de Crédito del Perú (21,672 filas, 2015-09→2026-05); Interbank (10,752 filas, 2015-09→2020-12); Scotiabank Perú (2,688 filas, 2015-09→2016-12); Total Banca Múltiple (21,672 filas, 2015-09→2026-05)

- Entidades sin mapear al catálogo semestral: `indicadores`: 0, `balance`: 0, `resultados`: 0. Duplicados tras el mapeo: `indicadores`: 0, `balance`: 0, `resultados`: 0.
- Bancos por mes: entre 15 y 19 (sin contar el total del sistema).


| entidad | desde | hasta | meses |
|---|---|---|---|
| ALFIN BANCO | 2015-09 | 2026-05 | 129 |
| BANBIF | 2015-09 | 2026-05 | 129 |
| BANCO BCI | 2022-07 | 2026-05 | 47 |
| BANCO DE CREDITO | 2015-09 | 2026-05 | 129 |
| BANCO FALABELLA | 2015-09 | 2026-05 | 129 |
| BANCO GNB | 2015-09 | 2026-05 | 129 |
| BANCO PICHINCHA | 2015-09 | 2026-05 | 129 |
| BANCO RIPLEY | 2015-09 | 2026-05 | 129 |
| BANCOM | 2015-09 | 2026-05 | 129 |
| BANK OF CHINA (PERU) | 2020-07 | 2026-05 | 71 |
| BBVA | 2015-09 | 2026-05 | 129 |
| BN. SANTANDER CONS. | 2025-06 | 2026-05 | 12 |
| CITIBANK DEL PERU | 2015-09 | 2026-05 | 129 |
| COMPARTAMOS BANCO | 2025-01 | 2026-05 | 17 |
| CRAC CENCOSUD SCOTIA | 2015-09 | 2019-02 | 42 |
| DEUTSCHE BANK PERU | 2015-09 | 2016-06 | 10 |
| ICBC PERU BANK S.A. | 2015-09 | 2026-05 | 129 |
| INTERBANK | 2015-09 | 2026-05 | 129 |
| MIBANCO | 2015-09 | 2026-05 | 129 |
| SANTANDER PERU | 2015-09 | 2026-05 | 129 |
| SCOTIABANK PERU | 2015-09 | 2026-05 | 129 |

### 4.5 Variables extraídas

**Indicadores Financieros** (CAMEL: solvencia, calidad de activos, eficiencia, rentabilidad, liquidez):


| variable | etiqueta | libros | desde | hasta | observaciones | completa |
|---|---|---|---|---|---|---|
| caja_y_bancos_en_me_obligaciones_a_la_vista_me_n_de_veces | Caja y Bancos en ME / Obligaciones a la Vista ME ( N° de veces) | 129 | 2015-09 | 2026-05 | 2263 | True |
| caja_y_bancos_mn_obligaciones_a_la_vista_mn_n_de_veces | Caja y Bancos MN / Obligaciones a la Vista MN ( N° de veces ) | 129 | 2015-09 | 2026-05 | 2263 | True |
| creditos_atrasados_con_mas_de_90_dias_de_atraso_creditos_directos | Créditos Atrasados con más de 90 días de atraso / Créditos Directos | 129 | 2015-09 | 2026-05 | 2241 | True |
| creditos_atrasados_criterio_sbs_creditos_directos | Créditos Atrasados (criterio SBS)* / Créditos Directos | 129 | 2015-09 | 2026-05 | 2263 | True |
| creditos_atrasados_me_criterio_sbs_creditos_directos_me | Créditos Atrasados ME (criterio SBS)* / Créditos Directos ME | 129 | 2015-09 | 2026-05 | 2263 | True |
| creditos_atrasados_mn_criterio_sbs_creditos_directos_mn | Créditos Atrasados MN (criterio SBS)* / Créditos Directos MN | 129 | 2015-09 | 2026-05 | 2263 | True |
| creditos_directos_personal_s_miles | Créditos Directos / Personal ( S/ Miles ) | 129 | 2015-09 | 2026-05 | 2263 | True |
| creditos_refinanciados_y_reestructurados_creditos_directos | Créditos Refinanciados y Reestructurados / Créditos Directos | 129 | 2015-09 | 2026-05 | 2263 | True |
| depositos_numero_de_oficinas_s_miles | Depósitos / Número de Oficinas ( S/ Miles ) | 129 | 2015-09 | 2026-05 | 2257 | True |
| gastos_de_administracion_anualizados_activo_productivo_promedio | Gastos de Administración Anualizados / Activo Productivo Promedio | 129 | 2015-09 | 2026-05 | 2255 | True |
| gastos_de_operacion_margen_financiero_total | Gastos de Operación / Margen Financiero Total | 129 | 2015-09 | 2026-05 | 2263 | True |
| ingresos_financieros_anualizados_activo_productivo_promedio | Ingresos Financieros Anualizados / Activo Productivo Promedio | 129 | 2015-09 | 2026-05 | 2255 | True |
| ingresos_financieros_ingresos_totales | Ingresos Financieros / Ingresos Totales | 129 | 2015-09 | 2026-05 | 2263 | True |
| pasivo_total_capital_social_y_reservas_n_de_veces | Pasivo Total / Capital Social y Reservas ( N° de veces ) | 129 | 2015-09 | 2026-05 | 2263 | True |
| provisiones_creditos_atrasados | Provisiones / Créditos Atrasados | 129 | 2015-09 | 2026-05 | 2263 | True |
| ratio_de_capital_global | Ratio de Capital Global (al 31/07/2023) | 129 | 2015-09 | 2026-05 | 2260 | True |
| ratio_de_liquidez_me_promedio_de_saldos_del_mes | Ratio de Liquidez ME (Promedio de saldos del mes) | 129 | 2015-09 | 2026-05 | 2263 | True |
| ratio_de_liquidez_mn_promedio_de_saldos_del_mes | Ratio de Liquidez MN (Promedio de saldos del mes) | 129 | 2015-09 | 2026-05 | 2263 | True |
| utilidad_neta_anualizada_activo_promedio | Utilidad Neta Anualizada / Activo Promedio | 129 | 2015-09 | 2026-05 | 2255 | True |
| utilidad_neta_anualizada_patrimonio_promedio | Utilidad Neta Anualizada / Patrimonio Promedio | 129 | 2015-09 | 2026-05 | 2255 | True |
| posicion_global_promedio_patrimonio_efectivo | Posición Global Promedio / Patrimonio Efectivo ** | 22 | 2015-10 | 2017-10 | 382 | False |
| cartera_atrasada_ajustada | Cartera Atrasada Ajustada ** | 5 | 2026-01 | 2026-05 | 100 | False |
| cartera_de_alto_riesgo_ajustada | Cartera de Alto Riesgo Ajustada *** | 5 | 2026-01 | 2026-05 | 100 | False |

- **Balance**: 93 variables (cuentas jerárquicas × MN/ME/TOTAL); 93 presentes en los 129 libros. Detalle: `boletin_variables_balance.csv`.
- **Resultados**: 57 variables (cuentas jerárquicas × MN/ME/TOTAL); 55 presentes en los 129 libros. Detalle: `boletin_variables_resultados.csv`.

### 4.6 Calidad de los datos

- Celdas faltantes en la grilla mensual entidad × indicador: máximo 1.18% (detalle en el JSON).
- **Rezago del Ratio de Capital Global**: el dato publicado en el boletín del mes *m* corresponde a un mes anterior, indicado en la propia etiqueta (`(al dd/mm/aaaa)`). Se conserva como `periodo_dato`.


| meses_rezago | boletines |
|---|---|
| 1 | 115 |
| 2 | 12 |
| 3 | 1 |
| 7 | 1 |

- **Cortes transversales idénticos a un mes previo** (posibles datos copiados en la fuente). `etiqueta_lo_declara` indica que ambos boletines declaran la misma fecha de dato, es decir, el valor simplemente no se actualizó ese mes:


| variable | periodo | identico_a | entidades_comparadas | fecha_dato | etiqueta_lo_declara |
|---|---|---|---|---|---|
| ratio_de_capital_global | 2020-08 | 2020-07 | 15 | 2020-06 | True |
| ratio_de_capital_global | 2022-03 | 2022-02 | 16 | 2022-01 | True |
| ratio_de_capital_global | 2022-09 | 2022-08 | 17 | 2022-07 | True |
| ratio_de_capital_global | 2023-03 | 2023-02 | 17 | 2023-01 | True |
| ratio_de_capital_global | 2023-09 | 2023-08 | 17 | 2023-07 | True |
| ratio_de_capital_global | 2023-10 | 2023-09 | 17 | 2023-07 | True |
| ratio_de_capital_global | 2024-02 | 2024-01 | 17 | 2023-12 | True |
| ratio_de_capital_global | 2025-07 | 2025-06 | 19 | 2025-05 | True |
| ratio_de_capital_global | 2025-10 | 2025-09 | 19 | 2025-08 | True |
| ratio_de_capital_global | 2026-02 | 2025-08 | 19 | 2025-07 | True |
| ratio_de_capital_global | 2026-04 | 2026-03 | 19 | 2026-02 | True |

Con `periodo_dato` las variables pueden tomar el dato más reciente realmente disponible y no contar dos veces el mismo valor al calcular variaciones.


Estadísticos de los indicadores (todas las entidades y meses):


| variable | count | min | 5% | 50% | 95% | max | ceros | negativos |
|---|---|---|---|---|---|---|---|---|
| caja_y_bancos_en_me_obligaciones_a_la_vista_me_n_de_veces | 2,134 | 0 | 0 | 1.86 | 108.64 | 6,015.35 | 322 | 0 |
| caja_y_bancos_mn_obligaciones_a_la_vista_mn_n_de_veces | 2,134 | 0 | 0 | 0.4 | 37.56 | 128,520.53 | 324 | 0 |
| cartera_atrasada_ajustada | 95 | 0 | 0 | 4.88 | 13.57 | 14.9 | 10 | 0 |
| cartera_de_alto_riesgo_ajustada | 95 | 0 | 0 | 6.5 | 16.69 | 19.52 | 10 | 0 |
| creditos_atrasados_con_mas_de_90_dias_de_atraso_creditos_directos | 2,112 | 0 | 0 | 2.86 | 6.51 | 21.13 | 297 | 0 |
| creditos_atrasados_criterio_sbs_creditos_directos | 2,134 | 0 | 0 | 3.23 | 7.23 | 22.7 | 305 | 0 |
| creditos_atrasados_me_criterio_sbs_creditos_directos_me | 2,134 | 0 | 0 | 2.73 | 26.18 | 100 | 636 | 0 |
| creditos_atrasados_mn_criterio_sbs_creditos_directos_mn | 2,134 | 0 | 0 | 3.24 | 7.72 | 100 | 366 | 0 |
| creditos_directos_personal_s_miles | 2,134 | 0 | 198.9 | 5,012.5 | 26,706.5 | 36,661 | 46 | 0 |
| creditos_refinanciados_y_reestructurados_creditos_directos | 2,134 | 0 | 0 | 1.13 | 3.94 | 21 | 409 | 0 |
| depositos_numero_de_oficinas_s_miles | 2,128 | 0 | 7,776.1 | 171,647.75 | 5,844,067.78 | 8,550,764.54 | 2 | 0 |
| gastos_de_administracion_anualizados_activo_productivo_promedio | 2,126 | 0.63 | 1.24 | 2.98 | 23.61 | 51.73 | 0 | 0 |
| gastos_de_operacion_margen_financiero_total | 2,134 | 21.68 | 33.58 | 48.17 | 86.62 | 1,830.97 | 0 | 0 |
| ingresos_financieros_anualizados_activo_productivo_promedio | 2,126 | 0.38 | 3.54 | 8.85 | 40.95 | 71.74 | 0 | 0 |
| ingresos_financieros_ingresos_totales | 2,134 | 31.23 | 71.17 | 84.96 | 95.87 | 472.02 | 0 | 0 |
| pasivo_total_capital_social_y_reservas_n_de_veces | 2,134 | 0 | 2.34 | 7.24 | 13.35 | 17.4 | 3 | 0 |
| posicion_global_promedio_patrimonio_efectivo | 360 | -5.33 | -0.71 | 0.72 | 32.11 | 47.86 | 0 | 59 |
| provisiones_creditos_atrasados | 2,134 | 0 | 0 | 157.47 | 261.06 | 673.1 | 305 | 0 |
| ratio_de_capital_global | 2,132 | 0 | 12.39 | 15.6 | 46.72 | 513.77 | 1 | 0 |
| ratio_de_liquidez_me_promedio_de_saldos_del_mes | 2,134 | 0 | 37.84 | 60.42 | 426.45 | 36,006.83 | 4 | 0 |
| ratio_de_liquidez_mn_promedio_de_saldos_del_mes | 2,134 | 0 | 18.84 | 32.73 | 205.09 | 95,807.09 | 3 | 0 |
| utilidad_neta_anualizada_activo_promedio | 2,126 | -24.36 | -2.11 | 1.45 | 3.62 | 10.12 | 0 | 262 |
| utilidad_neta_anualizada_patrimonio_promedio | 2,126 | -395.56 | -7.58 | 11.29 | 24.5 | 37.4 | 0 | 262 |

Los ceros (p.ej. morosidad de Citibank) son valores reportados, no faltantes.

## 5. Relación entre fuentes

- **Llaves comunes**: nombre canónico de la entidad (el del reporte semestral; los boletines se traducen con `config/alias_entidades.csv`) y el tiempo (mes). No hay identificador numérico compartido.
- Bancos del boletín presentes en los reportes semestrales: **21**. Solo en el boletín: ninguno.
- Entidades de tipo *Banco* del reporte semestral **sin** boletín BM-00101: AGROBANCO, BANCO EFECTIVA, COFIDE, NACION (banca estatal / de desarrollo y entidades que no pertenecieron a la banca múltiple en el periodo).
- El boletín BM-00101 **solo cubre bancos múltiples**: seguros, cajas municipales y rurales, financieras, empresas de créditos, cooperativas, fondos y afianzadoras **no tienen variables financieras en `Data/`**.

Cobertura de las calificaciones con variables del boletín de corte (P − rezago):


| periodo | boletin_de_corte | boletin_disponible | calificaciones | con_variables_boletin | entidades | entidades_con_boletin | pct_calificaciones_con_boletin |
|---|---|---|---|---|---|---|---|
| 2012-03 | 2011-11 | False | 134 | 0 | 67 | 0 | 0 |
| 2012-09 | 2012-05 | False | 137 | 0 | 68 | 0 | 0 |
| 2013-03 | 2012-11 | False | 135 | 0 | 67 | 0 | 0 |
| 2013-09 | 2013-05 | False | 143 | 0 | 69 | 0 | 0 |
| 2014-03 | 2013-11 | False | 144 | 0 | 70 | 0 | 0 |
| 2014-09 | 2014-05 | False | 148 | 0 | 73 | 0 | 0 |
| 2015-03 | 2014-11 | False | 147 | 0 | 73 | 0 | 0 |
| 2015-09 | 2015-05 | False | 144 | 0 | 73 | 0 | 0 |
| 2016-03 | 2015-11 | True | 145 | 36 | 72 | 17 | 24.8 |
| 2016-09 | 2016-05 | True | 145 | 35 | 70 | 16 | 24.1 |
| 2017-03 | 2016-11 | True | 150 | 36 | 72 | 16 | 24 |
| 2017-09 | 2017-05 | True | 150 | 37 | 72 | 16 | 24.7 |
| 2018-03 | 2017-11 | True | 145 | 36 | 69 | 16 | 24.8 |
| 2018-09 | 2018-05 | True | 143 | 35 | 70 | 16 | 24.5 |
| 2019-03 | 2018-11 | True | 144 | 36 | 69 | 16 | 25 |
| 2019-09 | 2019-05 | True | 142 | 34 | 69 | 15 | 23.9 |
| 2020-03 | 2019-11 | True | 138 | 33 | 68 | 15 | 23.9 |
| 2020-09 | 2020-05 | True | 140 | 33 | 68 | 15 | 23.6 |
| 2021-03 | 2020-11 | True | 136 | 35 | 67 | 16 | 25.7 |
| 2021-09 | 2021-05 | True | 138 | 35 | 68 | 16 | 25.4 |
| 2022-03 | 2021-11 | True | 136 | 35 | 69 | 16 | 25.7 |
| 2022-09 | 2022-05 | True | 135 | 33 | 69 | 16 | 24.4 |
| 2023-03 | 2022-11 | True | 135 | 35 | 68 | 17 | 25.9 |
| 2023-09 | 2023-05 | True | 134 | 35 | 68 | 17 | 26.1 |
| 2024-03 | 2023-11 | True | 136 | 35 | 68 | 17 | 25.7 |
| 2024-09 | 2024-05 | True | 136 | 35 | 68 | 17 | 25.7 |
| 2025-03 | 2024-11 | True | 135 | 35 | 67 | 17 | 25.9 |
| 2025-09 | 2025-05 | True | 135 | 37 | 67 | 18 | 27.4 |
| 2026-03 | 2025-11 | True | 151 | 42 | 79 | 19 | 27.8 |

### 5.1 Ventana de información para el pronóstico

- Objetivo: **Reporte Semestral 2026-09**.
- Último reporte semestral admisible: **2026-03** (último en `Data/`: 2026-03).
- Último boletín admisible: **2026-05** (último en `Data/`: 2026-05); no hay boletines posteriores, por lo que el corte queda 4 meses antes del objetivo. La misma distancia se aplica a cada periodo histórico simulado para que el backtesting reproduzca las condiciones reales del pronóstico.
- Ventana cubierta por los datos: **sí**.
- Pares (entidad, clasificadora) a pronosticar (los del reporte 2026-03): **151**, de los cuales **42** tienen variables del boletín.


| tipo_entidad | pares | entidades | con_boletin |
|---|---|---|---|
| Afianzadora y de Garantías | 1 | 1 | 0 |
| Banco | 50 | 23 | 42 |
| Caja Municipal de Ahorro y Crédito | 25 | 11 | 0 |
| Caja Rural de Ahorro y Crédito | 10 | 5 | 0 |
| Cooperativa de Ahorro y Crédito - Nivel 2 A | 2 | 2 | 0 |
| Cooperativa de Ahorro y Crédito - Nivel 2 B | 3 | 3 | 0 |
| Cooperativa de Ahorro y Crédito - Nivel 3 | 7 | 7 | 0 |
| Empresa de Créditos | 4 | 3 | 0 |
| Financiera | 13 | 6 | 0 |
| Fondo | 2 | 1 | 0 |
| Seguros | 34 | 17 | 0 |

## 6. Riesgos de fuga temporal identificados

| Riesgo | Evidencia | Tratamiento previsto |
|---|---|---|
| Flecha de cambio del periodo objetivo | La flecha coincide 100% con el signo del cambio vs. el reporte anterior (§3.9) | Solo se usa la flecha de reportes **anteriores** |
| `tipo_entidad` y nombre vigentes | La SBS reetiqueta toda la historia con el tipo actual (§3.8) | Documentado; evaluar su efecto con y sin la variable |
| Rezago y datos copiados del RCG | Etiquetas `(al dd/mm/aaaa)` y cortes idénticos (§4.6) | Se indexa por mes de **publicación** y se guarda `periodo_dato` |
| Boletines posteriores al corte | Hay boletines hasta 2026-05 | Corte P − 4 meses para todo periodo P (`periodos.ventana_informacion`) |
| Estadísticas con todo el dataset | — | Imputadores, escaladores y encoders se ajustan dentro de cada partición temporal de entrenamiento |
| Entidades que salen del sistema | Ciclo de vida con salidas (§3.3) | Solo se pronostica a partir de pares activos en el reporte previo |
| Traspasos de cartera entre clasificadoras | Flujos de §3.4 | La historia se toma por entidad (cualquier clasificadora) además de por par |

## 7. Variables candidatas para el modelado

**Del historial semestral** (disponibles para todas las entidades): nivel de la calificación previa, cambios en los últimos 1-2 semestres (momentum), flecha previa, número de semestres desde el último cambio, antigüedad de la entidad en el reporte, número de clasificadoras que la califican, discrepancia entre clasificadoras (máx − mín, diferencia con la mediana), identidad de la clasificadora y tipo de entidad.

**Del boletín** (solo bancos; 20 indicadores con cobertura completa): `caja_y_bancos_en_me_obligaciones_a_la_vista_me_n_de_veces`, `caja_y_bancos_mn_obligaciones_a_la_vista_mn_n_de_veces`, `creditos_atrasados_con_mas_de_90_dias_de_atraso_creditos_directos`, `creditos_atrasados_criterio_sbs_creditos_directos`, `creditos_atrasados_me_criterio_sbs_creditos_directos_me`, `creditos_atrasados_mn_criterio_sbs_creditos_directos_mn`, `creditos_directos_personal_s_miles`, `creditos_refinanciados_y_reestructurados_creditos_directos`, `depositos_numero_de_oficinas_s_miles`, `gastos_de_administracion_anualizados_activo_productivo_promedio`, `gastos_de_operacion_margen_financiero_total`, `ingresos_financieros_anualizados_activo_productivo_promedio`, `ingresos_financieros_ingresos_totales`, `pasivo_total_capital_social_y_reservas_n_de_veces`, `provisiones_creditos_atrasados`, `ratio_de_capital_global`, `ratio_de_liquidez_me_promedio_de_saldos_del_mes`, `ratio_de_liquidez_mn_promedio_de_saldos_del_mes`, `utilidad_neta_anualizada_activo_promedio`, `utilidad_neta_anualizada_patrimonio_promedio`. Además, tamaño y estructura desde Balance/Resultados (activo total, créditos, depósitos, patrimonio, utilidad), sus variaciones a 6 y 12 meses y su diferencia contra el total del sistema (`__SISTEMA_BANCA_MULTIPLE__`).

## 8. Implicaciones para el modelado (preliminares)

- **Objetivo**: la categoría de cada par (entidad, clasificadora) en el reporte P. Con persistencia de 94.0%, la evaluación debe reportar el baseline *repetir anterior* y métricas sobre los cambios: exactitud en pares que cambian, recall/precisión de subidas y bajadas, F1 macro sobre la dirección del movimiento y error ordinal medio. Una alternativa es modelar directamente la **dirección del movimiento** (baja / mantiene / sube) y reconstruir la categoría.
- **Tamaño**: ~3,745 transiciones históricas con muy pocos cambios (clases muy desbalanceadas): se necesitan modelos regularizados y ponderación de clases.
- **Escala ordinal**: los errores no valen lo mismo (A → A- no es como A → C); conviene comparar al menos un modelo que respete el orden.
- **Cobertura heterogénea**: solo los bancos tienen variables financieras; los modelos deben tolerar faltantes estructurales o separarse por segmento.
- **Validación**: *walk-forward* por periodo semestral (entrenar con periodos < P y evaluar en P), con el mismo corte de información que el pronóstico real.

## Anexo — Esquema de las tablas consolidadas


| tabla | columna | tipo | nulos | pct_nulos | valores_distintos |
|---|---|---|---|---|---|
| calificaciones | periodo | period[M] | 0 | 0 | 29 |
| calificaciones | archivo | object | 0 | 0 | 29 |
| calificaciones | fila | int64 | 0 | 0 | 79 |
| calificaciones | tipo_entidad | object | 0 | 0 | 11 |
| calificaciones | entidad | object | 0 | 0 | 105 |
| calificaciones | clasificadora | object | 1 | 0.02 | 6 |
| calificaciones | categoria | object | 1 | 0.02 | 14 |
| calificaciones | cambio | object | 1 | 0.02 | 3 |
| calificaciones | nivel | Int64 | 4 | 0.1 | 13 |
| boletin_catalogo_hojas | archivo | object | 0 | 0 | 129 |
| boletin_catalogo_hojas | periodo | period[M] | 0 | 0 | 129 |
| boletin_catalogo_hojas | posicion | int64 | 0 | 0 | 84 |
| boletin_catalogo_hojas | hoja | object | 0 | 0 | 89 |
| boletin_catalogo_hojas | titulo | object | 0 | 0 | 74 |
| boletin_catalogo_hojas | titulo_norm | object | 0 | 0 | 74 |
| boletin_catalogo_hojas | filas | int64 | 0 | 0 | 215 |
| boletin_catalogo_hojas | columnas | int64 | 0 | 0 | 37 |
| boletin_catalogo_hojas | celdas_no_nulas | int64 | 0 | 0 | 580 |
| boletin_catalogo_hojas | pct_nulos | float64 | 0 | 0 | 728 |
| boletin_catalogo_hojas | fecha_corte | datetime64[ns] | 473 | 5.98 | 258 |
| boletin_indicadores | periodo | period[M] | 0 | 0 | 129 |
| boletin_indicadores | archivo | object | 0 | 0 | 129 |
| boletin_indicadores | hoja | object | 0 | 0 | 1 |
| boletin_indicadores | bloque | object | 45779 | 100 | 0 |
| boletin_indicadores | seccion | object | 0 | 0 | 7 |
| boletin_indicadores | ruta_etiqueta | object | 0 | 0 | 142 |
| boletin_indicadores | etiqueta | object | 0 | 0 | 142 |
| boletin_indicadores | sangria | int64 | 0 | 0 | 1 |
| boletin_indicadores | entidad_original | object | 0 | 0 | 40 |
| boletin_indicadores | moneda | object | 45779 | 100 | 0 |
| boletin_indicadores | valor | float64 | 0 | 0 | 28468 |
| boletin_indicadores | fila | int64 | 0 | 0 | 29 |
| boletin_indicadores | columna | int64 | 0 | 0 | 20 |
| boletin_indicadores | entidad_clave | object | 0 | 0 | 27 |
| boletin_indicadores | entidad | object | 0 | 0 | 22 |
| boletin_indicadores | con_sucursales | bool | 0 | 0 | 2 |
| boletin_indicadores | variable | object | 0 | 0 | 23 |
| boletin_indicadores | periodo_dato | period[M] | 0 | 0 | 130 |
| boletin_indicadores | id_entidad | object | 0 | 0 | 22 |
| boletin_balance | periodo | period[M] | 0 | 0 | 129 |
| boletin_balance | archivo | object | 0 | 0 | 129 |
| boletin_balance | hoja | object | 0 | 0 | 1 |
| boletin_balance | bloque | object | 0 | 0 | 2 |
| boletin_balance | seccion | object | 631377 | 100 | 0 |
| boletin_balance | ruta_etiqueta | object | 0 | 0 | 92 |
| boletin_balance | etiqueta | object | 0 | 0 | 85 |
| boletin_balance | sangria | int64 | 0 | 0 | 7 |
| boletin_balance | entidad_original | object | 0 | 0 | 43 |
| boletin_balance | moneda | object | 0 | 0 | 3 |
| boletin_balance | valor | float64 | 0 | 0 | 346263 |
| boletin_balance | fila | int64 | 0 | 0 | 108 |
| boletin_balance | columna | int64 | 0 | 0 | 67 |
| boletin_balance | entidad_clave | object | 0 | 0 | 29 |
| boletin_balance | entidad | object | 0 | 0 | 22 |
| boletin_balance | con_sucursales | bool | 0 | 0 | 2 |
| boletin_balance | variable | object | 0 | 0 | 93 |
| boletin_balance | periodo_dato | period[M] | 0 | 0 | 129 |
| boletin_balance | id_entidad | object | 0 | 0 | 22 |
| boletin_resultados | periodo | period[M] | 0 | 0 | 129 |
| boletin_resultados | archivo | object | 0 | 0 | 129 |
| boletin_resultados | hoja | object | 0 | 0 | 1 |
| boletin_resultados | bloque | object | 380184 | 100 | 0 |
| boletin_resultados | seccion | object | 380184 | 100 | 0 |
| boletin_resultados | ruta_etiqueta | object | 0 | 0 | 57 |
| boletin_resultados | etiqueta | object | 0 | 0 | 52 |
| boletin_resultados | sangria | int64 | 0 | 0 | 2 |
| boletin_resultados | entidad_original | object | 0 | 0 | 40 |
| boletin_resultados | moneda | object | 0 | 0 | 3 |
| boletin_resultados | valor | float64 | 0 | 0 | 232806 |
| boletin_resultados | fila | int64 | 0 | 0 | 56 |
| boletin_resultados | columna | int64 | 0 | 0 | 63 |
| boletin_resultados | entidad_clave | object | 0 | 0 | 28 |
| boletin_resultados | entidad | object | 0 | 0 | 22 |
| boletin_resultados | con_sucursales | bool | 0 | 0 | 2 |
| boletin_resultados | variable | object | 0 | 0 | 57 |
| boletin_resultados | periodo_dato | period[M] | 0 | 0 | 129 |
| boletin_resultados | id_entidad | object | 0 | 0 | 22 |
