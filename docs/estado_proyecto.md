# Estado del proyecto antes de pronosticar septiembre 2026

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

Por ello, XGBoost queda como candidato principal para la siguiente evaluación del reporte completo, acompañado de la referencia de persistencia. No se ha declarado ganador universal ni se ha generado o guardado un modelo final entrenado para septiembre 2026.

[Informe completo y limitaciones](../outputs/competencia_historica/20260908T043556Z/RESULTADOS.md).

## Antes de iniciar la siguiente etapa

- Fijar la fecha de información del pronóstico y mantener explícito que los boletines disponibles terminan en mayo 2026.
- Mantener diferenciados el ámbito de todas las entidades y el de bancos con datos financieros.
- Conservar las advertencias sobre versiones históricas, cobertura y convergencia del benchmark.
- Definir el modelo final y las salidas de septiembre 2026 en una tarea posterior. No existe todavía una proyección de ese período.

## Reglas de organización

- El benchmark se ejecuta desde `tools/benchmark/run_historical_benchmark.py`; `src/` queda reservado para el cargador compartido y la futura implementación del pronóstico.
- Los manifiestos de las ejecuciones históricas conservan las rutas y huellas originales de aquella ejecución. No se reescribieron al trasladar el código. Las futuras ejecuciones registrarán las rutas relativas de `src/` y `tools/benchmark/`.

- `Data/` conserva las fuentes de trabajo, no resultados ni sesiones del scraper.
- `outputs/competencia_historica/` conserva cada ejecución íntegra; no se renombraron sus archivos porque las pruebas y referencias dependen de esas rutas.
- `tools/scraping_sbs/descargas_sbs/` conserva el material de recopilación original; no es una segunda fuente de entrenamiento.
- Los entornos, cachés y cookies locales no deben versionarse. No se borró ningún archivo durante esta organización.
