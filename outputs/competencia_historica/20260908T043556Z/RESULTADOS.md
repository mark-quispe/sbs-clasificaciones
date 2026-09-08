# Competencia histórica de calificaciones SBS

Solo datos locales. No se ha generado un pronóstico de septiembre de 2026.

## Lectura de los resultados

- **Todas las entidades, solo historial:** XGBoost obtuvo 503/555 aciertos (90,63%), tres más que persistencia (500/555). Esos tres aciertos netos adicionales provienen de relaciones entidad/agencia sin nota anterior. No acertó la nueva nota exacta en ninguno de los 30 casos que cambiaron. Su intervalo de diferencia frente a persistencia incluye cero: no se demuestra superioridad estable.
- **Bancos con boletines:** ganó persistencia con 143/149 (95,97%). Ordered Logit y XGBoost empataron con 142/149 (95,30%); MLP obtuvo 139/149 (93,29%). En esos bancos solo hubo cinco cambios conocidos, todos mejoras; no hay rebajas con las que evaluar detección de deterioro. Ordered Logit con finanzas acertó una de esas cinco mejoras.
- **Solo septiembre, bancos con boletines:** persistencia, Ordered Logit y XGBoost empataron con 71/72 (98,61%). MLP obtuvo 70/72. Son solo dos cortes de septiembre.
- **Aporte financiero en esta especificación:** XGBoost mantuvo el mismo número de aciertos con y sin boletines; Ordered Logit mejoró uno; MLP perdió tres. Esto no demuestra que los boletines carezcan de información útil, solo que esta primera especificación no superó a persistencia en exactitud bancaria.
- **Advertencia sobre la red neuronal:** registró ajustes que alcanzaron el máximo de 400 iteraciones sin satisfacer el criterio de convergencia. Sus cifras describen el presupuesto ejecutado, no una comparación concluyente contra redes completamente convergidas ni contra todas sus arquitecturas. No se aumentó el presupuesto ni se volvieron a elegir parámetros después de conocer la prueba final.
- **Alcance:** primera competencia pequeña y reproducible. No hay base para prometer 99% ni para afirmar que algún algoritmo haya ganado universalmente.

## Diseño

- Validación: cinco cortes entre marzo 2022 y marzo 2024.
- Prueba final: septiembre 2024, marzo 2025, septiembre 2025 y marzo 2026.
- Hiperparámetros congelados antes de la prueba. Reentrenamiento expansivo en cada corte.
- Exactitud de nota exacta como criterio principal; RPS como desempate.
- El MLP promedia tres semillas fijas. Ordered Logit usa penalización L2, no un modelo jerárquico bayesiano.
- Solo se predicen filas con nota ordinaria publicada; no retiros, ausencia ni cobertura de agencias.

## Prueba final — 4 cortes: 555 calificaciones totales; 149 del subconjunto bancario

**Un caso = una calificación de una entidad, emitida por una clasificadora, en un período.** No es un archivo ni una entidad única. Los casos son los mismos para todos los modelos dentro de cada ámbito; no se suman entre modelos.

Períodos evaluados: **septiembre 2024, marzo 2025, septiembre 2025 y marzo 2026**.

- **Todas las entidades:** 135 + 135 + 135 + 150 = **555 calificaciones**.
- **Bancos vinculados a los boletines:** 35 + 35 + 37 + 42 = **149 calificaciones**, incluidas dentro de las 555. Los brazos «historial» e «historial + boletines» usan exactamente esos mismos 149 casos.

| Ámbito | Modelo | Aciertos / casos | Exactitud | Error en escalones | RPS | Aciertos en cambios | Rebajas detectadas / reales | Falsas alertas de rebaja |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Todas: historial | Persistencia | 500/555 | 90.09% | 0.238 | 0.01982 | 0/30 | 0/12 | 0 |
| Todas: historial | Ordered Logit | 498/555 | 89.73% | 0.151 | 0.01244 | 0/30 | 1/12 | 2 |
| Todas: historial | XGBoost | 503/555 | 90.63% | 0.164 | 0.01136 | 0/30 | 0/12 | 0 |
| Todas: historial | MLP | 502/555 | 90.45% | 0.168 | 0.01184 | 0/30 | 0/12 | 1 |
| Bancos: historial | Persistencia | 143/149 | 95.97% | 0.047 | 0.00391 | 0/5 | 0/0 | 0 |
| Bancos: historial | Ordered Logit | 141/149 | 94.63% | 0.054 | 0.00397 | 0/5 | 0/0 | 0 |
| Bancos: historial | XGBoost | 142/149 | 95.30% | 0.047 | 0.00357 | 0/5 | 0/0 | 0 |
| Bancos: historial | MLP | 142/149 | 95.30% | 0.047 | 0.00347 | 0/5 | 0/0 | 0 |
| Bancos: historial + boletines | Persistencia | 143/149 | 95.97% | 0.047 | 0.00391 | 0/5 | 0/0 | 0 |
| Bancos: historial + boletines | Ordered Logit | 142/149 | 95.30% | 0.047 | 0.00768 | 1/5 | 0/0 | 0 |
| Bancos: historial + boletines | XGBoost | 142/149 | 95.30% | 0.047 | 0.00358 | 0/5 | 0/0 | 0 |
| Bancos: historial + boletines | MLP | 139/149 | 93.29% | 0.067 | 0.00415 | 0/5 | 0/0 | 2 |

