<br>
<p align="center">
  <a href="https://github.com/mark-quispe/sbs-clasificaciones"><img src="docs/logo.svg" alt="SBS clasificaciones" height="250" width="250"/></a>
</p>

<p align="center">
  Anticipa qué <b>clasificaciones</b> de riesgo de la <b>SBS</b> suben o bajan en el próximo reporte semestral 📈📉
</p>

<p align="center">
  <a href="requirements.txt"><img src="https://img.shields.io/badge/hecho%20con-Python-8A6A24?logo=python&logoColor=white" alt="Hecho con Python"></a>
  <a href="sbs_clasificaciones/modelos/catalogo.py"><img src="https://img.shields.io/badge/modelo-XGBoost-8A6A24?logo=scikitlearn&logoColor=white" alt="Modelo XGBoost"></a>
  <a href="Data/"><img src="https://img.shields.io/badge/datos-SBS%202012%E2%80%932026-8A6A24" alt="Datos SBS 2012–2026"></a>
  <a href="outputs/RESULTADOS.md"><img src="https://img.shields.io/badge/septiembre%202026-3%20de%206%20cambios-8A6A24" alt="Septiembre 2026: 3 de 6 cambios acertados"></a>
</p>

<p align="center">
  <a href="docs/INFORME_TECNICO.md">Informe técnico</a> (<a href="docs/INFORME_TECNICO.pdf">PDF</a>) | <a href="#resultado-principal">Resultados</a> | <a href="outputs/dashboard/index.html">Dashboard</a> | <a href="#reproducirlo">Reproducirlo</a>
</p>

<div align="center">
<table>
<tbody>
<td align="center">
<img width="2000" height="0" alt="" aria-hidden><br>
<sub>Proyecto de Mark Quispe, Yoshiro Vilchez y Junior Yanac. Los requisitos del trabajo están en <a href="INSTRUCCIONES.md">INSTRUCCIONES.md</a>.</sub><br>
<img width="2000" height="0" alt="" aria-hidden>
</td>
</tbody>
</table>
</div>

