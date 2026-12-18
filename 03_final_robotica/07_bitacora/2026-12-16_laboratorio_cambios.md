# 2026-12-16 · sesión de laboratorio: cambios que quedaron en el sistema

## Controlador y velocidad
- Módulo `VEVAS_RWS.mod` parcheado instalado en el IRC5 (techo 50 % de la ficha + velocidad programable `vvPcVel`). C02 verificado (12 pruebas por junta + recorrido continuo OK). GO de hoy con tope 50 %.
- Velocidad de trabajo programada: **10 %** (`fijar_velocidad.py N`; el lanzador la fija al iniciar en modo real si se rellena el campo).
- El robot queda con el servidor VEVAS en el controlador; el programa `IMT342_Automatico/ServidorAutomatico` del docente quedó detenido (hay que volver a poner su PP si lo necesita).

## Calibración de J1 y J2 (alguien la cambió en el robot)
- Poses enseñadas desplazadas (archivo `11_robot_integracion/poses_robot.json`, copias `poses_robot_antes_offset_*`): **J1 +2,01°** y **J2 +0,80°** en `sobre_lectura`, `agarre`, `sobre_destino`, `soltar`, `soltar_caja`; y **J1 +2,3° extra solo en `sobre_lectura` y `agarre`** (la pinza quedaba ~2 cm al lado del punto blanco: medido con el brazo en manual, J1 centrado = 14,8°). `inicio_retraido` y `cero_alto` sin cambio.
- Herramienta: `aplicar_offset_j1.py --junta N --grados X [--solo poses] [--aplicar]` (en seco por defecto).
- `rutas.FONDO_MIN_MM` bajó de 130 a 122 mm (con J2 +0,80° el fondo de la caja al soltar es 122,3 en el modelo; físicamente igual que ayer).

## Bajada de 35 a 50 mm
- Validado en el robot real: la bajada bajo el hover es de **50 mm** (antes 35 por el pistón). `prueba_sobre_caja.BAJAR_MAX_MM = 50`, `ActuadorSobreCaja(bajar_mm=50)`. Punta del hover 376 mm, abajo 326 mm.

## Cámara 1
- Exposición de 70 a **45** (`camaras.json`, copia `camaras_v1_exposicion70.json`): con la sala más iluminada la tapa negra daba V=93 (> umbral 80).
- Ventana de votos **adaptativa** (`ClasificadorCamara.ventana_s()`): con ~4-8 cuadros/s la ventana de 0,8 s no juntaba 5 votos y todo salía NO SEGURO. El servidor imprime los cuadros/s cada 10 s.
- Si el brazo no alcanza la caja (`ActuadorTransporte.plan_viable`), el servidor manda **NO SEGURO** (recircula) en vez de dejar fallar al robot. Alcance con 50 mm: ≈ x 311..400 px alrededor de y=243 (la caja del lab en (300,238) no es alcanzable; en (308,234) sí).
- IK vertical robusta (`prueba_sobre_caja.ik_pose`, Levenberg-Marquardt): antes divergía (J2=15404°) con la caja a ~21 mm de la referencia.

## Movimiento
- Recorridos continuos sin paradas (`enviar_recorrido`); solo dos pausas: 3 s sobre la caja y 2 s al soltar. Sin permisos con `--interfaz`.

## Herramientas nuevas
- `abrir_pinza.py` (abre DO7 con confirmación), `prueba_recojo_camara.py [--real] [--solo-hover] [--bajar-mm N]` (hover + bajada guiados por la cámara, sin pinza), `calibrar_centrado.py` (ajuste fino del centrado con la pinza sobre el punto blanco; no hizo falta).
- Lanzador v2 (`13_lanzador`) e interfaz v2 (`15_interfaz`).

## Pendiente
- Prueba de agarre completa (cerrar pinza, subir, llevar al recipiente) con las poses nuevas; revisar que caiga en el recipiente (`soltar_caja` se movió).
- Ver cuántas cajas del tope de la banda caen fuera del alcance (x < ~311 px) y se recirculan.
