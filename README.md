# Historial de Clasificaciones de Riesgo SBS

El objetivo final del proyecto es predecir las clasificaciones de riesgo SBS de septiembre de 2026.

El proyecto incluye un cargador del historial y una competencia retrospectiva entre modelos. **La competencia solo predice cortes históricos; no genera todavía la proyección de septiembre de 2026.**

## Mapa del proyecto

```text
Data/                         Fuentes de trabajo originales, organizadas por año
src/                          Cargador compartido; futura implementación del pronóstico
tests/                        Comprobaciones del benchmark
tools/
  benchmark/                  Preparación y ejecución de la competencia histórica
  scraping_sbs/               Proceso original de recopilación de la SBS
    descargas_sbs/            Bitácora, sesión local y copias originales de descarga
docs/                         Protocolo y estado de preparación
outputs/
  competencia_historica/      Resultados y auditoría de cada ejecución
requirements.txt              Dependencias del cargador
requirements-benchmark.txt    Dependencias de la competencia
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

La categoría histórica `D-`, ausente en el programa anterior, ahora se reconoce. Los ratings no reciben todavía un valor numérico porque esa codificación dependerá del modelo que se elija después.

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

`Data/` contiene los 29 reportes semestrales y los 129 boletines bancarios mensuales originales, organizados por año. No incluye proyecciones, archivos procesados ni resultados de modelos. Los derivados de la competencia se guardan exclusivamente en `outputs/competencia_historica/`.

## Código fuente

- `src/prepare_sbs_history.py`: carga y valida los 29 reportes; no predice ni genera resultados.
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

El pronóstico de septiembre 2026 y la explicación SHAP, si procede, quedan para una etapa posterior.

## Primera ejecución

[Resultados completos](outputs/competencia_historica/20260908T043556Z/RESULTADOS.md).

XGBoost obtuvo 503/555 aciertos globales frente a 500/555 de persistencia. En bancos con boletines, persistencia obtuvo 143/149 y Ordered Logit y XGBoost 142/149. La ventaja global de XGBoost es pequeña y su intervalo descriptivo incluye cero; no prueba superioridad estable. Los ajustes MLP registraron límites de convergencia y sus resultados son provisionales bajo el presupuesto fijado. No se alteraron los hiperparámetros tras ver la prueba.
