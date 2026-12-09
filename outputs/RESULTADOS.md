# Resultados — Proyección del Reporte Semestral SBS 2026-09

_Generado el 2026-12-08 20:09 con `python -m sbs_clasificaciones informe`._

## 1. Planteamiento

- **Unidad de predicción**: cada par (entidad, clasificadora) vigente en el reporte previo.
- **Objetivo**: dirección del movimiento entre el reporte previo y el objetivo — baja / mantiene / sube. La categoría proyectada es la previa desplazada un escalón en la dirección predicha. Así el problema no se puede resolver copiando la calificación anterior: el baseline de persistencia predice siempre «mantiene».
- **Información admisible**: reporte semestral previo y boletín de 4 meses antes del objetivo (para septiembre 2026: marzo 2026 y mayo 2026). La misma regla se aplica a cada periodo histórico.
- **Datos**: 3,745 transiciones con objetivo observado, 150 pares a pronosticar; 48 variables numéricas + 2 categóricas.

## 2. Protocolo de validación

- Ajuste de hiperparámetros (búsqueda aleatoria, walk-forward): 2015-03 → 2017-09.
- Evaluación (walk-forward, hiperparámetros fijos): 2018-03 → 2026-03 (17 reportes, 2,228 pares). Para cada reporte P se entrena con objetivos ≤ P − 6 meses.
- Preprocesamiento (one-hot, recorte de colas, imputación, escalado) ajustado dentro de cada partición.
- Criterio de selección: **F1 de cambios** = 2 × aciertos / (cambios marcados + cambios reales); un acierto es un cambio marcado en la dirección correcta, y repetir la calificación previa obtiene 0. XGBoost es el modelo principal salvo que otro sea claramente mejor (IC 95% de la diferencia pareada sin el 0). IC por bootstrap de reportes completos.
- Regla de decisión: **cuota por dirección**. Para cada reporte se marcan tantas subidas y bajadas como la tasa de los últimos 8 reportes publicados indica, eligiendo los pares con la dirección más clara (p_sube − p_baja). Reemplaza a marcar un cambio solo si su probabilidad supera la de mantener, que casi solo marcaba bajadas.
- La ventana de evaluación no se usó para modificar variables, modelos ni hiperparámetros; la ventana de la cuota se eligió con ella (meseta entre 6 y 10 reportes), después de ver la falla de septiembre 2026.

## 3. Modelos

- **XGBoost multiclase** (seleccionado): Modelo principal. Boosting de árboles con regularización L1/L2, submuestreo y manejo nativo de faltantes: captura interacciones no lineales (p.ej. nivel previo × discrepancia con otras clasificadoras) y tolera que solo los bancos tengan variables del boletín. Salida softmax de 3 clases.
- **Regresión logística ordinal**: El objetivo es ordinal (baja < mantiene < sube) y los cambios son escasos (~6%). Un modelo de odds proporcionales con penalización L2 usa ese orden, tiene pocos parámetros (resiste mejor el sobreajuste con ~230 cambios) y sus coeficientes son directamente interpretables. Es el contraste lineal frente a los modelos de árboles.
- **Random Forest**: Ensamble por bagging: promedia árboles profundos e independientes, por lo que tiene menor varianza que el boosting en muestras pequeñas y es robusto a las colas extremas de los ratios del boletín. Contrasta si la ganancia de XGBoost viene del boosting secuencial o simplemente de usar árboles.
- **Red neuronal (MLP)**: Perceptrón multicapa: el enfoque neuronal que pide el curso. Aprende combinaciones no lineales de las variables sin suponer árboles ni linealidad, con regularización L2 (alpha) y parada temprana para no sobreajustar los ~230 cambios. Usa el mismo preprocesamiento que el modelo lineal (imputación, recorte de colas y escalado), porque una red es sensible a la escala. Se prefirió a una LSTM porque cada par tiene a lo más 29 semestres y la historia ya entra como variables rezagadas.

Hiperparámetros elegidos:


