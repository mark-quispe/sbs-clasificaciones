# Recopilación original de datos SBS

Esta carpeta conserva el proceso de scraping aportado por el usuario. Antes estaba en `web scrapping/`; se trasladó completa sin cambiar el contenido de sus archivos.

## Contenido

- `run_scraper.py`: entrada del proceso.
- `scraper_sbs.py`: implementación de la recopilación.
- `catalogo_sbs.py`: catálogo de reportes.
- `config.py`: configuración y rutas relativas a esta carpeta.
- `requirements.txt`: dependencias propias del scraper, separadas de las del benchmark.
- `descargas_sbs/descargas_log.csv`: bitácora original de las descargas.
- `descargas_sbs/sbs_cookies.json`: sesión local; excluida de Git. No compartir ni publicar su contenido.
- `descargas_sbs/BM-00101_Boletin_Informativo_Mensual/`: las 129 copias originales de descarga, conservadas como respaldo del proceso y excluidas de Git para no duplicar el conjunto de trabajo.

## Fuente de trabajo

El benchmark utiliza exclusivamente los archivos de `../../Data/`, no esta carpeta de descargas. Se verificó que los 129 boletines aquí conservados coinciden byte a byte (SHA256) con los de `Data/BM-00101_Boletin_Informativo_Mensual/`.

El destino predeterminado del scraper continúa siendo su propia carpeta `descargas_sbs`, porque la configuración calcula la ruta respecto de `config.py`. No se cambió esa configuración ni se ejecutó el scraper para verificar acceso a la SBS. Las descargas futuras no se incorporan automáticamente al conjunto de trabajo.
