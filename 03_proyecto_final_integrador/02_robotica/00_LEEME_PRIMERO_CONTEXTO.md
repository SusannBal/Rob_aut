# LÉEME PRIMERO: contexto para continuar en otro entorno

Corte del estado: 2026-12-03 (el paquete se armó el 2026-12-07). Todo lo que figura como "verificado" se midió ese día en el laboratorio. VERIFICAR DE NUEVO antes de confiar: las IPs, el estado del robot y las conexiones pueden haber cambiado.

## Cómo usar este paquete
- Si vas a continuar con un asistente de IA (Claude u otro), pásale este archivo primero y luego los que pida. Dile que responda en español, corto, con los comandos en bloques separados.
- Orden de lectura: este archivo -> 07_bitacora/PROXIMA_SESION.md -> 01_documentacion/ESTADO_Y_CONEXIONES.md -> PENDIENTES_DOCENTE.md y PENDIENTES_NOSOTROS.md -> lo demás según el tema (índice al final).

## El proyecto
Asignatura IMT-343 Automatización Industrial, UCB "San Pablo" Tarija (docente Ing. Adrian Sierra). Proyecto final: clasificación de cajas metálicas negra/blanca con recirculación, en una mesa didáctica con PLC Siemens S7-1200 CPU 1212C AC/DC/Relé, 3 cintas (MA, MB, MC), 3 cilindros neumáticos (CW, CZ, CX), 6 sensores (P1..P6), HMI y robot ABB. Enunciado resumido en 01_documentacion/resumen_enunciado.md.
Flujo: caja en cinta 2 -> posición de lectura frente a CW -> color: NEGRO (el robot la retira), BLANCO (sale por cintas 3 y 1, la retira el operador), NO SEGURO (recircula por CZ y se lee de nuevo). Modo cíclico desde el HMI. Una caja a la vez.
Aporte propio del grupo: visión artificial (cámaras USB) que reemplaza la lectura de color del robot.
Repos fuente (públicos): github.com/SusannBal/Rob_aut (PLC SCL, HMI, GRAFCET, plan de laboratorio; contiene como submódulo el repo del robot) y github.com/FlorenciaFrigerio/pfi-vevas-irb120 (robot IRB 120 por RWS, VEVAS Studio, gemelo del brazo). Resúmenes en 02_repos_notas/. Ninguno implementa visión ni la lectura de color.

## Hardware y red (verificado el 2026-12-03)
- Laptop Ubuntu con DOS cables: eno2 (perfil NetworkManager plc-eno2, 192.168.1.50/24) al switch/PLC; adaptador USB enxec9a0c1aedb4 (perfil robot-usb, 192.168.125.10/24) al puerto SERVICE del IRC5. Script: 08_respaldos/red_mesa.sh (setup|up|test|status); equivalente Windows sin probar: red_mesa_windows.bat. TIA Portal solo corre en Windows.
- PLC S7-1200 CPU 1212C (6ES7 212-1BE40-0XB0), FW V4.6.0, IP 192.168.1.33, CPU en RUN. Snap7 (rack 0, slot 1) conecta pero la lectura de E/S falló (class 0x81 code 0x04): probablemente PUT/GET desactivado en la CPU (no confirmado).
- Robot ABB IRB 120-3/0.6 sobre IRC5 Compact, RobotWare 6.12.01.00, IP 192.168.125.1 (puerto SERVICE), RWS en HTTP puerto 80 (herramienta de lectura: robotica/.../02_herramientas/conectar_robot.py --ip 192.168.125.1 --ping). Opciones del controlador: 616-1 PC Interface, 689-1 EGM, 709-1 DeviceNet, 617-1 FlexPendant Interface, 623-1 Multitasking, 614-1 FTP/SFTP/NFS, etc. NO tiene opción PROFINET (888-2/888-3), PROFIBUS ni EtherNet/IP como opción.
- Robot en guardstop, modo manual reducido (MANR), RAPID detenido. Cadenas de seguridad AS/GS/SS y ES2 cerradas; EN1/EN2 en 0 (dispositivo de habilitación suelto), por eso guardstop. Errores: batería de la tarjeta de medida perdida (38200), ejes rob1_2 y rob1_3 no sincronizados (50057), cuentarrevoluciones sin actualizar (20032/10036), servicio vencido (3241 días). NO se movió el brazo ni se escribió nada.
- Placa de E/S del robot DSQC 652 (DeviceNet, dirección 10): DI0-15 y DO0-15, nombres genéricos, todas en 0. Se cree que hay una pinza neumática manejada por el robot (por las mangueras): sin confirmar y sin saber qué DO.
- Cámara USB Microdia 0c45:636b en /dev/video0 (640x480 MJPG funciona). Plan: 2 cámaras (cenital + frontal), una más opcional en el brazo y otra de personas (solo aviso).
- HMI: no apareció en 192.168.1.x. No se sabe si es KTP400 o WinCC en simulación.
- Válvulas BIESTABLES (dato del grupo), cilindros de doble efecto; solo hay 6 salidas a relé y 3 son de las cintas: sin resolver (ver 03_plc_tia/valvulas_cilindros.md).