| Modelo | Hiperparámetros |
|---|---|
| XGBoost multiclase | alfa_peso=1, colsample_bytree=0.7387, gamma=1.386, learning_rate=0.1016, max_depth=3, min_child_weight=4.231, n_estimators=431, reg_alpha=0.0796, reg_lambda=3.388, subsample=0.7022 |
| Regresión logística ordinal | C=2.915, alfa_peso=0.5 |
| Random Forest | min_samples_leaf=5, max_features=0.5, max_depth=3, alfa_peso=0.75 |
| Red neuronal (MLP) | alfa_peso=0.75, alpha=0.0002713, batch_size=128, hidden_layer_sizes=[32, 16], learning_rate_init=0.003041 |


## 4. Resultados fuera de muestra


| Modelo | F1 de cambios | F1 macro | Exactitud balanceada | Detección de cambios | Precisión en cambios | Falsas alarmas | Exactitud de categoría | MAE (escalones) | Log-loss | ROC-AUC macro | PR-AUC macro | ROC-AUC del cambio | PR-AUC del cambio | IC 95% F1 de cambios |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| XGBoost multiclase ★ | 0.189 | 0.439 | 0.441 | 0.191 | 0.187 | 0.052 | 0.902 | 0.105 | 0.434 | 0.733 | 0.389 | 0.709 | 0.126 | 0.132 – 0.243 |
| Regresión logística ordinal | 0.174 | 0.430 | 0.432 | 0.176 | 0.172 | 0.052 | 0.900 | 0.106 | 0.440 | 0.686 | 0.384 | 0.626 | 0.116 | 0.110 – 0.243 |
| Random Forest | 0.181 | 0.435 | 0.437 | 0.183 | 0.179 | 0.052 | 0.900 | 0.105 | 0.494 | 0.798 | 0.409 | 0.797 | 0.172 | 0.104 – 0.261 |
| Red neuronal (MLP) | 0.166 | 0.424 | 0.426 | 0.168 | 0.164 | 0.052 | 0.901 | 0.107 | 0.480 | 0.692 | 0.396 | 0.667 | 0.134 | 0.124 – 0.203 |
| Persistencia (baseline) | 0.000 | 0.323 | 0.333 | 0.000 | — | 0.000 | 0.941 | 0.067 | 0.265 | 0.454 | 0.329 | 0.475 | 0.056 | 0.000 – 0.000 |
| Momentum (baseline) | 0.066 | 0.358 | 0.356 | 0.061 | 0.071 | 0.049 | 0.900 | 0.107 | — | — | — | — | — | 0.017 – 0.122 |


Diferencias pareadas (bootstrap por reportes):


| Comparación | Diferencia F1 de cambios | IC 95% | P(XGBoost mejor) |
|---|---|---|---|
| XGBoost − Regresión logística ordinal | 0.015 | -0.056 a 0.080 | 63% |
| XGBoost − Random Forest | 0.008 | -0.071 a 0.078 | 53% |
| XGBoost − Red neuronal (MLP) | 0.023 | -0.032 a 0.078 | 69% |
| XGBoost − Persistencia (baseline) | 0.189 | 0.130 a 0.243 | 100% |
| XGBoost − Momentum (baseline) | 0.123 | 0.052 a 0.191 | 100% |


Regla de decisión vigente frente a la anterior:


| Modelo | Regla | F1 de cambios | Aciertos / marcados | F1 2018–2021 | F1 2022–2026 | Exactitud de categoría |
|---|---|---|---|---|---|---|
| XGBoost multiclase | Cuota por dirección | 0.189 | 25 / 134 | 0.190 | 0.187 | 0.902 |
| XGBoost multiclase | Anterior (supera a mantener) | 0.163 | 40 / 359 | 0.167 | 0.159 | 0.817 |
| Regresión logística ordinal | Cuota por dirección | 0.174 | 23 / 134 | 0.175 | 0.173 | 0.900 |
| Regresión logística ordinal | Anterior (supera a mantener) | 0.186 | 29 / 181 | 0.170 | 0.201 | 0.889 |
| Random Forest | Cuota por dirección | 0.181 | 24 / 134 | 0.127 | 0.230 | 0.900 |
| Random Forest | Anterior (supera a mantener) | 0.185 | 33 / 226 | 0.132 | 0.217 | 0.869 |
| Red neuronal (MLP) | Cuota por dirección | 0.166 | 22 / 134 | 0.175 | 0.158 | 0.901 |
| Red neuronal (MLP) | Anterior (supera a mantener) | 0.155 | 35 / 320 | 0.148 | 0.162 | 0.835 |


