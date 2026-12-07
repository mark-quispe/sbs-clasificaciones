# Resultados — Proyección del Reporte Semestral SBS 2026-09

_Generado el 2026-10-05 00:10 con `python -m sbs_clasificaciones informe`._

## 1. Planteamiento

- **Unidad de predicción**: cada par (entidad, clasificadora) vigente en el reporte previo.
- **Objetivo**: dirección del movimiento entre el reporte previo y el objetivo — baja / mantiene / sube. La categoría proyectada es la previa desplazada un escalón en la dirección predicha. Así el problema no se puede resolver copiando la calificación anterior: el baseline de persistencia predice siempre «mantiene».
- **Información admisible**: reporte semestral previo y boletín de 4 meses antes del objetivo (para septiembre 2026: marzo 2026 y mayo 2026). La misma regla se aplica a cada periodo histórico.
- **Datos**: 3,745 transiciones con objetivo observado, 150 pares a pronosticar; 48 variables numéricas + 2 categóricas.

## 2. Protocolo de validación

- Ajuste de hiperparámetros (búsqueda aleatoria, walk-forward): 2015-03 → 2017-09.
- Evaluación (walk-forward, hiperparámetros fijos): 2018-03 → 2026-03 (17 reportes, 2,228 pares). Para cada reporte P se entrena con objetivos ≤ P − 6 meses.
- Preprocesamiento (one-hot, recorte de colas, imputación, escalado) ajustado dentro de cada partición.
- Criterio de selección: **F1 macro** del movimiento. IC 95% por bootstrap de reportes completos.
- La ventana de evaluación no se usó para modificar variables, modelos ni hiperparámetros.

## 3. Modelos

- **XGBoost multiclase** (seleccionado): Modelo principal. Boosting de árboles con regularización L1/L2, submuestreo y manejo nativo de faltantes: captura interacciones no lineales (p.ej. nivel previo × discrepancia con otras clasificadoras) y tolera que solo los bancos tengan variables del boletín. Salida softmax de 3 clases.
- **Regresión logística ordinal**: El objetivo es ordinal (baja < mantiene < sube) y los cambios son escasos (~6%). Un modelo de odds proporcionales con penalización L2 usa ese orden, tiene pocos parámetros (resiste mejor el sobreajuste con ~230 cambios) y sus coeficientes son directamente interpretables. Es el contraste lineal frente a los modelos de árboles.
- **Random Forest**: Ensamble por bagging: promedia árboles profundos e independientes, por lo que tiene menor varianza que el boosting en muestras pequeñas y es robusto a las colas extremas de los ratios del boletín. Contrasta si la ganancia de XGBoost viene del boosting secuencial o simplemente de usar árboles.
- **HistGradientBoosting**: Boosting por histogramas con crecimiento por hojas (estilo LightGBM), regularización L2 y manejo nativo de faltantes. Es una implementación de boosting distinta de XGBoost (crecimiento por niveles): permite verificar que el resultado del modelo principal no dependa de una implementación particular.

Hiperparámetros elegidos:


| Modelo | Hiperparámetros |
|---|---|
| XGBoost multiclase | alfa_peso=0.5, colsample_bytree=0.651, gamma=0.7062, learning_rate=0.1452, max_depth=5, min_child_weight=17.52, n_estimators=260, reg_alpha=0.004794, reg_lambda=4.388, subsample=0.62 |
| Regresión logística ordinal | C=0.003059, alfa_peso=0.75 |
| Random Forest | min_samples_leaf=5, max_features=0.5, max_depth=3, alfa_peso=0.75 |
| HistGradientBoosting | alfa_peso=1, l2_regularization=2.915, learning_rate=0.07982, max_features=0.7364, max_iter=129, max_leaf_nodes=23, min_samples_leaf=45 |


## 4. Resultados fuera de muestra


| Modelo | F1 macro | Exactitud balanceada | Detección de cambios | Precisión en cambios | Falsas alarmas | Exactitud de categoría | MAE (escalones) | Log-loss | IC 95% F1 macro |
|---|---|---|---|---|---|---|---|---|---|
| XGBoost multiclase ★ | 0.451 | 0.463 | 0.229 | 0.194 | 0.058 | 0.899 | 0.110 | 0.321 | 0.417 – 0.476 |
| Regresión logística ordinal | 0.447 | 0.467 | 0.244 | 0.162 | 0.079 | 0.892 | 0.114 | 0.616 | 0.400 – 0.502 |
| Random Forest | 0.409 | 0.463 | 0.252 | 0.146 | 0.089 | 0.869 | 0.139 | 0.494 | 0.357 – 0.480 |
| HistGradientBoosting | 0.425 | 0.426 | 0.168 | 0.172 | 0.049 | 0.904 | 0.105 | 0.309 | 0.386 – 0.463 |
| Persistencia (baseline) | 0.323 | 0.333 | 0.000 | — | 0.000 | 0.941 | 0.067 | 0.265 | 0.321 – 0.326 |
| Momentum (baseline) | 0.358 | 0.356 | 0.061 | 0.071 | 0.049 | 0.900 | 0.107 | — | 0.326 – 0.393 |


