# Preguntas para el docente (2026-12-03)

Estado actual: PC conectado al PLC (192.168.1.33) y al robot (192.168.125.1, RWS responde). Robot en guardstop, modo MANR, RAPID stopped. Nada se movió.

## Robot
1. ¿Por qué está en guardstop (puerta, dispositivo de habilitación, parada externa)? ¿Cuándo se puede pasar a Auto y motores ON?
2. ¿El IRC5 tiene la opción PROFINET Device (888-2 o 888-3)? Se ve en FlexPendant > Información del sistema.
3. ¿Qué puerto del IRC5 va a la red PROFINET del PLC (LAN3/X5)? ¿Ya hay un IO-Device configurado?
4. ¿Se puede usar RWS (puerto SERVICE) para pruebas, y con qué límites (5 % de velocidad)?

## Visión
5. ¿Se permite montar una cámara sobre la posición de lectura (frente a CW)?
6. ¿El resultado de color lo entrega el robot por PROFINET o puede escribirlo la PC al PLC (Snap7)?
7. ¿Qué pasa con la caja negra en modo cíclico?

## PLC / mesa
8. ¿Qué entrada I0.x corresponde a cada sensor P1..P6, y están intercambiadas I0.6/I0.7 y Q0.3/Q0.5?
9. ¿Podemos forzar salidas desde TIA para verificar cilindros y cintas (con aire cortado)?
10. ¿Dónde está el HMI y qué modelo es (KTP400 Basic o WinCC en simulación)? No aparece en 192.168.1.0/24.
11. ¿Podemos activar PUT/GET en el S7-1200 para leerlo con Snap7 desde Ubuntu?
