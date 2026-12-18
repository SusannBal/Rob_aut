# Estado del proyecto y conexiones (corte: 2026-12-03)

Proyecto: clasificación de cajas por color con recirculación y robot ABB (IMT-343, UCB Tarija).
Repos fuente: SusannBal/Rob_aut (automatización) y FlorenciaFrigerio/pfi-vevas-irb120 (robot). Clonados en /home/huesero/proyecto_cajas_repos/Rob_aut (el robot está en el submódulo robotica/).

## Conexiones verificadas (la laptop tiene DOS cables)
| Equipo | IP | Por dónde | Estado |
|---|---|---|---|
| PLC S7-1200 CPU 1212C (6ES7 212-1BE40-0XB0, FW V4.6.0) | 192.168.1.33 | eno2 (192.168.1.50/24, perfil plc-eno2) cable al switch | ping OK, CPU en RUN |
| Robot ABB IRB 120-3/0.6, IRC5 Compact | 192.168.125.1 | adaptador USB enxec9a0c1aedb4 (192.168.125.10/24, perfil robot-usb) en puerto SERVICE | ping OK, RWS puerto 80 OK |
| HMI | no encontrado | no responde en 192.168.1.0/24 | pendiente |
| Cámara USB Microdia 0c45:636b | /dev/video0 | USB | captura OK 640x480 |

Scripts de respaldo: 08_respaldos/red_mesa.sh (Ubuntu: setup | up | test | status) y red_mesa_windows.bat (sin probar).

## Hallazgos clave
1. El robot NO tiene la opción PROFINET (888-2/888-3). Tiene: 616-1 PC Interface, 689-1 EGM, 709-1 DeviceNet, 617-1 FlexPendant Interface, 623-1 Multitasking, 614-1 FTP/SFTP. El enunciado (sec. 5) pide PROFINET.
2. Robot con problemas: batería de la tarjeta de medida perdida (38200), ejes 2 y 3 no sincronizados (50057), cuentarrevoluciones sin actualizar (20032), servicio vencido (10106, 3241 días). Está en guardstop, modo MANR, RAPID stopped. NO MOVER hasta que lo resuelva el docente/técnico.
3. Snap7 conecta al PLC pero la lectura de E/S falla: probablemente PUT/GET desactivado (no confirmado). No se escribió nada.
4. Las válvulas son BIESTABLES (dato del grupo). 3 cilindros x 2 bobinas = 6 salidas; la CPU solo tiene 6 y 3 son de las cintas. Sin resolver.
5. La banda es clara (v_medio ~176-181/255): se confunde con una caja blanca si se clasifica solo por brillo. Hace falta comparar con la foto de la banda vacía.
6. Ningún repo implementa visión ni la lectura de color: lo aportamos nosotros.

## Visión (05_vision)
- clasificar_color.py: NEGRO/BLANCO/NO_SEGURO (ante duda, NO_SEGURO). Autoprueba sintética OK; umbrales por calibrar con fotos reales.
- capturar.py: fotos etiquetadas a capturas/. Hechas: prueba_cam0.jpg y vacia_00..04. Faltan negra y blanca.
- probar_plc.py: prueba Snap7 solo lectura. Entorno en .venv (python-snap7 3.7.0, OpenCV 4.6).
- Plan de cámaras: una en el brazo, dos en la cinta, una de detección de personas (aviso por software, no sustituye la emergencia). Hoy solo hay una conectada.

## Pendiente de usuario
- Contraseña de Ubuntu: no se cambió (la que se usaba falló en sudo). Vía: modo recuperación de Ubuntu. Hacerlo la persona usuaria.

## Documentos relacionados
- 02_repos_notas/: resumen de cada repo. 07_bitacora/2026-12-03_red_plc.md: bitácora cronológica.
- 07_bitacora/PENDIENTES_DOCENTE.md y PENDIENTES_NOSOTROS.md. 03_plc_tia/preguntas_automatizacion.md y valvulas_cilindros.md. 07_bitacora/preguntas_docente.md.
