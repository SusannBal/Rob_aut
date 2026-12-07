# HMI · maqueta del sinóptico

[`sinoptico_maqueta.svg`](sinoptico_maqueta.svg) es un **diseño para copiar en WinCC**, no un archivo de TIA. Muestra la mesa vista desde arriba con las tres cintas, los seis sensores, los tres cilindros, el robot, la caja, los contadores, las alarmas y los botones que pide el enunciado (págs. 8 y 9).

## Pantallas

| Pantalla | Contenido | Variables |
| --- | --- | --- |
| Sinóptico (la maqueta) | Cintas, sensores, cilindros, caja, etapa, modo, estado del ABB, contadores, última lectura | `P1`–`P6`, `MA`–`MC`, `CW`, `CZ`, `CX`, `DB_Secuencia.Etapa`, `.Resultado`, `.CntNegras`, `.CntBlancas`, `.CntRecirc`, `RB_Listo` |
| Ajustes | Los 9 tiempos, con campos de entrada | `DB_Ajustes.T_*` (los tres de posicionamiento van destacados) |
| Alarmas | Emergencia, falla de comunicación, vigilancia vencida, con reconocimiento | `DB_Secuencia.AlarmaEmergencia`, `.AlarmaComunicacion`, `.AlarmaVigilancia` |

## Botones (regla de tus guías: la HMI solo escribe en sus propias memorias)

| Botón | Evento | Variable |
| --- | --- | --- |
| Marcha | Press `SetBit`, Release `ResetBit` | `HMI_Marcha` |
| Modo cíclico | Switch | `HMI_Ciclico` |
| Reconocer alarma | Press `SetBit`, Release `ResetBit` | `HMI_Reconocer` |

## Animaciones

- **Motores:** color verde en marcha y gris detenido (Appearance, Type Range). Rojo solo para falla.
- **Sensores:** relleno según el bit.
- **Cilindros:** el vástago se anima con la orden del PLC, porque no hay finales de carrera. No lo presentes como posición medida.
- **Caja:** posiciones fijas por etapa (guía `Ej01_Transporte_cajas`, sección 8) o movimiento con contador en el PLC.

## Cómo construirla

Sigue `TIA_PORTAL\HMI\guias\00_GENERAL\GUIA_GENERAL_PLC_HMI_DESDE_CERO.md`, Pasos 5 a 10, con `02_PRACTICOS\Ej01_Transporte_cajas` como ejemplo. Si el panel real es el KTP400 Basic, pregunta antes al docente qué funciones admite: es más limitado que WinCC RT Advanced y la resolución es de 480×272.


## Referencias visuales y guía paso a paso

Los PNG/SVG de referencia (modo oscuro y claro, con barra de navegación y botón sol/luna) están en [`referencias/`](referencias/). La guía paso a paso para armarla en TIA Portal está en [`../documentacion/05_GUIA_HMI.md`](../documentacion/05_GUIA_HMI.md).
