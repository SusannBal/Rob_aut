# Guía paso a paso: robótica + automatización + visión artificial

Fecha de redacción: 2026-12-03. Basada en el PDF, Rob_aut y pfi-vevas-irb120 (ver 02_repos_notas).

## Arquitectura propuesta
```
 Cámara USB cenital --> PC Ubuntu (OpenCV: negro/blanco/no seguro)
                              |  (a) RWS/HTTP -> IRC5 (192.168.125.1, SERVICE)   [mover/retirar]
                              |  (b) opción recomendada: el resultado va al PLC
 PLC S7-1200 <==PROFINET==> IRC5 (IO-Device)   señales RB_ResNegro/Blanco/NoSeguro...
 PLC <== E/S cableadas ==> mesa (3 cintas, 3 cilindros, 6 sensores)
```
Decisión de diseño: el PLC sigue siendo el que manda la secuencia y el contrato PROFINET del docente NO se cambia. La visión sustituye/alimenta la "lectura de color". Dos formas:
- A (más simple): la PC con visión entrega el resultado al programa RAPID del robot (vía RWS, como hace VEVAS con vvPcTarget) y el robot lo pone en RB_Res*. Requiere opción PROFINET Device en el IRC5.
- B: la PC escribe el resultado al PLC con Snap7 (S7-1200 permite acceso PUT/GET si se habilita) y el PLC lo usa como "resultado". Evita depender del robot para la lectura. Preguntar al docente cuál se acepta.

## Fase 0 – Antes de tocar nada (hoy)
1. Preguntar al docente: ¿IRC5 tiene opción PROFINET Device (888-2/888-3)? ¿se permite cámara? ¿destino de la caja negra en modo cíclico? ¿PROFINET o puede ser A/B arriba?
2. Fijar horarios de laboratorio: toda prueba con tensión/robot es con docente.
3. Cada sesión: copiar a `08_respaldos/AAAA-MM-DD/` y anotar en `07_bitacora/`.

## Fase 1 – Entorno (sin hardware)
1. `git clone --recurse-submodules https://github.com/SusannBal/Rob_aut.git` en 02_repos_notas.
2. Ubuntu: `sudo apt install python3-venv python3-opencv`; `python3 -m venv .venv`; `pip install numpy opencv-python python-snap7`.
3. Correr simulación VEVAS: `python vevas.py --modo sim --puerto 9012 --abrir` y los tests.
4. TIA Portal solo corre en Windows: usar un Windows (VM con red en modo puente o PC del lab). Importar los .scl de Rob_aut y probar en PLCSIM (primer ensayo: no seguro -> blanco). El código no está compilado/probado: esperar errores.

## Fase 2 – Visión artificial en simulación
1. Tomar fotos de cajas negras/blancas sobre la cinta 2 en posición de lectura (frente a CW), con distintas luces.
2. Script OpenCV: ROI fija -> escala de grises/HSV -> media de V (brillo) -> umbrales negro/blanco; zona intermedia o reflejo = NO SEGURO. Regla: si hay duda, no seguro (recircula).
3. Salida única: NEGRO / BLANCO / NO_SEGURO (un solo valor, igual que el handshake).
4. Guardar fotos y umbrales en 05_vision.

## Fase 3 – Conexión física (con docente)
Red única 192.168.0.x o la que defina el docente (anotar):
1. PC Ubuntu -> cable al switch Allen-Bradley (o al puerto SERVICE del IRC5 directamente: 192.168.125.1, PC en 192.168.125.10/24, para RWS).
   `sudo nmcli con mod "Wired connection 1" ipv4.method manual ipv4.addresses 192.168.125.10/24`
2. `ping 192.168.125.1`; luego `python3 herramientas.py conectar_robot --host 192.168.125.1` (solo lectura).
3. PLC: leer IP en TIA (vista de redes); poner la PC en esa subred; `ping <ip_plc>`. Probar Snap7 solo lectura.
4. PROFINET PLC-robot: instalar GSDML del IRC5 en TIA, añadir como IO-Device, nombre + IP en la subred del PLC (NO usar puerto SERVICE), mapear los 10 bits (4 PLC->robot, 6 robot->PLC). En RobotStudio/FlexPendant configurar la señal Device en el robot.
5. El puerto SERVICE (192.168.125.x) y la red PROFINET deben estar en subredes distintas.

## Fase 4 – Mesa y PLC
1. Verificar E/S con multímetro y prueba funcional autorizada; llenar registro_es.csv y las tablas 8.1/8.2 (resolver I0.6/I0.7 y Q0.3/Q0.5).
2. Medir tiempos de cintas y cilindros; ajustar DB_Ajustes.
3. Probar secuencia sin robot (FB_ABB_Sim), luego con robot real.
4. Emergencia NC: verificar antes de todo. Aire cortado antes de tocar cilindros.

## Fase 5 – Integración
1. Cámara montada sobre la posición de lectura; calibrar (cámara fija, solo ROI, no hace falta hand-eye porque no hay que apuntar el brazo).
2. Conectar visión -> resultado (opción A o B).
3. Casos del protocolo_pruebas.csv: negro, blanco, no seguro, modo cíclico, emergencia, falla de comunicación.
4. Primero robot a 5 % de velocidad y con el docente.

## Fase 6 – Entregables
GRAFCET, programa TIA comentado, captura PROFINET, HMI, protocolo de pruebas, video, informe (ver rúbrica en resumen_enunciado.md). Añadir sección de visión.

## Estructura de la carpeta
01_documentacion, 02_repos_notas, 03_plc_tia, 04_robot_abb, 05_vision, 06_hmi, 07_bitacora, 08_respaldos.
