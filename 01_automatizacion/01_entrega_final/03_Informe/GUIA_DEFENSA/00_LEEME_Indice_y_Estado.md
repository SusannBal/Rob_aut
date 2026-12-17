# Guía de defensa — índice, qué leer y estado

Proyecto abierto: `Clasificacion_Cajas_TCP_FINALV2-H_20261215_1027` (TIA V20; PLC_1 CPU 1212C, HMI_1 KTP400 Basic PN). Revisión 16-dic-2026, **solo lectura**, TIA **offline** (no hay Monitor values; no comparé el proyecto con lo cargado en la CPU).

## Qué leer y en qué orden

| # | Archivo | Para qué | Prioridad |
|---|---|---|---|
| 1 | `01_Fundamentos_y_FC_Entradas.md` | conceptos desde cero, entradas/salidas, FC_Entradas | alta (empieza aquí) |
| 2 | `02_OB1_y_Seguridad.md` | Main, FC_Seguridad, emergencia, scans de marcha/emergencia | alta |
| 3 | `03_FB_Principal_y_Secuencia.md` | el corazón: etapas, temporizadores, recorridos | **la más importante** |
| 4 | `04_Cintas_Cilindros_y_Salidas.md` | enclavamientos y salidas | alta |
| 5 | `05_Comunicacion_y_DB.md` | TCP con Ubuntu, trama, DB | media-alta |
| 6 | `06_HMI_Alarmas_y_Diagnostico.md` | HMI, alarmas, cadena de tiempo | alta |
| 7 | `07_Pruebas_y_Preguntas_Defensa.md` | pruebas, fallas, preguntas, repaso | léelo al final y repásalo antes de la defensa |

La guía corta anterior (`..\..\..\GUIA_ESTUDIO_DEFENSA_PROYECTO_ABIERTO.md`) queda como resumen; si algo difiere, **manda esta carpeta**.

| 8 | `08_Verificacion_Final_y_Ubuntu.md` | **lee esto primero tras el índice**: actualiza el estado de revisión (bloques comparados línea por línea en pantalla, HMI restante, DB16, archivos Ubuntu) | alta |

> **Actualización 16-dic (tarde):** FB_Secuencia_SCL (1–269), FB_Comm_PC, FC_Cintas_SCL, FC_Cilindros_SCL y FC_Enlace_PC ya se vieron completos en pantalla y su lógica coincide con el export (solo cambian comentarios "v0.3"). También se revisaron DB16, Inicio, Curvas, Usuario, Ayuda, *HMI alarms* y los 3 archivos Python de Ubuntu (copias locales). Donde `01`–`07` digan "solo export" o "no comprobado" para esos puntos, **manda `08`**. Siguen pendientes: valores online, animaciones, video, cámara↔resultado.

## Etiquetas
[VISTO EN TIA] · [ONLINE] (no se usó) · [EXPORT] (`.scl` exportado; solo FB_Secuencia_SCL, FC_Cintas_SCL, FC_Cilindros_SCL, FC_Enlace_PC y FB_Comm_PC se compararon **visualmente** con la pantalla —FB_Comm_PC hasta la línea 149 de 152—; el resto de exports **no se comparó completo**; igual número de líneas no prueba igualdad) · [DEDUCIDO] · [MESA] (reportado por ti/informe, sin foto ni traza) · [SIMULADO] · [PENDIENTE]. Números en DB = Start values.

## Estado
(Estado actualizado el 16-dic tarde; detalle en `08`.)
- **Visto en pantalla [VISTO EN TIA]:** Main (10 redes), FC_Entradas (9), FC_Seguridad, FC_Habilitar_Salida, FC_Salidas, FC_Alarmas, FC_HMI_Alarmas, FC_Diagnostico_Sensores, FB_Principal_SCL, **FB_Secuencia_SCL (1–269 e interfaz), FC_Cintas_SCL, FC_Cilindros_SCL, FC_Enlace_PC, FB_Comm_PC (1–149 de 152)**, DB HMI/Ajustes/Robot/Secuencia/Alarmas/Diagnostico/Comm_PC, **FB_Principal_SCL_DB [DB16]**, tags HMI, pantallas Ajustes/Proceso/Pruebas/Recetas/Alarmas/**Inicio/Curvas/Usuario/Ayuda**, **editor HMI alarms (4 discretas)** y varios eventos; referencias cruzadas de FB1; enlace del campo de Ajustes (`T_LecturaN_ms` → `HMI.T_Lectura_ms`).
- **Comparado con el export:** la lógica de los 5 bloques anteriores coincide; difieren comentarios "v0.3". Comparación visual, no con herramienta de diferencias.
- **Leído fuera de TIA:** `protocolo.py`, `puente.py`, `nodo_plc.py` (copias locales; no sé si son las que corren en Ubuntu).
- **Sigue sin revisar:** animaciones del HMI y visibilidad/habilitación de botones por estado; segundo campo de Ajustes; *User administration*; FC_HMI_Animaciones; FB_Secuencia [FB1] (solo referencias); valores online; **igualdad proyecto abierto = programa cargado en la CPU** (requiere comparar online/offline); cámara↔resultado↔PLC; fichas, contadores, etapas y video de las pruebas.
- **No es una lectura línea por línea de todo el proyecto.**

## Límites honestos
Emergencia = parada por programa (sin evidencia de corte cableado ni de certificación). Sin finales de carrera: salida activa ≠ movimiento. Un color puede ser de cámara, de Pruebas o fijo desde Ubuntu; el retiro "simulado" no mueve el ABB.

## Hallazgos y diferencias entre fuentes
Ver `07`, sección 9 (T_Robot 60 000 coincide proyecto–informe; guías antiguas 15 000/2000/1000; FB1 sin llamadas; comentarios de FC_Entradas repetidos; informe con 1 advertencia vs. 0 hoy).

## Cómo abrir
Archivos `.md` en `C:\Users\Susann\Documents\UCB\8-SEMESTRE\proy_roborica_automatizacion\00_final_automatizacion\03_Informe\GUIA_DEFENSA\`. Ábrelos con clic en la app, VS Code o Bloc de notas.