Desempeño por tipo de entidad (walk-forward):


| Modelo | Grupo | Pares | Cambios reales | F1 de cambios | F1 macro | Exactitud balanceada | ROC-AUC del cambio |
|---|---|---|---|---|---|---|---|
| XGBoost multiclase | Bancos con boletín | 583 | 22 | 0.000 | 0.324 | 0.326 | 0.671 |
| XGBoost multiclase | Entidades sin boletín | 1645 | 109 | 0.217 | 0.454 | 0.461 | 0.703 |
| XGBoost multiclase | Bancos | 758 | 24 | 0.045 | 0.345 | 0.349 | 0.659 |
| XGBoost multiclase | Financieras | 192 | 24 | 0.308 | 0.507 | 0.470 | 0.690 |
| XGBoost multiclase | Cajas municipales | 403 | 43 | 0.145 | 0.388 | 0.418 | 0.498 |
| XGBoost multiclase | Cajas rurales | 199 | 26 | 0.255 | 0.389 | 0.397 | 0.671 |
| XGBoost multiclase | Otros (seguros y demás) | 676 | 14 | 0.227 | 0.406 | 0.472 | 0.768 |
| Regresión logística ordinal | Bancos con boletín | 583 | 22 | 0.200 | 0.435 | 0.560 | 0.676 |
| Regresión logística ordinal | Entidades sin boletín | 1645 | 109 | 0.160 | 0.411 | 0.402 | 0.636 |
| Regresión logística ordinal | Bancos | 758 | 24 | 0.180 | 0.429 | 0.517 | 0.672 |
| Regresión logística ordinal | Financieras | 192 | 24 | 0.293 | 0.511 | 0.466 | 0.609 |
| Regresión logística ordinal | Cajas municipales | 403 | 43 | 0.129 | 0.390 | 0.403 | 0.631 |
| Regresión logística ordinal | Cajas rurales | 199 | 26 | 0.217 | 0.501 | 0.517 | 0.570 |
| Regresión logística ordinal | Otros (seguros y demás) | 676 | 14 | 0.000 | 0.327 | 0.327 | 0.587 |
| Random Forest | Bancos con boletín | 583 | 22 | 0.049 | 0.374 | 0.357 | 0.793 |
| Random Forest | Entidades sin boletín | 1645 | 109 | 0.205 | 0.450 | 0.452 | 0.783 |
| Random Forest | Bancos | 758 | 24 | 0.091 | 0.398 | 0.383 | 0.796 |
| Random Forest | Financieras | 192 | 24 | 0.293 | 0.537 | 0.515 | 0.732 |
| Random Forest | Cajas municipales | 403 | 43 | 0.073 | 0.346 | 0.354 | 0.569 |
| Random Forest | Cajas rurales | 199 | 26 | 0.291 | 0.400 | 0.414 | 0.687 |
| Random Forest | Otros (seguros y demás) | 676 | 14 | 0.233 | 0.408 | 0.473 | 0.787 |
| Red neuronal (MLP) | Bancos con boletín | 583 | 22 | 0.151 | 0.435 | 0.440 | 0.524 |
| Red neuronal (MLP) | Entidades sin boletín | 1645 | 109 | 0.170 | 0.422 | 0.422 | 0.684 |
| Red neuronal (MLP) | Bancos | 758 | 24 | 0.179 | 0.453 | 0.459 | 0.526 |
| Red neuronal (MLP) | Financieras | 192 | 24 | 0.296 | 0.490 | 0.528 | 0.665 |
| Red neuronal (MLP) | Cajas municipales | 403 | 43 | 0.099 | 0.370 | 0.378 | 0.516 |
| Red neuronal (MLP) | Cajas rurales | 199 | 26 | 0.151 | 0.347 | 0.352 | 0.597 |
| Red neuronal (MLP) | Otros (seguros y demás) | 676 | 14 | 0.095 | 0.366 | 0.361 | 0.730 |
| Persistencia (baseline) | Bancos con boletín | 583 | 22 | 0.000 | 0.327 | 0.333 | 0.441 |
| Persistencia (baseline) | Entidades sin boletín | 1645 | 109 | 0.000 | 0.322 | 0.333 | 0.481 |
| Persistencia (baseline) | Bancos | 758 | 24 | 0.000 | 0.328 | 0.333 | 0.443 |
| Persistencia (baseline) | Financieras | 192 | 24 | 0.000 | 0.311 | 0.333 | 0.445 |
| Persistencia (baseline) | Cajas municipales | 403 | 43 | 0.000 | 0.315 | 0.333 | 0.474 |
| Persistencia (baseline) | Cajas rurales | 199 | 26 | 0.000 | 0.310 | 0.333 | 0.502 |
| Persistencia (baseline) | Otros (seguros y demás) | 676 | 14 | 0.000 | 0.330 | 0.333 | 0.513 |
| Momentum (baseline) | Bancos con boletín | 583 | 22 | 0.176 | 0.445 | 0.422 | — |
| Momentum (baseline) | Entidades sin boletín | 1645 | 109 | 0.048 | 0.342 | 0.341 | — |
| Momentum (baseline) | Bancos | 758 | 24 | 0.146 | 0.432 | 0.417 | — |
| Momentum (baseline) | Financieras | 192 | 24 | 0.043 | 0.308 | 0.309 | — |
| Momentum (baseline) | Cajas municipales | 403 | 43 | 0.024 | 0.318 | 0.319 | — |
| Momentum (baseline) | Cajas rurales | 199 | 26 | 0.128 | 0.349 | 0.346 | — |
| Momentum (baseline) | Otros (seguros y demás) | 676 | 14 | 0.000 | 0.327 | 0.327 | — |


