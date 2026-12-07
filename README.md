# sbs-clasificaciones

Proyección de las clasificaciones de riesgo del reporte semestral SBS (septiembre 2026).

Autores: Mark Quispe, Yoshiro Vilchez, Junior Yanac.

El proyecto proyecta las clasificaciones de riesgo institucional del Reporte Semestral de la SBS de
**septiembre de 2026**. Usa únicamente los archivos de `Data/` y compara XGBoost multiclase contra tres modelos
alternativos. Los requisitos están en [INSTRUCCIONES.md](INSTRUCCIONES.md).

## Resultados

| Entregable | Ubicación |
|---|---|
| Dashboard HTML con 5 pestañas (autocontenido, funciona sin internet) | [outputs/dashboard/index.html](outputs/dashboard/index.html) |
| Informe de resultados | [outputs/RESULTADOS.md](outputs/RESULTADOS.md) |
| Auditoría de datos | [outputs/auditoria/AUDITORIA_DATOS.md](outputs/auditoria/AUDITORIA_DATOS.md) |
| Pronóstico septiembre 2026 (todos los modelos) | `outputs/pronostico/predicciones.csv` |
| Pronóstico oficial en formato del reporte | `outputs/pronostico/pronostico_oficial.csv` |
| Métricas walk-forward e hiperparámetros | `outputs/modelado/` |

Pestañas del dashboard:

1. **Proyección septiembre 2026**: réplica funcional de la página "Clasificaciones e Informes Semestrales" de la SBS.
   Tiene selector de periodo (proyección o periodos publicados), tipo de entidad, Consultar / Exportar / Búsqueda
   avanzada y bancos primero. Al hacer clic en una letra se abre el detalle: probabilidades, los 4 modelos, factores
   SHAP, historial y, para las entidades que figuran en el boletín, sus indicadores como apoyo a la calificación.
   Solo muestra entidades del reporte semestral.
2. **Reportes semestrales**: estadísticas históricas (por defecto, bancos).
3. **Boletines mensuales** (adicional): gráficos de evolución y, debajo, réplica de la hoja 3 "Indicadores Financieros"
   del Excel del mes elegido (mismas filas, columnas y formato; celda de origen al pasar el cursor).
4. **Comparativo de modelos**: incluye el desempeño en bancos.
5. **Interpretabilidad**: SHAP de XGBoost.

Diseño propio de informe financiero editorial: tema *papel* por defecto (y *nocturno*), titulares serif, cifras en Bahnschrift
y acento latón. De la referencia SBS solo se conserva la estructura de la tabla de clasificaciones, para comparar con facilidad.
Cada calificación va en un recuadro: marco verde ▲ si sube y rojo ▼ si baja respecto del periodo anterior.
Interacción: indicador de pestaña deslizante y entrada en cascada, cifras que cuentan hasta su valor, filas y recuadros
que aparecen escalonados (los cambios laten en verde/rojo), mira de fila y columna con ficha flotante, botones que se hunden
con onda, ficha con apertura/cierre animados, avisos al consultar o exportar, gráficos que se transforman al filtrar, cambio
de tema con barrido circular y atajos de teclado (1–5, ←/→). Los gráficos se construyen al aparecer: barras que crecen
escalonadas, líneas que se trazan y mapas de calor que se descubren; tablas, títulos de sección, franjas de cifras, filtros y
el cajón de búsqueda avanzada también tienen animación de despliegue. Todo se desactiva si el sistema pide reducir el movimiento
(`sbs_clasificaciones/dashboard/interaccion.js`).
Enlaces directos: `index.html#modelos`, `?tema=claro|oscuro`, `?periodo=AAAA-MM` (pestaña 1), `?abrir=ENTIDAD|CLASIFICADORA`,
`?hasta=AAAA-MM#boletines`.

## Uso

```bash
pip install -r requirements.txt

python -m sbs_clasificaciones todo           # pipeline completo (~15 min)

# o paso a paso
python -m sbs_clasificaciones consolidar     # Data/ -> outputs/intermedios/
python -m sbs_clasificaciones auditoria      # -> outputs/auditoria/
python -m sbs_clasificaciones variables      # dataset de modelado con corte temporal
python -m sbs_clasificaciones evaluar        # ajuste + walk-forward de los 4 modelos -> outputs/modelado/
python -m sbs_clasificaciones pronosticar    # septiembre 2026 + SHAP -> outputs/pronostico/
python -m sbs_clasificaciones informe        # -> outputs/RESULTADOS.md
python -m sbs_clasificaciones dashboard      # -> outputs/dashboard/index.html

python -m unittest discover -s tests -t .    # pruebas
```

