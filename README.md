# Historial de Clasificaciones de Riesgo SBS

El objetivo final del proyecto es predecir las clasificaciones de riesgo SBS de septiembre de 2026.

El proyecto incluye un cargador, una competencia retrospectiva y el pronóstico de septiembre de 2026 con XGBoost. La competencia sigue separada: sus resultados históricos no se sobrescriben. **El nuevo reporte es una estimación propia, no una publicación oficial de la SBS.**

## Mapa del proyecto

```text
Data/                         Originales por año y los dos entregables de septiembre 2026
src/                          Cargador, pronóstico XGBoost y exportación Excel
tests/                        Comprobaciones del benchmark y del pronóstico
tools/
  benchmark/                  Preparación y ejecución de la competencia histórica
  scraping_sbs/               Proceso original de recopilación de la SBS
    descargas_sbs/            Bitácora, sesión local y copias originales de descarga
docs/                         Protocolo y estado de preparación
outputs/
  competencia_historica/      Resultados y auditoría de cada ejecución
  prediccion_septiembre2026/   Modelos, variables, auditoría y copias de los entregables
requirements.txt              Dependencias del cargador
requirements-benchmark.txt    Dependencias de la competencia
requirements-prediction.txt   Dependencias del pronóstico
.venv-benchmark/               Entorno local, excluido de Git
```

- [Estado para la siguiente etapa](docs/estado_proyecto.md).
- [Proceso de recopilación](tools/scraping_sbs/README.md).
- [Protocolo de la competencia](docs/protocolo_competencia.md).
- [Resultados del benchmark](outputs/competencia_historica/20260908T043556Z/RESULTADOS.md).

Se conservaron las rutas de `Data`, `tests` y `outputs`, y el cargador compartido permanece en `src`. El benchmark se trasladó a `tools/benchmark` ajustando únicamente importaciones, registro de rutas e instrucciones; no se cambiaron los modelos ni se repitió la competencia. La carpeta antes llamada `web scrapping` está en `tools/scraping_sbs`, con su contenido original intacto.

## Reportes utilizados

El cargador encuentra recursivamente los reportes llamados `marzoAAAA.xls` y `septiembreAAAA.xls`. Actualmente utiliza los **29 reportes semestrales consecutivos**, desde marzo de 2012 hasta marzo de 2026.

El código comprueba:

- continuidad de los periodos semestrales;
- estructura y agencias requeridas en cada archivo;
- duplicados por periodo y entidad;
- categorías de rating desconocidas;
- normalización conservadora de nombres para mayúsculas, tildes y puntuación.

La categoría histórica `D-` se reconoce. El modelo codifica las notas ordinarias de A+ a E con rangos de 0 a 12. `RET` y las celdas vacías no se convierten en notas ordinarias.

## Organización de `Data`

```text
Data/
├── BM-00101_Boletin_Informativo_Mensual/
│   ├── 2015/  # septiembre a diciembre
│   ├── ...
│   └── 2026/  # enero a mayo
└── reportes_semestrales/
    ├── 2012/
    │   ├── marzo2012.xls
    │   └── septiembre2012.xls
    ├── ...
    └── 2026/
        └── marzo2026.xls
```

`Data/` conserva los 29 reportes semestrales y los 129 boletines bancarios mensuales originales, organizados por año. Por petición del usuario, se añaden directamente en su raíz `reporte semestral 2026.xlsx` y `reporte semestral 2026.json`. Ninguno es una fuente de entrenamiento: los lectores solo buscan dentro de las dos carpetas de originales. Los derivados de la competencia siguen exclusivamente en `outputs/competencia_historica/`.

## Código fuente

- `src/prepare_sbs_history.py`: carga y valida los 29 reportes; no predice ni genera resultados.
- `src/predict_september2026.py`: reconstruye variables, verifica el CSV auxiliar, reentrena XGBoost con los parámetros congelados y genera las notas de septiembre.
- `src/export_semestral.mjs`: presenta el resultado en Excel y produce vistas de verificación con `@oai/artifact-tool`.
- `tools/benchmark/benchmark_data.py`: extrae diez indicadores comunes de los boletines y construye variables históricas con cortes temporales.
- `tools/benchmark/benchmark_models.py`: Ordered Logit regularizado, XGBoost y MLP de tres semillas.
- `tools/benchmark/run_historical_benchmark.py`: ajusta, evalúa y documenta la competencia histórica junto con persistencia.
- `docs/protocolo_competencia.md`: protocolo fijado antes de los resultados.
- `tests/test_historical_benchmark.py`: controles de matemáticas, métricas, correspondencias y exclusión temporal.

## Ejecución

```bash
pip install -r requirements.txt
python src/prepare_sbs_history.py
```

El programa informa cuántos reportes, entidades y clasificaciones logró cargar y termina con el mensaje `No se ejecuto ninguna prediccion.` No escribe archivos derivados.

Para utilizar el historial desde el futuro código del modelo:

```python
from prepare_sbs_history import load_all_semester_reports

history = load_all_semester_reports()
datos_por_entidad = history.wide
datos_por_agencia = history.long
control_de_calidad = history.quality
```

## Competencia histórica

Preparación de un entorno local en Windows y ejecución:

```powershell
python -m venv .venv-benchmark
.\.venv-benchmark\Scripts\python.exe -m pip install -r requirements-benchmark.txt
.\.venv-benchmark\Scripts\python.exe -m unittest discover -s tests -v
.\.venv-benchmark\Scripts\python.exe tools/benchmark/run_historical_benchmark.py
```

