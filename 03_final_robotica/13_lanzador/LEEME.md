# Lanzador v2 · «admin» de la interfaz

    python3 lanzador.py        # abre http://127.0.0.1:9090

Elige el **modo** y lanza todo con la configuración elegida; detecta lo conectado antes de arrancar.

| Modo | Qué lanza | Requerido |
|---|---|---|
| **Brazo real** | `servidor_pc.py --robot transporte-real --pinza real … --interfaz` | PLC e IRC5 |
| **Prueba en seco** | `servidor_pc.py --robot transporte-seco …` (PLC real o simulado) | PLC (real o simulado; el simulador viene en `Simulaciones PFI.zip`: descomprimirlo en `03_final_robotica/`) |
| **Solo simulado** | `interfaz.py --sim` (nada conectado) | nada |

- **Requeridos** (si fallan, Iniciar queda deshabilitado): PLC y brazo (según modo) y los puertos 2000 / interfaz libres (con botón «Liberar» si es un servidor anterior del proyecto).
- **Opcionales** (alerta en rojo, deja iniciar): red 192.168.125.50, cámara 1, cámara 2, calibración ArUco, GO de hoy y C02. Sin cámara 1 el servidor corre con lectura simulada, giro 0 y sin centrado.
- **Confirmación:** al pulsar Iniciar aparece un resumen con la configuración y las alertas; un clic en «Iniciar». No se escribe nada.
- **Cámara 1 · ArUco:** «Ver cámara» abre la cámara (solo con nada lanzado) y dibuja en naranja dónde deberían estar los marcadores y en celeste lo que ve; muestra «ArUco 3/3 en su sitio (x px)» o «CÁMARA MOVIDA». «Recalibrar» aprende los marcadores visibles (≥ 3). Se cierra sola a los 90 s y al iniciar.
- **Admin de la interfaz** (`config_interfaz.json`, se escribe al iniciar): cámaras visibles (1 / 2 / 1 y 2), modo forzado permitido, rutas sin probar permitidas, recojo y dejado iniciales, abrir la interfaz sola.
- PARAR y Volver a cero también están en el lanzador (se reenvían a la interfaz). Cada sesión guarda su registro en `sesiones/`.
- Seguridad: solo 127.0.0.1; POST solo con origen propio y JSON; lista cerrada de opciones; stdin cerrado al subproceso; nunca abre sesiones RWS.

Pruebas: `python3 -m unittest test_lanzador`. El lanzador anterior está en `_archivo/2026-12-16_interfaz_y_lanzador_v1/13_lanzador`.