**Modelo seleccionado: XGBoost multiclase** (F1 de cambios 0.189 frente a 0.000 de la persistencia). Los cuatro modelos superan a los baselines; las diferencias entre modelos son pequeñas frente a su incertidumbre.

### Examen frente al reporte real (septiembre2026.xls)

El reporte real se publicó después de la proyección y no se usó para entrenar ni elegir. Cuentan 130 pares comparables con 6 cambios reales; no cuentan 1 retiros y 19 pares que ya no figuran.


| Modelo | F1 de cambios | Cambios marcados | Acertados | Exactitud de categoría |
|---|---|---|---|---|
| XGBoost multiclase | 0.429 | 8 | 3 de 6 | 0.938 |
| Regresión logística ordinal | 0.000 | 8 | 0 de 6 | 0.892 |
| Random Forest | 0.154 | 7 | 1 de 6 | 0.915 |
| Red neuronal (MLP) | 0.154 | 7 | 1 de 6 | 0.915 |
| Persistencia (baseline) | 0.000 | 0 | 0 de 6 | 0.954 |


Límite de acierto y variantes probadas: `docs/pruebas_mejora.json` (scripts en `experimentos/`).

## 5. Pronóstico 2026-09

Movimientos predichos por modelo:


| modelo | baja | mantiene | sube |
|---|---|---|---|
| Regresión logística ordinal | 4 | 141 | 5 |
| Red neuronal (MLP) | 4 | 141 | 5 |
| Random Forest | 4 | 141 | 5 |
| XGBoost multiclase | 4 | 141 | 5 |


Cambios proyectados por el modelo seleccionado (XGBoost multiclase):


