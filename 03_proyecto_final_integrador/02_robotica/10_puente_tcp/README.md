# Enlace TCP PLC <-> PC (reemplaza a PROFINET con el robot)

Estado: lado PC y PLC simulado PROBADOS (10 pruebas automáticas OK, 2026-12-09). El lado PLC real (SCL) es un BORRADOR SIN COMPILAR: ver FB_Comm_PC_borrador.scl.

## Por qué TCP y no Snap7/PUT-GET
- El PLC (cliente, TCON activo) inicia y reconecta solo; no hace falta activar PUT/GET ni abrir la protección de la CPU.
- El handshake queda dentro del programa del PLC, como pide el enunciado (sec. 5), con las mismas 10 señales.
- La guía de laboratorio 04 ya apunta a TCON/TSEND/TRCV.

## Protocolo (trama de 4 bytes, cada lado cada 100 ms)
`[0x5A, seq, bits, chk]` con `chk = 0x5A ^ seq ^ bits`. Se envía siempre (latido). Sin trama válida en 500 ms = enlace perdido.
- PLC -> PC, bits: 0 CajaEnLectura, 1 ModoCiclico, 2 ResultadoRecibido, 3 Emergencia.
- PC -> PLC, bits: 0 Listo, 1 ResNegro, 2 ResBlanco, 3 ResNoSeguro, 4 RetiroCompleto, 5 FueraDeZona.
Puerto sugerido 2000 (PC = servidor, PLC = cliente). Red medida el 2026-12-09: PLC 192.168.125.30, robot 192.168.125.1, laptop Ubuntu 192.168.125.50 (todos en 192.168.125.0/24). El PLC cliente se conecta a 192.168.125.50:2000.

## Archivos
- protocolo.py: empaquetado, checksum y decodificador de flujo (descarta basura).
- servidor_pc.py: lado PC (hace de robot; aquí el resultado es simulado, luego lo dará la visión llamando a `clasificar()`).
- cliente_plc_sim.py: PLC simulado para pruebas. test_puente.py: pruebas.
- GUIA_WINDOWS_TIA_ENLACE_TCP.md: guía paso a paso para Windows y TIA, con el código del bloque (sin compilar). FB_Comm_PC_borrador.scl es el borrador antiguo.

## Uso
```
python3 servidor_pc.py --host 192.168.125.50 --puerto 2000 --resultado sec          # negro|blanco|nosafe|sec|rand|dos
python3 servidor_pc.py --puerto 2000 --no-responde             # el PLC debe disparar T_Robot
python3 -m unittest -v test_puente                             # pruebas (no usar python -I)
```

## Casos del protocolo de la guía que cubre (en simulación)
| Caso | Prueba | Qué comprueba |
|---|---|---|
| P02 negra | test_p02 | resultado negro y RB_RetiroCompleto |
| P03 blanca | test_p03 | no hay retiro, robot fuera de zona |
| P04 no segura repetida | test_p04 | no segura x2 y luego blanca |
| P05 cíclico | test_p05 | negra en cíclico: el robot NO retira |
| P07 robot no responde | test_p07 | el PLC agota T_Robot |
| P09 pérdida de Ethernet | test_p09 | el PLC detecta enlace perdido |
| P10 pérdida de RB_Listo | test_p10 | sin latido del PLC cae RB_Listo y vuelve |
| P11 resultados simultáneos | test_p11 | dos bits = no segura |
| P12 emergencia | test_p12 | se aborta la lectura y se limpian resultados |
Esto prueba la LÓGICA del lado PC. No prueba el PLC real ni la red: eso es de la mesa.

## Límites (honestos)
- El PLC aquí es un simulador escrito por nosotros; el comportamiento del PLC real puede diferir.
- No hay cifrado ni autenticación: red del laboratorio, de confianza.
- Sin tramas en 500 ms el PC pone Listo=0 y se queda quieto: no es una parada de seguridad.
- La visión aún no está enchufada: `clasificar()` devuelve el resultado simulado.
- El retiro de la caja negra está simulado con un retardo; no mueve el robot.
