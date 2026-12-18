# Estado al 2026-12-10: proyecto TIA con enlace TCP y guía en paralelo

Archivos recibidos (copia en 10_puente_tcp/recibido_2026-12-10/): "Cambios TIA y configuracion de red.md", "Enlace_TCP_PC.scl", "Guia laboratorio paralelo Ubuntu y Windows.md".

## Lo que hizo el lado Windows (según su documento)
- Proyecto Clasificacion_Cajas_TCP (copia recuperada). Compila con 0 errores y 42 advertencias (5 sin revisar). NADA descargado al PLC real; el enlace no se ha probado contra la laptop.
- Bloques nuevos: FB_Comm_PC (cliente TCP: TCON, TSEND, TRCV, TDISCON), DB_Comm_PC (instancia) y FC_Enlace_PC, llamado al inicio de la red 3 de OB1. Las señales viven en DB_Robot [DB3].
- Ajustes de SCL: seq pasó a USInt con USINT_TO_BYTE, comparaciones de bytes con <> B#16#0.
- HW_ID = "Local~PROFINET_interface_1" (constante 64, verificada). IP del PLC 192.168.125.30.
- Prueba en PLCSIM parcial: la emergencia quedó enclavada en la etapa 98 y no se probaron los escenarios S2 a S13.

## Compatibilidad con el lado Ubuntu (revisada)
Coinciden: trama [0x5A, seq, bits, chk], mapas de bits PLC->PC y PC->PLC, puerto 2000, PLC = cliente activo, PC = servidor en 192.168.125.50, latido 100 ms, vigilante 500 ms, 3 tramas malas = reconectar. No se probó contra el PLC real.

## Cambios de este lado hoy
- servidor_pc.py: ahora solo mantiene UNA conexión activa (la nueva reemplaza a la vieja). Había un fallo real: si el PLC se reiniciaba o se desconectaba el cable sin cerrar el socket, la conexión vieja seguía bajando RB_Listo y mezclándose con la nueva. Nueva prueba test_reconexion_con_conexion_vieja_colgada (falló antes, pasa ahora). 11 de 11 pruebas OK, tres corridas.
- servidor_pc.py imprime los cambios de señales en los dos sentidos ("PLC -> PC", "PC -> PLC") para anotar en el laboratorio.

## Riesgos y pendientes antes de descargar al PLC real
1. I7_Marcha (%I0.6) e I8_Emergencia (%I0.7): comentarios cruzados en TIA. Verificar físicamente cuál es cuál ANTES de pasar a RUN. El programa trata %I0.7 como emergencia NC. Un cableado distinto del esperado invalida la lógica de emergencia. Recordar: la entrada del PLC no sustituye al corte cableado de la seta (pregunta abierta al docente).
2. PLCSIM: resolver el enclavamiento de la emergencia en la etapa 98 (¿diseño o error?) y probar S2 a S13 ANTES de descargar. PLCSIM es el lugar seguro para eso.
3. Direcciones de salidas: el documento dice que no se tocó nada más. Confirmar si ya se corrigió el cruce CW/CX (%Q0.3/%Q0.5) y la duda MB/MC (%Q0.1/%Q0.2) de la guía de laboratorio 04. Si no, la secuencia moverá actuadores equivocados.
4. Revisar las 42 advertencias (5 sin mirar).
5. Backup del PLC real (Upload device as new station + Archive) antes de descargar. Descarga con el docente y la mesa despejada; no pulsar "Start all" hasta confirmar.
6. Cortafuegos de la laptop: /etc/default/ufw tiene DEFAULT_INPUT_POLICY="DROP" pero /etc/ufw/ufw.conf dice ENABLED=no, así que probablemente NO está filtrando (no se puede confirmar sin root). La regla `sudo ufw allow ...` pide contraseña y la contraseña de la cuenta sigue sin resolverse. Si el PLC no conecta, plan B: invertir roles (PC cliente, PLC servidor pasivo con ActiveEstablished := FALSE y LocalPort := 2000) para no depender de reglas de entrada.
7. En la guía en paralelo, "mensaje de prueba" no existe como tal: el protocolo es de latido cíclico. Se prueba mirando las líneas "PLC -> PC" / "PC -> PLC" del servidor y la watch table.
8. Confirmar con el docente que el enlace TCP es válido (el IRC5 no tiene PROFINET) y la combinación SCL/Ladder (ya la permite).

## Estado de la laptop (2026-12-10)
eno2 sin cable (carrier 0), perfil plc-eno2 activo con 192.168.1.50 y 192.168.125.50. sudo sigue pidiendo contraseña.

## 2026-12-10 17:10 · El enlace TCP quedó funcionando (verificado desde Ubuntu)
- Síntoma inicial: conexión TCP establecida pero el PLC mandaba casi nada (68 bytes = 17 tramas en 9 min) mientras la laptop mandaba ~10 tramas/s. `Listo` parpadeaba en el servidor (correcto: sin tramas del PLC en 500 ms lo baja).
- Diagnóstico con la tabla de observación de TIA: TRCV bien (rxBuf válido, fallosChk 0, tRx ciclando), vigilante sin disparar; el fallo estaba en el envío (TSEND).
- Arreglos hechos en el lado Windows: contadores y estados de error (cTCONok/err, cTx/cTxErr, cRx/cRxErr, cDis/cDisErr, stTCON/stTSEND/stTRCV/stTDISCON), REQ retenido en TCON y TSEND, y envío disparado al recibir cada trama del servidor (con temporizador de respaldo más lento). Con solo retener REQ el PLC mandaba una trama cada ~20 s: la causa de que el temporizador de 100 ms casi no disparara NO se entendió.
- La primera descarga dejó TCON trabado con 16#80A3; se resolvió con STOP -> RUN y el ajuste posterior.
- Medición en Ubuntu (17:09:49 a 17:10:14, conexión 192.168.125.30:65148 desde las 17:03:38): bytes_received +172 a +180 cada 5 s = ~35 B/s = ~8,8 tramas/s; lastrcv 11 a 135 ms; `Listo` fijo desde las 17:07:35, sin parpadeo. cTx sube ~9/s, errores en 0.
- Pendiente: prueba de corte (P07/P09), luego Fase E (I0.6/I0.7, direcciones de salidas) antes de mover nada. Archivos recibidos: (la versión final .scl está en la PC con Windows; aquí solo hay la vieja de las 16:12 en 10_puente_tcp/recibido_2026-12-10/version_vieja_16h12_NO_es_la_final/).
