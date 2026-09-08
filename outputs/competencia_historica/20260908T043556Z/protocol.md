# Competencia histórica SBS — protocolo previo a los resultados

Objetivo: comparar exactitud de la próxima nota institucional, no predecir septiembre 2026 todavía.
Solo se permiten los 29 reportes semestrales y 129 boletines dentro de Data. No se incorporan datos externos.

## Calendario fijado

- Ajuste: marzo/septiembre de 2022 y 2023, y marzo 2024. Cada corte se predice entrenando exclusivamente con cortes anteriores.
- Prueba final: septiembre 2024, marzo 2025, septiembre 2025, marzo 2026.
- Parámetros elegidos antes de abrir los resultados finales, maximizando exactitud conjunta de validación, desempatando por RPS.
- La prueba es prequential: parámetros congelados, reentrenamiento expansivo; una nota de una prueba anterior puede entrar en el entrenamiento de la prueba siguiente.
- Se informa por separado septiembre, por ser el mes objetivo. Dos septiembres de prueba no bastan para demostrar superioridad universal.
- Origen simulado: primer día del mes anterior al reporte (agosto para septiembre; febrero para marzo).
- Último mes financiero admisible: cuatro meses antes del reporte (mayo/noviembre). Esto replica la cobertura mayo 2026 disponible para el objetivo septiembre 2026.
- Disponibilidad supuesta del boletín: fin de mes + dos fines de mes. Si consta una actualización posterior, se usa esa fecha posterior. Ninguna fuente con disponibilidad posterior al origen entra en los predictores.
- Se desconoce la fecha original de publicación de muchas versiones locales. Por tanto, se trata de una evaluación retrospectiva con desfase conservador, NO de una reconstrucción point-in-time certificada.

## Poblaciones y predictores

1. Todas las entidades: historial de notas desde 2012. Metadatos de sector tomados del historial anterior, no del sector futuro.
2. Bancos con boletines: mismas filas desde 2016 para dos brazos, con y sin indicadores financieros (ablación).
3. Se evalúan las filas con nota ordinaria observada; RET y ausencia de clasificación no son grados de riesgo. No se modelan entradas, retiros ni cobertura futura de agencias. Nuevas relaciones entidad/agencia se informan por separado.
4. Identificadores normalizados conservadoramente. Correspondencias de nombres bancarios explícitas y auditables; no se realizan emparejamientos difusos. Nombres no vinculables se excluyen del brazo financiero y se reportan.
5. Historial: nota anterior, segunda nota anterior, antigüedad de la nota, longitud de historia, promedio de notas previas de la entidad, agencia, entidad y sector previo.
6. Finanzas: diez ratios comunes de solvencia, cartera, provisiones, eficiencia, ROA/ROE y liquidez. Nivel más reciente disponible, cambio a seis meses (si existe exactamente) y dispersión de hasta seis meses. Se registra antigüedad y cantidad disponible. No se fabrican notas mensuales.
7. Imputación de mediana, escalado y codificación categórica ajustados solo en entrenamiento. Sin SMOTE, sin pesos de clase elegidos mirando la prueba, sin datos externos ni selección de variables con las notas finales.

## Modelos fijados

- Persistencia: última nota observada de esa entidad/agencia; moda del entrenamiento si no existe.
- Ordered Logit acumulativo con umbrales estrictamente ordenados y penalización L2; efectos categóricos regularizados, NO un modelo bayesiano jerárquico completo. Tres intensidades de regularización.
- XGBoost multiclase: tres configuraciones pequeñas de profundidad/regularización; máximo 250 árboles.
- MLP: tres configuraciones pequeñas, cada una promedia probabilidades de tres semillas fijas (2026, 2027, 2028); ninguna semilla se escoge por resultados de prueba.
- Todos reciben el mismo conjunto de variables por brazo; cada familia ajusta tres configuraciones sobre los mismos cinco cortes.

## Criterios y salida

Principal: exactitud de nota exacta. Secundarios: RPS normalizado, error absoluto en escalones, exactitud en casos que cambiaron, detección de rebajas y falsas alarmas.
Los intervalos de diferencias se obtienen mediante bootstrap por entidad, preservando sus fechas y agencias; son descriptivos, no corrigen completamente choques temporales comunes ni selección entre modelos.
Se reportan métricas por corte, solo septiembre, casos sin nota previa, predicciones históricas, parámetros, advertencias de convergencia, cobertura, huellas SHA256 de fuentes y versiones de bibliotecas.
Ningún resultado implica precisión garantizada en septiembre 2026. SHAP no forma parte de esta primera comparación: no mejora la exactitud y se aplicaría al modelo seleccionado después.
