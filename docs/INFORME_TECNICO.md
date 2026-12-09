# Informe técnico: predicción de clasificaciones de riesgo en el sistema financiero peruano

**Curso:** Inteligencia Artificial, trabajo grupal\n**Autores:** Mark Quispe, Yoshiro Vilchez y Junior Yanac\n**Repositorio:** [mark-quispe/sbs-clasificaciones](https://github.com/mark-quispe/sbs-clasificaciones)

Todas las cifras de este informe se regeneran con `python -m sbs_clasificaciones todo`. Las tablas completas están en [outputs/RESULTADOS.md](../outputs/RESULTADOS.md) y en el dashboard ([outputs/dashboard/index.html](../outputs/dashboard/index.html)).

---

## 1. Objetivo y planteamiento

El proyecto anticipa la clasificación de riesgo que cada empresa clasificadora asignará a cada entidad en el **reporte semestral de la SBS de septiembre de 2026**, con la información disponible antes de su publicación.

- **Unidad de predicción:** el par *entidad, clasificadora* vigente en el reporte anterior. En septiembre 2026 son 150 pares.
- **Variable objetivo:** el movimiento entre el reporte anterior y el siguiente: **baja**, **mantiene** o **sube**. La categoría proyectada es la anterior desplazada un escalón en esa dirección, en la escala de 13 niveles de A+ a E.
- **Por qué el movimiento y no la categoría:** el 94 % de las calificaciones no cambia de un semestre a otro. Un modelo que predice la categoría directamente aprende a copiar la anterior y obtiene 94 % de exactitud sin anticipar nada. Predecir el movimiento obliga a los modelos a decidir cuándo cambia una nota.
- **Tipos de entidad:** se proyectan todas las entidades del reporte. Los cuatro tipos que pide el curso (bancos, financieras, cajas municipales y cajas rurales) se evalúan por separado; seguros, cooperativas y demás se reportan como "otros".

## 2. Fuentes de datos

| Fuente | Contenido | Periodo | Cobertura |
|---|---|---|---|
| SBS, Resumen de Clasificaciones (reporte semestral) | Categoría de cada clasificadora para cada entidad | 29 reportes, marzo 2012 a marzo 2026 | Todos los tipos de entidad |
| SBS, Boletín Informativo Mensual BM-00101 | Balance, estado de resultados e indicadores (capital, morosidad, rentabilidad, liquidez, eficiencia) | 129 boletines, septiembre 2015 a mayo 2026 | Solo banca múltiple |
| SBS, reporte real de septiembre 2026 | Solo para calificar la proyección al final | Septiembre 2026 | — |

**Justificación de la fuente complementaria.** El boletín BM-00101 es publicado por la misma SBS que emite las clasificaciones, con periodicidad mensual y con definiciones homogéneas en el tiempo; es la fuente de mayor rigor institucional disponible para el proyecto. Su limitación es la cobertura: **solo incluye bancos**. No se contó con boletines equivalentes de financieras, cajas municipales ni cajas rurales, así que para esos tipos el modelo usa únicamente su historial de calificaciones. Esta limitación se analiza en la sección 9.

## 3. Arquitectura de datos

```
Data/ (solo lectura)
  │  reportes semestrales (HTML con extensión .xls) · boletines (xlsx y BIFF)
  ▼
consolidación ─ detecta el formato por bytes, ubica las hojas del boletín por su título,
  │             unifica nombres de entidades (config/alias_entidades.csv)
  ▼
auditoría ─── inventario, perfiles y relaciones; falla si hay nombres sin mapear
  ▼
variables ─── historial de calificaciones + variables financieras, con corte temporal
  ▼
evaluación ── búsqueda de hiperparámetros + validación walk-forward de 4 modelos y 2 baselines
  ▼
pronóstico ── reentrenamiento con toda la historia y proyección de septiembre 2026
  ▼
examen · informe · dashboard
```

Cada paso es un subcomando (`python -m sbs_clasificaciones <paso>`) y escribe sus resultados en `outputs/`.

**Control de fuga de datos.** Para proyectar el reporte del periodo P solo se usa:
- el reporte semestral de P − 6 meses (para septiembre 2026: marzo 2026), y
- el boletín de P − 4 meses (para septiembre 2026: mayo 2026), por el rezago con que se publica.

La misma regla se aplica a cada periodo histórico. Una prueba automática (`tests/`) altera los datos posteriores al corte y verifica que las variables no cambian.

## 4. Ingeniería de características

| Grupo | Variables | Cobertura |
|---|---|---|
| **Rezagos del par** | nivel anterior; cambio en el último semestre, en el anterior y en 3 semestres; cambios en los últimos 3 semestres; semestres sin cambio; antigüedad del par | Todas las entidades |
| **Contexto entre clasificadoras** | número de clasificadoras, nivel medio de las otras, diferencia con ellas, rango de la entidad, cambio reciente de las otras | Todas |
| **Ciclo del sistema** | porcentaje de subidas y bajadas en el último reporte, del sistema y del segmento; tasa de cambio histórica de cada clasificadora; si el reporte es de septiembre | Todas |
| **Ratios financieros** | capital global, morosidad, mora a 90 días, refinanciados, cobertura de provisiones, eficiencia, ROE, ROA, liquidez MN y ME, apalancamiento, rendimiento del activo; tamaño, cuota de mercado, patrimonio, depósitos, dolarización y crecimiento del activo | Bancos |
| **Tendencias** | variación en 6 meses de capital, morosidad, refinanciados, provisiones, ROE y eficiencia; diferencia contra el total de la banca | Bancos |
| **Volatilidad y tendencia** (probadas, ver abajo) | desviación estándar y pendiente del nivel en 6 semestres; desviación estándar en 12 meses de capital, morosidad, ROE y liquidez | Todas / bancos |

Las variables de **volatilidad y tendencia** se construyen y se evaluaron reentrenando los cuatro modelos. Empeoraron al modelo principal (F1 de cambios de XGBoost de 0,189 a 0,151; septiembre de 3 a 2 aciertos) y mejoraron levemente a la regresión ordinal (0,174 a 0,181), siempre dentro del ruido. Por eso quedan en el dataset pero fuera de los modelos; se activan con `variables.volatilidad: true` en `config/proyecto.yaml`.

## 5. Desbalance y cambios de categoría

El problema es muy desbalanceado: en la validación, de 2.228 pares solo 131 cambian (70 bajas y 61 subidas). Se trató en tres niveles:

1. **Planteamiento:** predecir el movimiento y no la categoría (sección 1), para que copiar la nota anterior no sea una salida.
2. **Pesos por clase en el entrenamiento:** cada observación pesa `(n / (K · n_clase))^α`. El exponente α ∈ {0; 0,5; 0,75; 1} es un hiperparámetro más: α = 0 no pondera y α = 1 balancea por completo. Los cuatro modelos eligieron α entre 0,5 y 1.
3. **Regla de decisión por cuota de dirección:** marcar un cambio solo cuando su probabilidad supera la de "mantiene" (argmax) casi nunca marcaba subidas y proyectaba bajadas incluso en ciclos de mejora: en la historia, 203 bajas proyectadas frente a 70 reales. La regla vigente fija **cuántas** subidas y bajadas marcar según la tasa de los últimos 8 reportes publicados y elige **cuáles** por el margen p(sube) − p(baja). Con ella XGBoost pasa de 0,163 a 0,189 de F1 de cambios.

**Casos especiales.** Las calificaciones retiradas (RET), las que dejan de aparecer en el reporte siguiente y las entidades nuevas no tienen un movimiento definido: se excluyen del entrenamiento y de la evaluación, y se reportan aparte.

## 6. Modelos

Se compara un modelo de cada enfoque que pide el curso, todos con las mismas variables, el mismo objetivo y la misma regla de decisión:

| Enfoque | Modelo | Por qué |
|---|---|---|
| Lineal / estadístico | **Regresión logística ordinal** (implementación propia, L2) | Usa el orden baja < mantiene < sube, tiene pocos parámetros y es interpretable. Línea base. |
| Ensamble de árboles (bagging) | **Random Forest** | Baja varianza con muestras pequeñas y robusto a los valores extremos de los ratios. |
| Ensamble de árboles (boosting) | **XGBoost multiclase** (principal) | Captura interacciones no lineales y maneja de forma nativa que solo los bancos tengan datos financieros. |
| Red neuronal | **Perceptrón multicapa (MLP)** | Combinaciones no lineales sin suponer árboles ni linealidad, con regularización L2 y parada temprana. Se prefirió a una LSTM porque cada par tiene a lo más 29 semestres y la historia ya entra como variables rezagadas. |

Además se reportan dos baselines: **persistencia** (siempre "mantiene") y **momentum** (repetir el último movimiento).

Los hiperparámetros se eligen con búsqueda aleatoria (20 a 40 candidatos por modelo) evaluada también con walk-forward sobre 2015-03 a 2017-09, un periodo que no se usa después para medir el desempeño.

## 7. Validación y métricas

- **Esquema:** ventana expansiva (*expanding window*). Para cada uno de los **17 reportes de 2018-03 a 2026-03**, el modelo se entrena solo con los reportes anteriores (objetivos ≤ P − 6 meses) y predice P. El preprocesamiento (codificación, imputación, recorte de colas y escalado) se ajusta dentro de cada partición.
- **Criterio principal: F1 de cambios.** 2 × aciertos / (cambios marcados + cambios reales), donde un acierto es un cambio marcado en la dirección correcta. La persistencia obtiene 0. Se eligió porque la exactitud global premia no predecir nada.
- **Métricas complementarias:** F1 macro, exactitud balanceada, matriz de confusión, ROC-AUC y PR-AUC (uno contra el resto y para "habrá un cambio"), exactitud de categoría, error en escalones y log-loss.
- **Incertidumbre:** intervalos de confianza al 95 % por *bootstrap* de reportes completos, y diferencias pareadas contra XGBoost.
- **Regla de selección:** XGBoost salvo que otro modelo sea claramente mejor (intervalo de la diferencia sin el 0).

## 8. Resultados

### 8.1 Comparación de modelos (walk-forward, 17 reportes, 2.228 pares, 131 cambios)

| Modelo | F1 de cambios [IC 95 %] | F1 macro | Exact. balanceada | ROC-AUC macro | PR-AUC macro | ROC-AUC del cambio |
|---|---|---|---|---|---|---|
| **XGBoost** | **0,189** [0,132 – 0,243] | **0,439** | **0,441** | 0,733 | 0,389 | 0,709 |
| Random Forest | 0,181 [0,104 – 0,261] | 0,435 | 0,437 | **0,798** | **0,409** | **0,797** |
| Regresión ordinal | 0,174 [0,110 – 0,243] | 0,430 | 0,432 | 0,686 | 0,384 | 0,626 |
| Red neuronal (MLP) | 0,166 [0,124 – 0,203] | 0,424 | 0,426 | 0,692 | 0,396 | 0,667 |
| Momentum | 0,066 | 0,358 | 0,356 | — | — | — |
| Persistencia | 0,000 | 0,323 | 0,333 | 0,454 | 0,329 | 0,475 |

- Los cuatro modelos superan con claridad a los baselines: la diferencia de XGBoost contra persistencia es 0,189 [0,130 – 0,243].
- **Entre los cuatro modelos no hay diferencias significativas.** Las diferencias pareadas contra XGBoost van de 0,008 a 0,023, con intervalos que incluyen el 0. Por la regla de selección se mantiene XGBoost.
- **Random Forest es el que mejor ordena** las probabilidades (ROC-AUC del cambio 0,80), pero al convertir esas probabilidades en decisiones rinde parecido. Es el candidato natural si se quisiera priorizar una lista de vigilancia en vez de decisiones.

### 8.2 Matriz de confusión de XGBoost

| Real \ Predicho | Baja | Mantiene | Sube |
|---|---|---|---|
| **Baja** (70) | **17** | 53 | 0 |
| **Mantiene** (2.097) | 57 | **1.989** | 51 |
| **Sube** (61) | 1 | 52 | **8** |

Casi nunca confunde la dirección (1 caso): el error dominante es **no anticipar el cambio**, o anticiparlo en un semestre en que no ocurre. Detecta el 24 % de las bajas y el 13 % de las subidas, con falsas alarmas en el 5 % de las notas que se mantienen.

### 8.3 Por tipo de entidad (F1 de cambios)

| Tipo | Pares | Cambios | XGBoost | Random Forest | Reg. ordinal | MLP |
|---|---|---|---|---|---|---|
| Bancos | 758 | 24 | 0,045 | 0,091 | 0,180 | 0,179 |
| Financieras | 192 | 24 | **0,308** | 0,293 | 0,293 | 0,296 |
| Cajas municipales | 403 | 43 | 0,145 | 0,073 | 0,129 | 0,099 |
| Cajas rurales | 199 | 26 | 0,255 | **0,291** | 0,217 | 0,151 |
| Otros (seguros y demás) | 676 | 14 | 0,227 | 0,233 | 0,000 | 0,095 |

- **Financieras y cajas rurales** son donde mejor se anticipan los cambios (F1 entre 0,25 y 0,31).
- **Bancos:** pese a tener datos financieros, cambian muy poco (3 % de los pares) y XGBoost casi no los acierta. Los modelos lineal y neuronal rinden mejor aquí.
- **Cajas municipales:** concentran la mayor cantidad de cambios (43) y son las más difíciles: el ROC-AUC del cambio de XGBoost es 0,50, igual al azar.
- Con 24 a 43 cambios por tipo, estas cifras tienen mucha incertidumbre y deben leerse como tendencias.

### 8.4 Proyección y examen contra septiembre 2026

Con la regla de cuota, XGBoost proyecta para septiembre 2026 **5 subidas y 4 bajadas** entre los 150 pares. Al compararlo con el reporte real publicado (130 pares comparables, 6 cambios reales, todos subidas):

| Modelo | Aciertos | Cambios marcados | F1 de cambios |
|---|---|---|---|
| **XGBoost** | **3 de 6** | 8 | **0,429** |
| Random Forest | 1 de 6 | 7 | 0,154 |
| MLP | 1 de 6 | 7 | 0,154 |
| Regresión ordinal | 0 de 6 | 8 | 0,000 |
| Persistencia | 0 de 6 | 0 | 0,000 |

XGBoost acertó las subidas de Banco Falabella (Moody's), CMAC Tacna (JCR) y CMCP Lima (JCR). El reporte real se usó solo para calificar, nunca para entrenar ni para elegir modelos.

## 9. Limitaciones prácticas

1. **Cobertura de la fuente complementaria.** Solo los bancos tienen datos financieros (42 de los 150 pares de septiembre). Las financieras y cajas, que concentran el 70 % de los cambios, se modelan solo con su historial.
2. **Pocos eventos.** 131 cambios en la validación y unos 8 por semestre: el F1 de un semestre varía ±0,05 solo por azar, y los intervalos de confianza son amplios.
3. **Techo de información.** Con estos datos el F1 de cambios ronda 0,15 a 0,25. Variables nuevas (volatilidad, recuperación, ciclo), ensambles y modelos separados por tipo no lo superaron (detalle en [docs/pruebas_mejora.json](pruebas_mejora.json) y en el dashboard). Superarlo requeriría información que no está en los datos: perspectivas (*outlooks*) de las clasificadoras, fechas de comité o estados financieros de las entidades no bancarias.
4. **El "cuándo" es lo difícil.** Cuando el modelo acierta que habrá un cambio, la dirección es correcta casi siempre; lo que no anticipa bien es en qué semestre ocurre.
5. **Cambios de cobertura del reporte.** En septiembre 2026 la SBS dejó de incluir las cooperativas, y algunas clasificadoras dejaron de calificar entidades sin marcar retiro. El modelo no predice retiros, salidas ni entidades nuevas.
6. **La regla de decisión depende del ritmo reciente.** Si un semestre rompe la tendencia de los últimos 8 reportes, la cuota marca una cantidad equivocada de cambios. Además, la regla se diseñó después de ver la falla de septiembre con la regla anterior; su ventana se eligió solo con la historia.
7. **Nombres vigentes.** La SBS exporta la historia con el nombre y tipo actuales de cada entidad, lo que puede mezclar entidades que se fusionaron o cambiaron de tipo.

## 10. Reproducibilidad

```bash
pip install -r requirements.txt
python -m sbs_clasificaciones todo           # todo el proceso, unos 20 minutos
python -m unittest discover -s tests -t .    # pruebas, incluida la de fuga de datos
```

Las semillas están fijas, así que los resultados se reproducen. La configuración (periodo objetivo, regla de decisión, uso de volatilidad) está en `config/proyecto.yaml`.
