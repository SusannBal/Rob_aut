# Preguntas de automatización (PLC, mesa, HMI)

Fuente: enunciado IMT-343 (secciones 5, 7, 8, 9) y PLAN_LABORATORIO.md del repo SusannBal/Rob_aut.

## Entradas y salidas (enunciado sec. 8 y entregable 2)
1. ¿Qué sensor P1..P6 va en cada entrada I0.0..I0.5? (el enunciado dice que NO está confirmado)
2. ¿I0.6 es la emergencia NC y I0.7 la marcha NA? El informe de visita los da intercambiados.
3. ¿Q0.0..Q0.5 = MA, MB, MC, CW, CZ, CX? Q0.3 y Q0.5 (CW/CX) pueden estar cruzados según la foto.
4. ¿Las electroválvulas son monoestables (el cilindro retrocede al desenergizarse)? ¿Cuántas bobinas tiene cada una?
5. ¿Confirmas que no hay finales de carrera de los cilindros conectados al PLC?

## Secuencia y casos no definidos
6. ¿Qué hace el PLC con una caja NEGRA en modo cíclico? (no lo dice el enunciado; el código asume ruta blanca)
7. ¿Cómo se reinicia el intercambio con el robot tras una emergencia o pérdida de enlace?
8. ¿A dónde deja el robot las cajas negras que retira?
9. ¿Los tiempos (T_Lectura, T_CZ, T_Fin, empujes) se ajustan en mesa y se dejan editables en el HMI?

## Seguridad
10. ¿Qué corte cableado exige la emergencia: corte de bobinas, relé de seguridad? (sec. 7.1)
11. ¿Una cámara que detecte personas en la zona del robot cuenta como función de seguridad o solo como aviso? (no sustituye emergencia cableada)
12. ¿Quién autoriza y supervisa las pruebas con tensión y con el robot? (sec. 7.3)

## PLC / comunicaciones
13. ¿PUT/GET se puede habilitar en el S7-1200 (192.168.1.33) para leerlo con Snap7 desde Ubuntu?
14. ¿Qué IP y nombre PROFINET llevará el robot? ¿Qué GSDML y qué puerto del IRC5?
15. ¿El HMI es el panel KTP400 real o WinCC en simulación? (no aparece en 192.168.1.0/24)
16. ¿Se acepta que la visión entregue el resultado al PLC (negro/blanco/no seguro) en vez del robot?

## Entrega
17. ¿Fecha de demostración y de entrega del informe?