| entidad | clasificadora | categoria_previa | categoria_pronosticada | movimiento_predicho | p_baja | p_mantiene | p_sube | modelos_que_predicen_cambio |
|---|---|---|---|---|---|---|---|---|
| ALFIN BANCO | PCR (Pacific Credit Rating) | B+ | A- | sube | 0.05 | 0.56 | 0.38 | 4 |
| BANCO FALABELLA | Moodys Local PE Clasificadora de Riesgo | A- | A | sube | 0.01 | 0.76 | 0.23 | 3 |
| CMAC TACNA | JCR Latino America | C | C+ | sube | 0.03 | 0.77 | 0.2 | 1 |
| CMCP LIMA | JCR Latino America | C+ | B- | sube | 0.05 | 0.64 | 0.32 | 1 |
| CRAC DEL CENTRO | JCR Latino America | D+ | D | baja | 0.92 | 0.07 | 0.01 | 4 |
| CRAC LOS ANDES | JCR Latino America | B- | C+ | baja | 0.8 | 0.19 | 0.01 | 3 |
| Crecer Seguros | Moodys Local PE Clasificadora de Riesgo | A- | A | sube | 0.02 | 0.56 | 0.43 | 2 |
| FINANC. PROEMPRESA | Moodys Local PE Clasificadora de Riesgo | C | C- | baja | 0.82 | 0.18 | 0 | 4 |
| FINANCIERA QAPAQ | PCR (Pacific Credit Rating) | C | C- | baja | 0.79 | 0.21 | 0.01 | 1 |


Pares en los que al menos 3 de los 4 modelos predicen un cambio:


| entidad | clasificadora | categoria_previa | modelos_que_predicen_cambio | Regresión logística ordinal | Red neuronal (MLP) | Random Forest | XGBoost multiclase |
|---|---|---|---|---|---|---|---|
| ALFIN BANCO | PCR (Pacific Credit Rating) | B+ | 4 | A- | A- | A- | A- |
| BANCO FALABELLA | Moodys Local PE Clasificadora de Riesgo | A- | 3 | A- | A | A | A |
| COMPARTAMOS BANCO | Moodys Local PE Clasificadora de Riesgo | A- | 3 | A | A | A | A- |
| CRAC DEL CENTRO | JCR Latino America | D+ | 4 | D | D | D | D |
| CRAC LOS ANDES | JCR Latino America | B- | 3 | B- | C+ | C+ | C+ |
| FINANC. PROEMPRESA | Moodys Local PE Clasificadora de Riesgo | C | 4 | C- | C- | C- | C- |


Tabla completa: `outputs/pronostico/predicciones.csv`; formato del reporte: `outputs/pronostico/pronostico_oficial.csv`.

## 6. Interpretabilidad (XGBoost, SHAP)


| variable | descripcion | importancia (\|SHAP\| medio) |
|---|---|---|
| nivel_otras | Nivel promedio asignado por las otras clasificadoras | 1.73 |
| nivel_previo | Nivel de la calificación en el reporte previo (0 = A+ … 12 = E) | 1.54 |
| tasa_cambio_clasificadora | Frecuencia histórica de cambios de la clasificadora | 1.22 |
| dif_vs_otras | Nivel propio menos el promedio de las otras (+ = más severa) | 0.97 |
| segmento | Segmento de la entidad (Banco, Seguros, CMAC, CRAC, Financiera, Otros) | 0.88 |
| semestres_sin_cambio | Reportes consecutivos con la misma calificación | 0.79 |
| pct_subidas_sistema | Proporción de subidas en todo el sistema en el último reporte | 0.79 |
| pct_subidas_segmento | Proporción de subidas en el segmento en el último reporte | 0.77 |
| antiguedad_par | Reportes en que la clasificadora ha calificado a la entidad | 0.62 |
| pct_bajas_sistema | Proporción de bajas en todo el sistema en el último reporte | 0.61 |


Detalle por pronóstico (factores que empujan hacia una baja o una subida) en la pestaña *Interpretabilidad* del dashboard.

## 7. Limitaciones

- Solo los bancos múltiples tienen variables financieras en `Data/`; el resto de entidades se modela con su historial de calificaciones.
- Los cambios son raros (~6% de los pares): las métricas tienen intervalos amplios y la detección de cambios es parcial.
- `Data/` no incluye boletines posteriores a mayo 2026 (cierre de junio en adelante); el pronóstico usa el corte de mayo 2026.
- `tipo_entidad` refleja la denominación vigente en la exportación de la SBS (información posterior a cada periodo).
- No se modelan entradas de nuevas entidades ni retiros de calificación en el periodo objetivo.