## Decisiones del grupo
1. PLC-robot: puente PC (Snap7 al PLC + RWS al robot) en vez de PROFINET. Mantener las mismas 10 señales del enunciado (PLC_CajaEnLectura, PLC_ModoCiclico, PLC_ResultadoRecibido, PLC_Emergencia; RB_Listo, RB_ResNegro, RB_ResBlanco, RB_ResNoSeguro, RB_RetiroCompleto, RB_FueraDeZona) y su handshake. Falta informar al docente: la rúbrica da 15 pts a PROFINET.
2. Robot: no habrá técnico ni cambio de batería. Solo actualizar cuentarrevoluciones (04_robot_abb/actualizar_cuentarrevoluciones.md, guía general que hay que contrastar con el manual) y dejar el controlador SIEMPRE ENCENDIDO (pedir permiso; cartel "NO APAGAR").
3. Visión: 2 cámaras con fase de entrenamiento por fotos (01_documentacion/OBJETIVO_VISION.md). Ante la duda, NO_SEGURO (recircula). La meta propuesta (0 negro/blanco invertidos, no seguro <= 10 %, < 1 s) y el destino de la caja negra están SIN CONFIRMAR. El robot retira la negra en pose fija; sin guiado por visión.
4. Gemelo virtual de la mesa: pendiente de medidas (09_gemelo_virtual/MEDIDAS_A_TOMAR.md y mesa_gemelo_plantilla.json), para un visor 3D que junte la mesa con el brazo del repo de Flor.

## Hallazgos técnicos que conviene recordar
- La banda de la cinta 2 es CLARA (brillo medio ~176-181/255): un clasificador solo por brillo confunde banda vacía con caja blanca. Hay que comparar contra la foto de la banda vacía.
- clasificar_color.py (05_vision) pasa su autoprueba sintética; los umbrales NO están calibrados con fotos reales de caja negra/blanca (solo hay fotos de banda vacía).
- El código SCL de Rob_aut no está compilado ni probado y asume válvulas monoestables.
- herramientas.py del repo de Flor es solo un paquete (no ejecuta nada); los scripts reales están en 02_herramientas/ y usan --ip (no --host).
- Discrepancias abiertas en E/S: I0.6/I0.7 (emergencia/marcha) y Q0.3/Q0.5 (CW/CX).

