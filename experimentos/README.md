# Experimentos

Prototipos de las pruebas de mejora. No forman parte del pipeline (`python -m sbs_clasificaciones`); el resumen
que muestra el dashboard está en `docs/pruebas_mejora.json`.

Se ejecutan desde esta carpeta, después de `evaluar` y `pronosticar`:

```powershell
cd experimentos; python regla_direccion.py
```

| Script | Qué prueba |
|---|---|
| `regla_direccion.py` | Cuota por dirección frente a la regla anterior, con ventanas de 1, 2 y 4 reportes (reutiliza las probabilidades walk-forward) |
| `regla_direccion2.py` | Cuota por dirección + propagar a la entidad, y ensamble de los 4 modelos |
| `regla_direccion3.py` | Sensibilidad a la ventana de la cuota (4 a 16 reportes y todo el historial) |
| `bootstrap_regla.py` | Intervalo de la mejora (bootstrap por reportes) y qué marca la regla en septiembre 2026 |
| `rasgos_recuperacion.py` | Variables de recuperación y ciclo con XGBoost (reentrena walk-forward) |
| `oos.py`, `seleccion.py`, `variantes.py`, `etapas.py`, `separar.py`, `comun.py` | Pruebas anteriores: ensambles, cuota total, dos etapas, nivel entidad, separar bancos |

El reporte real de septiembre 2026 (`septiembre2026.xls`) solo se usa para calificar; ninguna prueba lo usa para
entrenar ni para elegir parámetros.
