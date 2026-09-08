# Estado del proyecto: pronóstico de septiembre 2026

## Material organizado

| Componente | Ubicación | Estado |
|---|---|---|
| Notas institucionales | `Data/reportes_semestrales/` | 29 cortes: marzo 2012–marzo 2026 |
| Boletines bancarios | `Data/BM-00101_Boletin_Informativo_Mensual/` | 129 meses: septiembre 2015–mayo 2026 |
| Recopilación original | `tools/scraping_sbs/` | Código, dependencias, bitácora y copias de descargas conservados |
| Cargador compartido | `src/prepare_sbs_history.py` | Se conserva intacto para su reutilización |
| Preparación y benchmark | `tools/benchmark/` | Trasladado desde `src`; ajustes de importaciones y rutas, sin cambios de modelos |
| Verificaciones | `tests/` | Controles del benchmark y sus resultados; importaciones adaptadas a la nueva ubicación |
| Protocolo | `docs/protocolo_competencia.md` | Calendario, candidatos, variables y límites de evaluación |
| Resultados históricos | `outputs/competencia_historica/20260908T043556Z/` | Informe, métricas, selección, probabilidades históricas y auditoría |

## Resultado que se conserva como referencia

XGBoost fue el mejor por exactitud global usando historial: 503/555 frente a 500/555 de persistencia. La diferencia es pequeña y no acredita superioridad estable. En bancos con boletines, persistencia ganó con 143/149; XGBoost y Ordered Logit lograron 142/149. La red neuronal registró límites de convergencia.

El usuario eligió XGBoost para la implementación. El pronóstico usa la variante con boletines para bancos vinculables y la histórica para el resto, con referencia histórica global por fila. Esta combinación no se evaluó como un único sistema; no se declara ganadora universal ni se reutiliza el porcentaje del benchmark como certeza sobre septiembre.

[Informe completo y limitaciones](../outputs/competencia_historica/20260908T043556Z/RESULTADOS.md).

## Implementación del pronóstico

- Entrada: `src/predict_september2026.py`. Exportador Excel: `src/export_semestral.mjs`.
- Corte informativo convencional: antes del 1 de agosto de 2026; boletines hasta mayo. Se conserva el horizonte de la competencia.
- Salidas: `Data/reporte semestral 2026.xlsx` y `Data/reporte semestral 2026.json`, identificadas como estimaciones no oficiales.
- Modelos, variables y auditoría: `outputs/prediccion_septiembre2026/`, separado de la competencia original.
- Se mantienen los límites de cobertura, revisiones históricas y probabilidades no calibradas. No se estiman nuevas relaciones ni estados RET/vacíos.
- JSON preparado para consumirse posteriormente: historial observado, pronóstico y boletines separados. No se implementó el dashboard HTML.

## Reglas de organización

- El benchmark se ejecuta desde `tools/benchmark/run_historical_benchmark.py`; `src/` contiene el cargador y la implementación del pronóstico. El constructor temporal de variables se comparte desde `tools/benchmark/benchmark_data.py` para evitar diferencias entre entrenamiento e inferencia; no se cambian sus reglas.
- Los manifiestos de las ejecuciones históricas conservan las rutas y huellas originales de aquella ejecución. No se reescribieron al trasladar el código. Las futuras ejecuciones registrarán las rutas relativas de `src/` y `tools/benchmark/`.

- `Data/` conserva originales en sus dos subcarpetas; el Excel y JSON solicitados se guardan como excepción en la raíz, nunca se leen como entradas.
- `outputs/competencia_historica/` conserva cada ejecución íntegra; no se renombraron sus archivos porque las pruebas y referencias dependen de esas rutas.
- `tools/scraping_sbs/descargas_sbs/` conserva el material de recopilación original; no es una segunda fuente de entrenamiento.
- Los entornos, cachés y cookies locales no deben versionarse. No se borró ningún archivo durante esta organización.
