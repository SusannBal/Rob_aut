# 99 · Simulación (no se usa para ningún resultado)

Aquí se guarda todo lo que se probó **sin el equipo real completo**. Se conserva como respaldo del desarrollo,
pero **ningún dato, cifra, figura ni conclusión del informe sale de esta carpeta**. Los resultados usan solo
`../02_robotica/pruebas_reales/` y `../03_vision/pruebas_reales/`.

| Carpeta | Qué es |
|---|---|
| `herramientas/` | PLC simulado (`plc_simulado.py`, `lanzar_par.py`, `cliente_plc_sim.py`) y `servidor_falso.py`. El lanzador llama a `lanzar_par.py` desde aquí cuando se elige «PLC simulado» |
| `registros/` | Sesiones del lanzador en modo SECO o SIMULADO, registros con el color puesto a mano y una lectura forzada desde la interfaz |
| `tests_automaticos/` | Pruebas automáticas del código con robot, PLC y cámaras simulados, guardadas con la ruta de su carpeta original |
| `gemelo_virtual/` | Plantilla de la mesa para el gemelo virtual |

Los modos `--sim` de `02_robotica/15_interfaz/interfaz.py` y `02_robotica/16_regalo/regalo_web.py` también son simulaciones:
sirven para ensayar la interfaz sin equipo y no generan datos de pruebas.