Cada semestre la SBS publica las clasificaciones de riesgo que las clasificadoras (Apoyo, Moody's, PCR, JCR, MicroRate) le dan a bancos, cajas, financieras y aseguradoras. Este proyecto proyecta el reporte de **septiembre 2026** usando solo los reportes y boletines anteriores que están en `Data/`, y compara cuatro modelos para ver cuál anticipa mejor los cambios.

- **Proyección por calificación**: para cada entidad y clasificadora dice si su nota sube, baja o se mantiene, con sus probabilidades.
- **Dashboard sin internet**: un solo archivo HTML con la proyección, la historia de los reportes, los boletines, el comparativo de modelos y qué variables pesan en cada predicción.
- **Examen contra el reporte real**: cuando se importa el reporte publicado, el dashboard muestra en qué acertó y en qué no.

<p align="center">
  <img src="docs/dashboard.png" width="760" alt="Pestaña de proyección del dashboard: filtros de periodo, tipo de entidad y entidad; resumen de bancos con 50 calificaciones, 2 que suben y 0 que bajan; y la tabla de septiembre 2026 con la nota de cada clasificadora por entidad">
</p>

## Resultado principal

- **Las notas casi nunca cambian.** Entre un reporte y el siguiente solo cambia el 6 % de las calificaciones. Por eso no sirve medir cuántas notas "acierta" el modelo (repetir la anterior ya acierta el 94 %): se mide el **F1 de cambios**, que solo premia anticipar subidas y bajadas en la dirección correcta.
- **XGBoost es el modelo elegido.** En 17 reportes de prueba (2018–2026), cada uno proyectado solo con lo que se sabía antes, obtiene un F1 de cambios de 0,189. Los otros tres modelos quedan entre 0,166 y 0,181, una diferencia que no es significativa.
- **Septiembre 2026: acertó 3 de los 6 cambios reales.** Marcó 5 subidas y 4 bajadas; acertaron las subidas de Banco Falabella (Moody's), CMAC Tacna (JCR) y CMCP Lima (JCR).
- **Hay un techo.** Con la información de `Data/` es difícil pasar de 1 o 2 aciertos por semestre en promedio: casi todos los cambios ocurren en cajas y financieras, que no tienen boletín mensual. Las pruebas para superarlo están documentadas en el dashboard.

| Modelo | F1 de cambios (2018–2026) | Septiembre 2026 |
|---|---|---|
| **XGBoost** (elegido) | **0,189** | **3 de 6** |
| Random Forest | 0,181 | 1 de 6 |
| Regresión logística ordinal | 0,174 | 0 de 6 |
| Red neuronal (MLP) | 0,166 | 1 de 6 |
| Repetir la nota anterior | 0,000 | 0 de 6 |

Random Forest es el que mejor ordena las probabilidades (ROC-AUC del cambio 0,80 frente a 0,71 de XGBoost), pero al marcar los cambios rinde parecido. El informe completo, con la matriz de confusión, ROC-AUC, PR-AUC y el desempeño por tipo de entidad (bancos, financieras, cajas municipales y cajas rurales), está en [outputs/RESULTADOS.md](outputs/RESULTADOS.md).

## Ver el dashboard

Descarga [outputs/dashboard/index.html](outputs/dashboard/index.html) y ábrelo con doble clic: funciona en cualquier navegador y sin internet.

1. **Proyección Septiembre 2026**: la tabla del reporte con la nota proyectada. Haz clic en una nota para ver sus probabilidades, los cuatro modelos y qué variables la empujan.
2. **Reportes semestrales**: la historia de las clasificaciones desde 2012.
3. **Boletines mensuales**: los indicadores financieros de los bancos.
4. **Comparativo de modelos**: las métricas, la regla de decisión y las pruebas de mejora.
5. **Interpretabilidad**: qué variables pesan más en XGBoost.

> [!TIP]
> Para compararlo con el resultado real, pulsa **Importar** y elige `septiembre2026.xls`. Aparece la opción **Proyección vs real**, con cada acierto y falsa alarma marcados, y el examen en **Comparativo de modelos**.

## Datos

| Fuente | Qué contiene | Periodo |
| --- | --- | --- |
| Reportes semestrales de clasificaciones (`Data/reportes_semestrales/`) | La nota de cada clasificadora para cada entidad | 29 reportes, marzo 2012 a marzo 2026 |
| Boletín Informativo Mensual BM-00101 (`Data/BM-00101_Boletin_Informativo_Mensual/`) | Balance, resultados e indicadores de la banca múltiple | 129 boletines, septiembre 2015 a mayo 2026 |
| Reporte real de septiembre 2026 (`septiembre2026.xls`) | Solo para calificar la proyección, nunca para entrenar | Septiembre 2026 |

> [!NOTE]
> El boletín solo cubre bancos: 42 de las 150 calificaciones a proyectar tienen datos financieros, el resto solo tiene su historial de notas. En septiembre 2026 la SBS dejó de incluir las cooperativas en el reporte, así que esas calificaciones no se pueden comparar.

## Cómo se hizo

1. **Unidad.** Cada par entidad y clasificadora vigente en el reporte anterior. El modelo predice si su nota baja, se mantiene o sube un escalón.
2. **Sin mirar el futuro.** Para proyectar un reporte solo se usa el semestral de seis meses antes y el boletín de cuatro meses antes (para septiembre 2026: marzo y mayo 2026). Una prueba automática verifica que cambiar datos posteriores no altera nada.
3. **Validación como en la vida real.** Los modelos se ajustan con 2015–2017 y se evalúan en los 17 reportes de 2018 a 2026, cada uno entrenado solo con lo anterior.
4. **Cuatro modelos.** Uno de cada enfoque: regresión logística ordinal (lineal), Random Forest (ensamble de árboles), XGBoost (boosting, el principal) y una red neuronal MLP. Se elige XGBoost salvo que otro sea claramente mejor.
5. **Regla de decisión.** Cuántas subidas y bajadas marcar sale del ritmo de los últimos 8 reportes publicados; cuáles, de las que el modelo ve más claras. Sin esta regla los modelos casi solo marcaban bajadas.
6. **Nada de copiar la nota anterior.** Las predicciones no se corrigen hacia la calificación previa.

## Reproducirlo

> [!TIP]
> Pídeselo a Claude:
>
> ```text
> Clona mark-quispe/sbs-clasificaciones de GitHub, instala lo que pide requirements.txt y corre el pipeline completo con python -m sbs_clasificaciones todo.
> ```

A mano (probado con Python 3.11):

```bash
pip install -r requirements.txt
python -m sbs_clasificaciones todo        # todo el proceso, unos 15 minutos
```

O paso a paso:

```bash
python -m sbs_clasificaciones consolidar   # lee Data/ y arma las tablas
python -m sbs_clasificaciones auditoria    # revisa los datos -> outputs/auditoria/
python -m sbs_clasificaciones variables    # arma el dataset de modelado
python -m sbs_clasificaciones evaluar      # entrena y valida los 4 modelos -> outputs/modelado/
python -m sbs_clasificaciones pronosticar  # proyecta septiembre 2026 -> outputs/pronostico/
python -m sbs_clasificaciones examen       # califica contra septiembre2026.xls -> outputs/examen/
python -m sbs_clasificaciones informe      # -> outputs/RESULTADOS.md
python -m sbs_clasificaciones dashboard    # -> outputs/dashboard/index.html

python -m unittest discover -s tests -t .  # pruebas
```

Se comprueba que funcionó cuando se abre `outputs/dashboard/index.html` y la pestaña 1 muestra la proyección.

## Estructura

```
Data/                    datos originales de la SBS (solo lectura)
config/proyecto.yaml     periodo objetivo, rutas, regla de decisión
sbs_clasificaciones/     el código: lectura de datos, variables, modelos, evaluación, pronóstico y dashboard
experimentos/            pruebas de mejora que no forman parte del proceso principal
docs/                    resumen de las pruebas de mejora, logo y capturas
outputs/                 todo lo que genera el proceso: auditoría, métricas, pronóstico, informe y dashboard
tests/                   pruebas automáticas
```

## Tecnologías

- <a href="https://www.python.org/"><img src="docs/stack/python.svg" width="14" height="14"/> Python</a>, con <a href="https://pandas.pydata.org/"><img src="docs/stack/pandas.svg" width="14" height="14"/> pandas</a> y <a href="https://numpy.org/"><img src="docs/stack/numpy.svg" width="14" height="14"/> NumPy</a>
- <a href="https://xgboost.ai/">XGBoost</a> y <a href="https://scikit-learn.org/"><img src="docs/stack/scikitlearn.svg" width="14" height="14"/> scikit-learn</a> para los modelos, con <a href="https://scipy.org/"><img src="docs/stack/scipy.svg" width="14" height="14"/> SciPy</a> para la regresión ordinal
- <a href="https://plotly.com/python/"><img src="docs/stack/plotly.svg" width="14" height="14"/> Plotly</a> y <a href="https://jinja.palletsprojects.com/"><img src="docs/stack/jinja.svg" width="14" height="14"/> Jinja</a> para el dashboard

## Autores

Mark Quispe, Yoshiro Vilchez y Junior Yanac.
