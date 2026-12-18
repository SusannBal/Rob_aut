# Mapa de entradas y salidas según la guía de laboratorio 04 (2026-12-09)

Fuente: hallazgos de una visita anterior que cita la guía. NO verificados por nosotros; confirmar en la mesa con el docente (Fases A y B de la guía).

## Entradas (PLC en STOP, solo lectura)
| Dirección | Dispositivo | Origen del dato | Estado |
|---|---|---|---|
| %I0.0 | P1 | guía: "ok" | por reconfirmar |
| %I0.1 | P2 | guía: "ok" | por reconfirmar |
| %I0.2 | P3 | guía: "ok" | por reconfirmar |
| %I0.3 | P4 | guía: "ok" | por reconfirmar |
| %I0.4 | P5 | guía: "ok" | por reconfirmar |
| %I0.5 | P6 | guía: "ok" | por reconfirmar |
| %I0.6 | MARCHA (NA) | guía; el enunciado decía emergencia | contradice el PDF: tabla I7_Marcha = %I0.6 |
| %I0.7 | EMERGENCIA (seta, NC) | guía; el enunciado decía marcha | contradice el PDF: tabla I8_Emergencia = %I0.7 |

## Salidas (forzando una a la vez, con el docente, manos y cajas fuera)
| Dirección | Función observada | Nombre en el programa actual | Acción |
|---|---|---|---|
| %Q0.0 | Motor cinta 1 (MA) | Q1_MA | ok |
| %Q0.1 | por confirmar (la tabla de campo dice cinta 3, MC; vibra sin arrancar) | Q2_MB | posible cruce MB/MC |
| %Q0.2 | por confirmar (la tabla de campo dice cinta 2, MB; avanza a saltos) | Q3_MC | posible cruce MB/MC |
| %Q0.3 | cilindro que pasa cinta 1 -> 2 = CX | Q4_CW | cambiar a CX |
| %Q0.4 | cilindro CZ (cinta 3 -> 2) | Q5_CZ | ok |
| %Q0.5 | cilindro que pasa cinta 2 -> 3 = CW | Q6_CX | cambiar a CW |
Cambio propuesto en la tabla de variables (solo direcciones, no nombres): Q4_CW -> %Q0.5 y Q6_CX -> %Q0.3. Si se confirma el cruce de motores: Q2_MB -> %Q0.2 y Q3_MC -> %Q0.1.

## Fallas de hardware (avisar al docente)
- Cinta 3: vibra sin arrancar (parece faltar una fase).
- Cinta 2: avanza a saltos.
Efectos: el posicionamiento por tiempo no es repetible, la caja puede no avanzar en la rama B/C, y las cámaras ven desenfoque.

## Para decidir con esta prueba
- Si, al soltar el forzado, el cilindro retrocede solo (monoestable) o se queda extendido (biestable con una bobina). Es lo que resuelve la duda de las válvulas.
- Si la IP real del PLC es 192.168.1.33 (nuestra medición) o 192.168.125.30 (la guía).
