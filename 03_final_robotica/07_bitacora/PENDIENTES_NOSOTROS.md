# Lo que podemos hacer NOSOTROS (sin tensión y sin mover el robot) (2026-12-03)

## 1. Visión (05_vision)
- [ ] Fotos de caja negra y blanca en el punto de lectura (misma cámara, misma altura, misma luz). Sube la cámara para que la caja quepa entera.
- [ ] Añadir comparación con la foto de la banda vacía (presencia de caja) a clasificar_color.py.
- [ ] Ajustar V_NEGRO_MAX, V_BLANCO_MIN y la ROI con las fotos reales. Medir aciertos y falsos "no seguro".
- [ ] Probar el clasificador en vivo con --camara 0 --mostrar.
- [ ] Conectar y probar las otras cámaras (brazo, cinta x2). Puertos USB distintos, 640x480 MJPG.
- [ ] Detección de personas por software (solo aviso).

## 2. Puente PC-PLC (comunicación sin PROFINET)
- [ ] Diseñar el bloque de datos (no optimizado) con las 10 señales: PLC_CajaEnLectura, PLC_ModoCiclico, PLC_ResultadoRecibido, PLC_Emergencia, RB_Listo, RB_ResNegro, RB_ResBlanco, RB_ResNoSeguro, RB_RetiroCompleto, RB_FueraDeZona.
- [ ] Escribir el programa Python (Snap7) y probarlo contra el servidor Snap7 simulado, sin el PLC real. Respetar el handshake y los fallos del enunciado (sec. 5).

## 3. Programa del PLC (offline)
- [ ] Revisar FB_Secuencia.scl / FB_ABB_Sim.scl / DB_Ajustes.scl de Rob_aut y adaptarlos a válvulas BIESTABLES (pulsos de avance y retroceso, posición inicial segura, comportamiento tras emergencia).
- [ ] Preparar la tabla de variables con las direcciones como "hipótesis" hasta verificarlas.
- [ ] Importar en TIA y compilar (en el Windows con TIA, sin descargar al PLC) y probar en PLCSIM.

## 4. Documentación y entregables
- [ ] GRAFCET completo: ramas negro, blanco, no seguro, modo cíclico, emergencia y falla de comunicación (entregable 3, 15 pts).
- [ ] Esqueleto del informe: carátula y los 9 entregables en orden. Sin informes de solo fotos o capturas.
- [ ] Tablas de E/S (8.1 y 8.2) y registro_es.csv listos para rellenar.
- [ ] Protocolo de pruebas con caso, resultado esperado, observado y conformidad.
- [ ] Diseño del HMI: maqueta SVG de Rob_aut y lista de variables (sinóptico, estados, modo normal/cíclico, ajustes de temporizadores, alarmas).
- [ ] Tabla de componentes con fotos.

## 5. Trabajo físico permitido (con el tablero DESENERGIZADO)
- [ ] Seguir los cables de cada sensor y actuador hasta el borne del PLC; fotos del rótulo y la bornera. Continuidad con multímetro solo si el docente lo permite.
- [ ] Fotos de la isla de válvulas (modelo, número de bobinas), de los relés de interfaz y de los racores de cada cilindro.
- [ ] Probar la red: ./red_mesa.sh test (ping a PLC y robot, solo lectura).

## 5b. Robot: actualizar cuentarrevoluciones (decisión del grupo)
- [ ] Leer 04_robot_abb/actualizar_cuentarrevoluciones.md y contrastarlo con el manual del IRB 120.
- [ ] Hacerlo entre dos personas, zona libre, modo manual reducido y jog por eje. Repetirlo en CADA sesión (sin batería se pierden al apagar).
- [ ] Anotar en la bitácora quién, cuándo y qué ejes.

## 6. Orden y seguridad de los datos
- [ ] Mantener la bitácora (07_bitacora) y las copias en 08_respaldos.
- [ ] Mover el proyecto a una carpeta propia: la actual es temporal.
- [ ] Contraseña de Ubuntu: recuperarla o cambiarla por modo de recuperación (decisión de la persona usuaria).

## 7. Añadido al cierre del día (2026-12-03)
- [ ] Gemelo virtual: medir la mesa (09_gemelo_virtual/MEDIDAS_A_TOMAR.md), rellenar mesa_gemelo_plantilla.json y construir el visor 3D con la secuencia del PLC.
- [ ] Segunda cámara (cenital + frontal) y script de captura dual.
- [ ] Confirmar la meta de visión (0 invertidos, no seguro <= 10 %, < 1 s) y el destino de la caja negra.
- [ ] Averiguar qué DO de la placa DSQC 652 maneja la pinza y si es neumática.
- [ ] Actualizar los cuentarrevoluciones (con 2 personas, manual reducido) y dejar el controlador encendido (con permiso).
- [ ] Contraseña de Ubuntu por modo de recuperación (decisión de la persona usuaria).