Diferencias pareadas (bootstrap por reportes):


| Comparación | Diferencia F1 macro | IC 95% | P(XGBoost mejor) |
|---|---|---|---|
| XGBoost − Regresión logística ordinal | 0.004 | -0.056 a 0.053 | 57% |
| XGBoost − Random Forest | 0.042 | -0.027 a 0.101 | 88% |
| XGBoost − HistGradientBoosting | 0.026 | -0.016 a 0.069 | 85% |
| XGBoost − Persistencia (baseline) | 0.128 | 0.087 a 0.160 | 100% |
| XGBoost − Momentum (baseline) | 0.093 | 0.041 a 0.141 | 100% |


**Modelo seleccionado: XGBoost multiclase** (F1 macro 0.451 frente a 0.323 de la persistencia). Los cuatro modelos superan a los baselines; las diferencias entre modelos son pequeñas frente a su incertidumbre.

## 5. Pronóstico 2026-09

Movimientos predichos por modelo:


| modelo | baja | mantiene | sube |
|---|---|---|---|
| HistGradientBoosting | 7 | 142 | 1 |
| Regresión logística ordinal | 6 | 133 | 11 |
| Random Forest | 13 | 135 | 2 |
| XGBoost multiclase | 4 | 146 | 0 |


Cambios proyectados por el modelo seleccionado (XGBoost multiclase):


| entidad | clasificadora | categoria_previa | categoria_pronosticada | movimiento_predicho | p_baja | p_mantiene | p_sube | modelos_que_predicen_cambio |
|---|---|---|---|---|---|---|---|---|
| CRAC DEL CENTRO | JCR Latino America | D+ | D | baja | 0.59 | 0.39 | 0.02 | 4 |
| CRAC LOS ANDES | JCR Latino America | B- | C+ | baja | 0.74 | 0.25 | 0.01 | 4 |
| CRAC LOS ANDES | Microrate | C+ | C | baja | 0.67 | 0.31 | 0.02 | 3 |
| FINANCIERA QAPAQ | PCR (Pacific Credit Rating) | C | C- | baja | 0.81 | 0.18 | 0 | 3 |


Pares en los que al menos 3 de los 4 modelos predicen un cambio:


| entidad | clasificadora | categoria_previa | modelos_que_predicen_cambio | HistGradientBoosting | Regresión logística ordinal | Random Forest | XGBoost multiclase |
|---|---|---|---|---|---|---|---|
| CRAC DEL CENTRO | JCR Latino America | D+ | 4 | D | D | D | D |
| CRAC LOS ANDES | JCR Latino America | B- | 4 | C+ | C+ | C+ | C+ |
| CRAC LOS ANDES | Microrate | C+ | 3 | C | C+ | C | C |
| FINANC. PROEMPRESA | Apoyo y Asociados Internacionales | C | 3 | C- | C- | C- | C |
| FINANC. PROEMPRESA | Moodys Local PE Clasificadora de Riesgo | C | 3 | C- | C- | C- | C |
| FINANCIERA QAPAQ | PCR (Pacific Credit Rating) | C | 3 | C- | C | C- | C- |


Tabla completa: `outputs/pronostico/predicciones.csv`; formato del reporte: `outputs/pronostico/pronostico_oficial.csv`.

## 6. Interpretabilidad (XGBoost, SHAP)


| variable | descripcion | importancia (\|SHAP\| medio) |
|---|---|---|
| nivel_otras | Nivel promedio asignado por las otras clasificadoras | 1.59 |
| nivel_previo | Nivel de la calificación en el reporte previo (0 = A+ … 12 = E) | 1.15 |
| tasa_cambio_clasificadora | Frecuencia histórica de cambios de la clasificadora | 0.98 |
| dif_vs_otras | Nivel propio menos el promedio de las otras (+ = más severa) | 0.91 |
| semestres_sin_cambio | Reportes consecutivos con la misma calificación | 0.79 |
| pct_subidas_sistema | Proporción de subidas en todo el sistema en el último reporte | 0.71 |
| pct_bajas_sistema | Proporción de bajas en todo el sistema en el último reporte | 0.63 |
| pct_subidas_segmento | Proporción de subidas en el segmento en el último reporte | 0.62 |
| segmento | Segmento de la entidad (Banco, Seguros, CMAC, CRAC, Financiera, Otros) | 0.52 |
| antiguedad_par | Reportes en que la clasificadora ha calificado a la entidad | 0.5 |


Detalle por pronóstico (factores que empujan hacia una baja o una subida) en la pestaña *Interpretabilidad* del dashboard.

## 7. Limitaciones

- Solo los bancos múltiples tienen variables financieras en `Data/`; el resto de entidades se modela con su historial de calificaciones.
- Los cambios son raros (~6% de los pares): las métricas tienen intervalos amplios y la detección de cambios es parcial.
- `Data/` no incluye boletines posteriores a mayo 2026 (cierre de junio en adelante); el pronóstico usa el corte de mayo 2026.
- `tipo_entidad` refleja la denominación vigente en la exportación de la SBS (información posterior a cada periodo).
- No se modelan entradas de nuevas entidades ni retiros de calificación en el periodo objetivo.