Cada ejecución crea una carpeta nueva, nunca sobrescribe los XLS. Entrega `RESULTADOS.md`, métricas, predicciones históricas, parámetros seleccionados, advertencias, versiones y huellas de las fuentes en JSON.

- Validación para seleccionar parámetros: cinco cortes de marzo 2022 a marzo 2024.
- Prueba final: septiembre 2024, marzo 2025, septiembre 2025 y marzo 2026.
- Parámetros congelados antes de la prueba; cada corte se entrena con el historial anterior.
- Todas las entidades compiten con historial; los bancos vinculables compiten además con boletines. Un tercer brazo usa esos mismos bancos sin indicadores para medir su aporte.
- Criterio principal: nota exacta. También se muestran cambios, rebajas, error ordinal, probabilidades y resultados específicos de septiembre.
- Ordered Logit es acumulativo con penalización L2 y efectos categóricos; no se presenta como implementación completa del modelo multivariado jerárquico del artículo.

### Límite de disponibilidad histórica

Para septiembre se utilizan boletines como máximo de mayo; para marzo, de noviembre. Se supone disponibilidad dos fines de mes después del período y se respeta cualquier fecha de actualización explícita posterior. Las versiones originales no están disponibles para todos los archivos: el backtest es conservador, pero no una reconstrucción point-in-time certificada.

El pronóstico de septiembre 2026 tiene un punto de entrada independiente, descrito a continuación. El dashboard HTML y SHAP no forman parte de esta entrega.

## Pronóstico de septiembre de 2026

En el entorno local existente:

```powershell
.\.venv-benchmark\Scripts\python.exe src/predict_september2026.py
```

Para instalar las dependencias en otro entorno, usar `requirements-prediction.txt`. La exportación Excel requiere además Node y `@oai/artifact-tool`: el script detecta el runtime incluido en esta instalación de Codex. En otro equipo, indicar `SBS_NODE` (ejecutable) y `SBS_NODE_MODULES` (directorio de paquetes que contiene `@oai/artifact-tool`). No descarga ni instala dependencias automáticamente. `--json-only` permite ejecutar el modelo sin el exportador Excel. `--replace` permite regenerar los entregables de `Data`; las ejecuciones anteriores permanecen en `outputs`.

- Lee los 29 reportes y 129 boletines. Usa diez indicadores comunes de la hoja 3, sus rezagos y variabilidad; no todas las hojas del boletín.
- En esta base, 119 boletines aportan a las variables históricas o de septiembre. Diez se leen y conservan en el JSON, pero sus actualizaciones son posteriores al origen donde habrían servido y quedan fuera de las ventanas elegibles. `financial_source_usage` documenta cada exclusión. El encabezado histórico `B. Cencosud` no se vincula automáticamente a otra entidad.
- El modelo global usa objetivos desde septiembre de 2012; marzo de 2012 aporta antecedentes. La variante financiera usa casos vinculables desde marzo de 2016. Ambos se reentrenan hasta marzo de 2026, incluidos los anteriores cortes de prueba.
- Aplica XGBoost con boletines a los bancos vinculables y XGBoost histórico a las demás filas. Conserva también la predicción global histórica de referencia. **Esta política combinada no fue evaluada como un único sistema y no hereda automáticamente el 90,63 % del benchmark global.**
- Mantiene el horizonte del benchmark: corte informativo anterior al 1 de agosto de 2026 y boletines como máximo de mayo. Las fechas de disponibilidad son supuestas salvo actualizaciones explícitas.
- Pronostica solo las relaciones entidad–clasificadora con nota ordinaria en marzo de 2026. No anticipa nuevas entidades, retiros o altas de cobertura. `RET` y vacíos se conservan como antecedentes, con pronóstico nulo.
- Las probabilidades son del modelo sin calibración; no son exactitud garantizada. La escasa detección de cambios en el benchmark sigue siendo una limitación importante.

El Excel contiene la matriz por entidad y agencia, el detalle de notas/probabilidades y la metodología. El JSON tiene `schema_version`, metadatos, escala, agencias, `history` (observado), `forecast` (estimado), `monthly` (indicadores) y procedencia. Conserva identificadores estables por entidad y campos de periodo/tipo/agencia para el futuro dashboard. `kind` y `status` impiden confundir observaciones con predicciones; valores ausentes se escriben como `null`, nunca `NaN`.

`dataset_SBS_completo.csv`, si está presente, se coteja con los datos reconstruidos. Es una exportación derivada: no se concatena como si aportara observaciones independientes. Ante discrepancias, el proceso se detiene para revisión.

En `outputs/prediccion_septiembre2026/<ejecución>/` quedan los modelos `.ubj`, los transformadores, las clases/variables, los datos de entrenamiento e inferencia, las huellas de los originales, el entorno y los controles de exportación. Los transformadores `.joblib` solo deben cargarse desde ejecuciones propias y confiables.

## Primera ejecución

[Resultados completos](outputs/competencia_historica/20260908T043556Z/RESULTADOS.md).

XGBoost obtuvo 503/555 aciertos globales frente a 500/555 de persistencia. En bancos con boletines, persistencia obtuvo 143/149 y Ordered Logit y XGBoost 142/149. La ventaja global de XGBoost es pequeña y su intervalo descriptivo incluye cero; no prueba superioridad estable. Los ajustes MLP registraron límites de convergencia y sus resultados son provisionales bajo el presupuesto fijado. No se alteraron los hiperparámetros tras ver la prueba.