## Metodología

- **Unidad**: cada par (entidad, clasificadora) vigente en el reporte previo.
- **Objetivo**: dirección del movimiento entre el reporte previo y el objetivo (baja / mantiene / sube). La categoría
  proyectada es la previa desplazada un escalón en esa dirección. Con un 94% de persistencia, este planteamiento
  obliga a los modelos a aprender cuándo cambia una calificación, en vez de copiar la anterior.
- **Corte de información**: para el periodo P se usan el reporte semestral P − 6 meses y el boletín P − 4 meses.
  Para septiembre 2026 son marzo 2026 y mayo 2026. La misma regla se aplica a cada periodo histórico
  (`periodos.ventana_informacion`), y una prueba verifica que alterar datos futuros no cambia las variables.
- **Validación walk-forward**: hiperparámetros elegidos en 2015-03…2017-09 y evaluación en 2018-03…2026-03
  (17 reportes) con hiperparámetros fijos. Los preprocesadores se ajustan dentro de cada partición.
- **Criterio**: F1 macro del movimiento, con IC 95% por bootstrap de reportes. También se reportan la detección de
  cambios, las falsas alarmas, la exactitud de categoría y los baselines de persistencia y momentum.
- **Modelos**:
  - XGBoost multiclase (principal).
  - Regresión logística ordinal con L2, implementación propia en `modelos/ordinal.py`.
  - Random Forest.
  - HistGradientBoosting.

  La justificación de cada uno está en `modelos/catalogo.py` y en la pestaña 5.

## Arquitectura

```
config/
  proyecto.yaml            rutas, periodo objetivo, regla de corte, escala, hojas a extraer
  alias_entidades.csv      grafías de los boletines -> nombre canónico del reporte semestral
sbs_clasificaciones/
  __main__.py              CLI
  config.py · periodos.py · texto.py · entidades.py
  fuentes/                 formato real por bytes, parser HTML semestral, parser de boletines por título de hoja
  consolidacion.py         ETL: Data/ -> tablas largas (parquet)
  auditoria/               inventario, perfiles semestral/boletín, relaciones, informe
  variables/               historial de calificaciones, variables financieras, ensamblado del dataset
  modelos/                 catálogo de los 4 modelos y regresión ordinal propia
  evaluacion/              walk-forward, búsqueda de hiperparámetros, métricas, experimento y selección
  pronostico.py            reentrenamiento final y pronóstico del periodo objetivo
  interpretabilidad.py     SHAP exacto de XGBoost (global, dependencias, explicaciones locales)
  informe_resultados.py    outputs/RESULTADOS.md
  dashboard/               datos.py (payload), nucleo.js + una pestaña por archivo, estilos.css, plantilla.html
tests/                     parsers, periodos, ausencia de fuga temporal, modelo ordinal, métricas
```

### Principios

- **`Data/` es de solo lectura**: todo lo derivado se escribe en `outputs/`.
- **No se confía en extensiones ni en números de hoja**: el formato se detecta por bytes y las hojas del boletín se
  ubican por su título interno.
- **Identidad de entidades explícita**: la auditoría falla de forma visible ante nombres sin mapear o colisiones.
- **Las predicciones no se corrigen** hacia la calificación previa.

## Hallazgos de la auditoría que condicionan el diseño

- Los reportes semestrales de 2012-03 a 2026-03 (29) son HTML; los boletines BM-00101 de 2015-09 a 2026-05 (129)
  son xlsx y BIFF.
- La SBS exporta la historia con el **nombre y tipo vigentes** de cada entidad (p.ej. ALFIN BANCO desde 2012).
- **Class y Asociados** deja de calificar tras 2022-09, y Moody's Local absorbe 30 de sus entidades en 2023-03.
- El boletín cubre **solo la banca múltiple**: 42 de los 150 pares a pronosticar tienen variables financieras.
- El Ratio de Capital Global se publica con 1 o 2 meses de rezago; la fecha real se guarda como `periodo_dato`.
