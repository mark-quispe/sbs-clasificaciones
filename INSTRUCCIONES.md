# PROYECTO: prediccion de las Clasificaciones e Informes Semestrales de las Empresas Clasificadoras de Riesgo del periodo semestral Septiembre 2026

## Autores

- Mark Quispe
  
- Yoshiro Vilchez
  
- Junior Yanac
  

---

## 1. Objetivo general

Desarrollar un proyecto completo para predecir las clasificaciones de riesgo crediticio institucional correspondientes al Reporte Semestral de septiembre de 2026 de la SBS**, utilizando exclusivamente la información histórica que se encuentra disponible dentro de la carpeta local `data/`.

La información recopilada abarca aproximadamente desde **2015 hasta 2026** e incluye principalmente:

- Reportes semestrales de clasificaciones.
  
- Boletines informativos mensuales.
  
- Otros archivos Excel de la SBS que se encuentren dentro de `data/` y que sean útiles para construir variables predictoras.
  

El modelo principal del proyecto será **XGBoost Multiclase**, pero deberá compararse rigurosamente contra **otros tres modelos , los mejores que encuentres para esta tarea** , obteniendo un total de **4 modelos evaluados**.

El producto final debe permitir determinar cuál de estos modelos ofrece la mejor capacidad real para proyectar las clasificaciones semestrales de septiembre de 2026.

---

# 2. Restricción fundamental sobre los datos

## FUENTE ÚNICA DE INFORMACIÓN

Toda la información utilizada para entrenamiento, validación, análisis y predicción debe provenir exclusivamente de:

`data/`

NO buscar datos adicionales en Internet.

NO descargar nuevos archivos de la SBS.

NO completar información faltante mediante fuentes externas.

NO reemplazar los datos disponibles con datasets públicos encontrados en Internet.

Yo ya realicé la recopilación y descarga de los archivos necesarios.

Antes de desarrollar los modelos, inspecciona completamente la carpeta `data/`, identifica los archivos existentes, sus hojas, columnas, períodos disponibles, formatos y relaciones entre ellos.

No asumas la estructura de los Excel antes de analizarlos.

---

# 3. Primera tarea: arquitectura del proyecto

Antes de entrenar cualquier modelo, crea una estructura profesional, modular y mantenible para el proyecto.

Puedes modificar, dividir, unir o crear módulos adicionales cuando sea técnicamente conveniente.

La arquitectura no debe ser decorativa: **cada módulo creado debe tener una función real

---

# 4. Auditoría inicial de los datos

Antes del modelado, realiza un inventario automático de `data/`.

Determina:

- archivos encontrados;
  
- tipo de archivo;
  
- hojas disponibles;
  
- número de registros;
  
- columnas;
  
- tipos de datos;
  
- rango temporal;
  
- valores nulos;
  
- duplicados;
  
- instituciones presentes;
  
- empresas clasificadoras;
  
- categorías de clasificación;
  
- posibles identificadores;
  
- variables comunes entre archivos;
  
- diferencias de nomenclatura entre años;
  
- cambios históricos en formatos;
  
- inconsistencias en nombres de instituciones;
  
- posibles variables útiles para predicción.
  

Debes distinguir claramente qué información corresponde a:

1. Reportes semestrales.
  
2. Boletines mensuales.
  
3. Otros archivos auxiliares.
  

No destruyas ni modifiques los archivos originales.

---

---

La predicción representa lo que habría sido posible conocer **antes de publicarse el Reporte Semestral de septiembre de 2026**.

Por lo tanto, una observación histórica utilizada para simular una predicción solamente puede emplear información que hubiera estado disponible en ese momento.

No utilizar accidentalmente:

- clasificaciones futuras;
  
- boletines publicados posteriormente al período objetivo;
  
- columnas derivadas de información futura;
  
- estadísticas calculadas utilizando todo el dataset;
  
- transformaciones ajustadas antes de realizar la separación temporal.
  

Los encoders, imputadores, escaladores , etc, demás transformaciones que aprendan parámetros deben ajustarse exclusivamente con los datos de entrenamiento correspondientes.

---

# 7. Modelo principal: XGBoost Multiclase

El modelo central será:

**XGBoost Multiclase**

Debe implementarse correctamente y no limitarse a utilizar parámetros por defecto.

---

# 8. Otros tres modelos

Selecciona **tres algoritmos adicionales técnicamente apropiados** para comparar con XGBoost.

La selección debe justificarse después de inspeccionar la naturaleza real de los datos.

No elijas modelos únicamente para completar el requisito.

Todos deben utilizar exactamente la misma definición del objetivo y una estrategia de evaluación

Al final tendremos:

1. XGBoost Multiclase.
  
2. Modelo alternativo 1.
  
3. Modelo alternativo 2.
  
4. Modelo alternativo 3.
  

---

# 9. RIESGO

Existe un riesgo metodológico importante:

> no quiero caer en simplemente repetir la clasificación del reporte semestral anterior q puede producir una precisión aparentemente alta debido a la persistencia natural de las clasificaciones.

---

# 12. Predicción final — Septiembre 2026

generar la proyección correspondiente al:

**Reporte Semestral SBS — Septiembre 2026**

NO modificar artificialmente las predicciones para hacerlas coincidir con la clasificación previa.

---

# 13. Dashboards HTML en pestañas

Los resultados deben presentarse mediante dashboards en un HTML interactivo y profesionales. en pestañas

## Dashboard principal pestaña 1

Crear un dashboard inspirado visualmente en la organización del reporte semestral de la SBS mostrado en la imagen de referencia que proporcionare en ese momento para que sepas como diseñar la primera pestaña

## Dashboard de reportes semestrales pestaña 2

Mostrar estadísticas históricas como lo hacen los dashboard

## Dashboard de boletines mensuales pestaña 3

Mostrar la información consolidada proveniente de los boletines mensuales.

Debe permitir analizar su evolución histórica y las variables relevantes utilizadas posteriormente por los modelos.

## Dashboard estadístico de boletines pestaña 4

Crear visualizaciones estadísticas específicas para las variables de los boletines mensuales como los dashboard suelen presentar

## Dashboard comparativo de modelos pestaña 5

Comparar los cuatro modelos que predicieron para periodo semestral septiembre 2026

---

# 14. Interpretabilidad

No quiero únicamente una tabla con predicciones.

Debemos poder explicar por qué el modelo produce determinados resultados.

Para q XGBoost

---

# 17. Forma de trabajo

No intentes construir todo en un único archivo gigantesco.

Trabaja progresivamente sobre la arquitectura creada.

Puedes:

- crear módulos;
  
- modificar módulos existentes;
  
- fusionar módulos;
  
- eliminar módulos innecesarios;
  
- crear nuevas funciones;
  
- reorganizar la arquitectura;
  

siempre que mejore técnicamente el proyecto.

---

# 18. PRIMERA EJECUCIÓN

Empieza AHORA por:

1. Inspeccionar la carpeta `data/`.
  
2. Crear la arquitectura inicial de carpetas y módulos.
  

**No empieces entrenando XGBoost.**

Primero entiende y estructura correctamente los datos disponibles.

A partir de los resultados reales de esta auditoría, continúa implementando progresivamente el pipeline completo hasta llegar a la predicción de septiembre de 2026 y los dashboards finales.