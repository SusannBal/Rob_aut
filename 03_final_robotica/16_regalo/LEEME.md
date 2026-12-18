# Secuencia regalo · solo brazo (sin cámara ni PLC)

Enseñada y probada en el robot real el 17-dic-2026 (00:00–00:45): recoger, alzar, volver y dejar.

## Cómo se usa
Desde el lanzador: **Secuencia → Regalo (solo brazo)**, elegir el modo (Brazo real / Prueba en seco / Solo simulado) y la velocidad, **Iniciar**. Se abre el panel (puerto de la interfaz, 9200 por defecto).

A mano: `python3 regalo_web.py --sim 9200` (simulado) · `python3 regalo_web.py --puerto 9200` (en seco) · `python3 regalo_web.py --puerto 9200 --real --velocidad 10`.
Por terminal, sin panel: `11_robot_integracion/ir_a_regalo.py` (`--real`, `--volver`, `--dejar`).

## Pasos (ruta en `11_robot_integracion/ruta_regalo.json`)
| # | Paso | Desde | Cómo |
|---|---|---|---|
| 1 | Ir al regalo | pose_inicial_regalo [0,0,0,0,0,0], pinza abierta | juntas hasta 5 cm antes (sobre el eje de la pinza), últimos 5 cm en recta |
| 2 | Cerrar pinza | pose del regalo | DO7 = 1 |
| 3 | Alzar | pose del regalo | 5 cm hacia donde apunta la pinza, misma altura |
| 4 | Volver | alzado | sube J3 a 0 con J5 sincronizado (la pinza no se inclina) y gira todo a [0,0,0,0,0,0] |
| 5 | Dejar | pose_inicial_regalo | J2 atrás + J3 baja → gira J1 a 108,9° → extiende; **J5 sincronizado: pinza horizontal todo el camino** |
| 6 | Abrir pinza | pose de dejado | DO7 = 0 |
| 7 | Volver | dejado | la misma ruta del dejado al revés |

El panel propone el **siguiente paso** según dónde está el brazo y la pinza, y apaga los que no se pueden hacer (con el motivo). Tras un PARAR a mitad de camino, **Volver** reconoce el punto de cualquier tramo y sigue desde ahí.

## Seguridad
Real: GO de hoy + evidencia C02, confirmación en pantalla en cada paso, PARAR (o Esc) detiene entre órdenes (la orden en curso termina). La seta cableada sigue siendo la parada de seguridad. J1 gira hasta 109° hacia la izquierda de la mesa; al volver desde el alzado la punta sale ~16 cm hacia afuera. Al retraerse con la pinza horizontal J5 pasa cerca de 0° (singularidad de muñeca): en movimiento articular no es un problema.