## Reglas de seguridad (del enunciado y del sentido común)
- Pruebas con tensión y con el robot: supervisión obligatoria del docente. Nadie energiza, desconecta ni modifica potencia, protecciones, contactores o alimentación del PLC sin su autorización. Aire cortado antes de tocar cilindros.
- No mover el brazo mientras haya ejes sin sincronizar. Para moverlo desde el PC: archivo GO diario, verificar_c02 y velocidad al 5 % (repo de Flor).
- La cámara de personas es solo aviso: no sustituye la emergencia cableada.
- Cambiar PUT/GET en el PLC implica una descarga y puede detener la CPU: con el docente.

## Pendientes personales (no son del proyecto)
- Contraseña de la cuenta de Ubuntu: la persona usuaria no pudo usarla con sudo; no se cambió. Decisión suya (modo de recuperación de Ubuntu). NO se guardó ninguna contraseña en estos archivos.
- Mover el trabajo a una carpeta permanente (la del asistente era temporal).

## Pasos sugeridos para retomar
1. Verificar red: ./08_respaldos/red_mesa.sh status y test (ping PLC y robot, solo lectura).
2. Puente PC-PLC: bloque de datos no optimizado con las 10 señales + programa Snap7, probado antes contra el servidor Snap7 simulado (python-snap7 incluye snap7.server).
3. Visión: conectar la 2.ª cámara, script de captura dual (no existe aún), fotos negra/blanca/dudosa por sesión, ajustar umbrales.
4. Adaptar el SCL de Rob_aut a válvulas biestables y probar en PLCSIM.
5. GRAFCET, esqueleto del informe, tablas de E/S, protocolo de pruebas, HMI.
6. Medir la mesa y construir el visor 3D.
7. Con el docente: PENDIENTES_DOCENTE.md.

## Entorno técnico usado
Ubuntu (laptop HP 245 G7), Python 3 con venv (python-snap7 3.7.0, OpenCV 4.6, NumPy 1.26). El venv NO va en este paquete: recrear con `python3 -m venv .venv --system-site-packages && .venv/bin/pip install python-snap7`. Clonar: `git clone --recurse-submodules https://github.com/SusannBal/Rob_aut.git`.

## Índice de archivos
- 00_LEEME_PRIMERO_CONTEXTO.md (este archivo), README.md
- 01_documentacion: resumen_enunciado, ESTADO_Y_CONEXIONES, OBJETIVO_VISION, fotos_valvulas/ (2 fotos de cilindros; la isla de válvulas aún no está fotografiada)
- 02_repos_notas: Rob_aut_SusannBal, pfi-vevas-irb120
- 03_plc_tia: preguntas_automatizacion, valvulas_cilindros
- 04_robot_abb: actualizar_cuentarrevoluciones
- 05_vision: clasificar_color.py, capturar.py, probar_plc.py, capturas/ (banda vacía)
- 07_bitacora: 2026-12-03_red_plc (bitácora cronológica), PROXIMA_SESION, PENDIENTES_DOCENTE, PENDIENTES_NOSOTROS, preguntas_docente, GUIA_PASO_A_PASO
- 08_respaldos: red_mesa.sh, red_mesa_windows.bat
- 09_gemelo_virtual: MEDIDAS_A_TOMAR, mesa_gemelo_plantilla.json

## Nota añadida el 2026-12-07
Las cajas van forradas con aluminio para que los sensores las detecten (sin confirmar si es la caja entera o solo una cara). Afecta a la visión: ver 05_vision/PLAN_CAMARAS_Y_ENTRENAMIENTO.md, sección final. Plan de 3 cámaras (A cenital, B frontal, C seguridad en la herramienta) en ese mismo archivo.

## Nota 2026-12-10
Red del lab: PLC 192.168.125.30, robot 192.168.125.1, laptop Ubuntu 192.168.125.50, PC Windows 192.168.125.60. El enlace PLC<->laptop es TCP (PLC cliente, laptop servidor puerto 2000); el proyecto TIA Clasificacion_Cajas_TCP compila pero NO se ha descargado al PLC. Detalle y riesgos en 07_bitacora/2026-12-10_estado_tia_y_guia_paralela.md.
