# Dónde quedamos y qué sigue (corte: 2026-12-03, tarde)

## Decisiones del grupo
- PLC-robot: puente PC (Snap7 al PLC + RWS al robot) en lugar de PROFINET (el IRC5 no tiene la opción). Informar al docente.
- Robot: sin técnico ni cambio de batería; solo actualizar cuentarrevoluciones (04_robot_abb/actualizar_cuentarrevoluciones.md). Controlador SIEMPRE ENCENDIDO para conservarlos (pedir permiso al docente; cartel "NO APAGAR").
- Visión: 2 cámaras (cenital + frontal), con fase de entrenamiento/fotos. Objetivo propuesto en 01_documentacion/OBJETIVO_VISION.md. Meta y destino de la caja negra: SIN CONFIRMAR.
- Gemelo virtual de la mesa: pendiente de medidas (09_gemelo_virtual).

## Estado hecho
- Red verificada: PLC 192.168.1.33 por eno2 (192.168.1.50), robot 192.168.125.1 por adaptador USB (192.168.125.10). Script 08_respaldos/red_mesa.sh.
- Robot en guardstop por dispositivo de habilitación suelto (cadenas AS/GS/SS y ES2 cerradas) + ejes 2 y 3 sin sincronizar + batería SMB perdida. NO se movió.
- Robot: placa DSQC 652 (DI0-15, DO0-15, nombres genéricos); falta saber qué DO maneja la pinza (creen que es neumática).
- Snap7 conecta al PLC (CPU en RUN) pero lee E/S con error: probablemente PUT/GET desactivado.
- Cámara USB Microdia en /dev/video0 funciona. Fotos: vacia_00..04 (banda clara, ~176-181/255) y prueba.
- Válvulas biestables vs 6 salidas: sin resolver.

## Próximos pasos sugeridos (en este orden)
1. Puente PC-PLC: bloque de datos con las 10 señales + programa Snap7 probado contra servidor Snap7 simulado.
2. Visión: conectar 2.ª cámara, script de captura dual, fotos negra/blanca/dudosa por sesión, comparar con banda vacía, ajustar umbrales.
3. Revisar el SCL de Rob_aut para válvulas biestables y probar en PLCSIM.
4. GRAFCET, esqueleto del informe, tablas de E/S y protocolo de pruebas.
5. Rellenar 09_gemelo_virtual/mesa_gemelo_plantilla.json y construir el visor 3D.
6. Con el docente: ver PENDIENTES_DOCENTE.md (PUT/GET, pruebas con tensión, válvulas, caja negra en cíclico, cámaras, fechas).

## Pendientes personales
- Contraseña de Ubuntu: NO se cambió (la que se usaba falló en sudo). Vía: modo de recuperación de Ubuntu (decisión de la persona usuaria).
- Mover el proyecto a una carpeta propia permanente.

## Actualización 2026-12-10
Ver 07_bitacora/2026-12-10_estado_tia_y_guia_paralela.md: el lado Windows ya compiló FB_Comm_PC (0 errores) sin descargar al PLC; riesgos antes de la descarga (I7/I8 cruzados, emergencia enclavada en PLCSIM, direcciones de salidas, 42 advertencias, backup). Lado Ubuntu: servidor corregido (una sola conexión) y con salida detallada; 11/11 pruebas. Guía en paralelo en 10_puente_tcp/recibido_2026-12-10/.

## Actualización 2026-12-11 (tarde): integración del brazo
- Alcance confirmado: el brazo ABB levanta la caja negra; 2 cámaras para visión; RWS por la conexión existente.
- Robot (lectura 14:05): MANR, guardstop, RAPID detenido, ejes 1/3/5/6 sin sincronizar, juntas ilegibles (HTTP 400), módulo VEVAS no cargado.
- Hallazgos del repo de Flor: VEVAS_RWS.mod NO maneja la pinza; velocidad al 5 % (retiro >= ~30 s); requiere "Iniciar" en el FlexPendant; máx. 45° por orden.
- Hecho: 11_robot_integracion (plan por puertas R0-R6, robot_integracion.py en seco, poses_plantilla.json); servidor con --robot sim|rws-dry (rws-real bloqueado), falla segura y 'rearmar'; controles B1/B5 (nolisto/listo, dentro/fuera). 27 pruebas OK.
- El servidor que corre desde las 13:23 es la versión ANTERIOR: reiniciarlo para cargar lo nuevo.
- Pendiente: decisiones D1-D6 del plan (destino, pinza, tiempos del PLC, programa RAPID, zona, agarre), sincronizar ejes.
- 2026-12-11: pinza = neumática paralela de 2 dedos (fotos en 01_documentacion/fotos_pinza); destino de la negra = caja fuera de la cinta con trayectoria guardada. Añadida PinzaRWS (en seco, sin probar). Falta tipo de válvula y señal DO. 21 pruebas del robot+pinza y 16 del servidor OK.
- 2026-12-11 15:2x: ejes sincronizados (cuentarrevoluciones actualizados por Default User, aviso de batería 38215 persiste). Pose home guardada: [-0.01, 0.02, -0.02, 0.02, -0.01, 0.01]. Herramienta de solo lectura `pose NOMBRE` (11_robot_integracion/guardar_pose.py) guarda en poses_robot.json y poses_registro.jsonl. Siguiente: enseñar sobre_lectura, agarre, sobre_destino, soltar con el FlexPendant.
- 2026-12-11 16:1x: poses guardadas: home (15:43), sync_16h02 (referencia tras re-sincronizar) y agarre [12.39, 39.94, -42.12, 0.31, 75.48, 19.35]. Faltan sobre_lectura, sobre_destino, soltar y poses intermedias (home->agarre excede 45° en J5). El controlador perdió los cuentarrevoluciones a las ~15:49 (reinicio tras paros de emergencia) y se volvió a sincronizar a las 16:02. Opción B (mover desde el PC: crear_go + verificar_c02 con el docente) queda para otra sesión; hoy se vuelve a cero a mano.
- 2026-12-11 16:3x: pose soltar guardada [35.85, 18.19, 3.07, 0.31, 46.30, -2.57]. Regla de trayectoria segura (subir recto -> viajar a altura constante -> bajar recto) implementada y probada en cálculo; agarre está en el límite de alcance (solo ~40 mm de subida vertical con la pinza hacia abajo). Poses propuestas en 11_robot_integracion/poses_propuestas_NO_ENSENADAS.json. Pendiente: medidas de la caja y de las guías, enseñar sobre_lectura/sobre_destino.