## Solo septiembre 2024 y 2025 — 270 calificaciones totales; 72 del subconjunto bancario

Esta tabla es un **subconjunto de la prueba final anterior**, no una prueba adicional. Cada caso sigue siendo una calificación por entidad, clasificadora y período.

- **Todas las entidades:** 135 de septiembre 2024 + 135 de septiembre 2025 = **270 calificaciones**.
- **Bancos vinculados a los boletines:** 35 de septiembre 2024 + 37 de septiembre 2025 = **72 calificaciones**, incluidas dentro de las 270 y también de los 149 casos bancarios de la tabla anterior.

| Ámbito | Modelo | Aciertos / casos | Exactitud |
|---|---|---:|---:|
| Todas: historial | Persistencia | 251/270 | 92.96% |
| Todas: historial | Ordered Logit | 248/270 | 91.85% |
| Todas: historial | XGBoost | 252/270 | 93.33% |
| Todas: historial | MLP | 250/270 | 92.59% |
| Bancos: historial | Persistencia | 71/72 | 98.61% |
| Bancos: historial | Ordered Logit | 71/72 | 98.61% |
| Bancos: historial | XGBoost | 71/72 | 98.61% |
| Bancos: historial | MLP | 71/72 | 98.61% |
| Bancos: historial + boletines | Persistencia | 71/72 | 98.61% |
| Bancos: historial + boletines | Ordered Logit | 71/72 | 98.61% |
| Bancos: historial + boletines | XGBoost | 71/72 | 98.61% |
| Bancos: historial + boletines | MLP | 70/72 | 97.22% |

## Resultado de selección previa a la prueba

- Todas: historial: familia seleccionada en validación: **XGBoost**. Parámetros y todas las alternativas en `selection.json`.
- Bancos: historial: familia seleccionada en validación: **Ordered Logit**. Parámetros y todas las alternativas en `selection.json`.
- Bancos: historial + boletines: familia seleccionada en validación: **XGBoost**. Parámetros y todas las alternativas en `selection.json`.

## Diferencia de exactitud frente a persistencia

Intervalos descriptivos por bootstrap de entidades. No controlan por completo los choques comunes de cada semestre ni la selección entre modelos.

| Ámbito | Modelo | Diferencia (puntos porcentuales) | Intervalo 95% |
|---|---|---:|---:|
| Bancos: historial | MLP | -0.67 | [-2.05, 0.00] |
| Bancos: historial | Ordered Logit | -1.34 | [-3.27, 0.00] |
| Bancos: historial | XGBoost | -0.67 | [-2.05, 0.00] |
| Bancos: historial + boletines | MLP | -2.68 | [-7.48, 0.67] |
| Bancos: historial + boletines | Ordered Logit | -0.67 | [-2.88, 1.47] |
| Bancos: historial + boletines | XGBoost | -0.67 | [-2.05, 0.00] |
| Todas: historial | MLP | 0.36 | [-0.54, 1.24] |
| Todas: historial | Ordered Logit | -0.36 | [-1.73, 0.99] |
| Todas: historial | XGBoost | 0.54 | [-0.53, 1.62] |

## Cobertura y límites

- Fuentes leídas: 29 semestrales y 129 boletines; 2092 filas bancarias mensuales extraídas de diez ratios de la hoja 3.
- Filas ordinarias históricas: 4078. Filas por ámbito: {'Todas: historial': 3944, 'Bancos: historial': 694, 'Bancos: historial + boletines': 694}.
- Todos los archivos se inventariaron; no todas sus hojas son predictores. Los meses posteriores al corte admisible no se usan en cada pronóstico.
- Bancos con y sin finanzas usan exactamente las mismas filas y fechas de entrenamiento/prueba.
- Las aseguradoras, cajas y cooperativas permanecen en el ámbito histórico, no reciben ratios bancarios.
- Antigüedad financiera máxima: dos meses respecto del corte mayo/noviembre; no se rellenan indefinidamente instituciones desaparecidas.
- Se respetan las fechas explícitas de actualización; en su ausencia se supone disponibilidad dos fines de mes después del mes reportado.
- No se conocen todas las versiones originales ni sus fechas de publicación. No es un backtest point-in-time certificado; los reportes semestrales también pueden contener revisiones y nombres normalizados retrospectivamente.
- Las notas A+ a E son ordinales. RET y celdas vacías se excluyen como objetivos; las notas previas faltantes se conservan como casos sin historia.
- Identidad: las equivalencias de encabezados bancarios son explícitas. No se modelan fusiones o traspasos automáticamente.
- Encabezados bancarios sin correspondencia: ['B. Cencosud'].
- Advertencias de ajuste registradas: 61. Revisar diagnostics.json; no se ocultaron ni cambiaron configuraciones después de la prueba.
- Esta comparación no agota todas las arquitecturas ni presupuestos de optimización y no certifica qué modelo ganará en septiembre 2026.

## Auditoría

`protocol.md`: protocolo previo; `source_audit.json`: huellas y procedencia temporal; `selection.json`: validación y parámetros; `predictions.json`: probabilidades históricas por fila; `fold_metrics.json`: resultados por corte; `summary.json`: agregado; `environment.json`: versiones.
