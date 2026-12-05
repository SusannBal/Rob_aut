# Cómo ir haciendo el proyecto · Robótica + Automatización

Proyecto final: la mesa INDAEN clasifica cajas con un PLC Siemens S7-1200 y un robot ABB IRB 120. Automatización programa el PLC y el HMI. Robótica prepara el ABB. Al final se unen por PROFINET.

**Lo que tienes que hacer tú, en orden y con casillas: [TUS_PASOS.md](TUS_PASOS.md).**

## Para aprender desde cero (empieza por aquí)

| Orden | Guía | Para qué |
| --- | --- | --- |
| 1 | [Curso de Ladder desde cero](aprender/01_curso_ladder_desde_cero.md) | Lecciones L0 a L8 en PLCSIM |
| 2 | [Programa por bloques en Ladder](aprender/02_programa_por_bloques_ladder.md) | Qué bloques crear y qué lleva cada segmento |
| 3 | [Comunicación PLC–PC Ubuntu](aprender/03_comunicacion_plc_pc.md) | Ethernet, handshake y simulador en Python |
| 4 | [Informe y defensa](aprender/04_informe_y_defensa.md) | Informe, preguntas probables y checklist del día |

## Guías generales

| Guía | Quién | Para qué |
| --- | --- | --- |
| [Automatización por fases](02_guia_automatizacion.md) | Automatización | Croquis, GRAFCET, mapa de E/S, TIA Portal, HMI, pruebas, informe. |
| [Robótica paso a paso](01_guia_robotica.md) | Robótica | VEVAS en simulación, clasificación y retiro del ABB, pruebas con el IRC5. |
| [Unión PLC ↔ ABB](03_guia_union.md) | Ambos | Tabla de señales, ABB simulado, prueba no seguro → blanco, enlace Ethernet con la PC Ubuntu, prueba en mesa. |

## Orden de trabajo

1. **Esta semana, cada frente por su lado.**
   - Automatización: fases F1 a F4 de su guía. Empieza por [Empieza aquí](../../automatizacion/proyecto_final/guia_02_primer_ensayo.md).
   - Robótica: pasos 1 a 3 de su guía. Arranca VEVAS en simulación y define cómo responde el ABB.
2. **Acordar las señales.** Ambos equipos llenan juntos la tabla de las 10 señales PLC↔ABB (hito H1 de la guía de unión).
3. **Simular el enlace.** Un ABB simulado responde al PLC simulado. Meta: una caja con «no seguro» y luego «blanco», con dos solicitudes y dos acuses (H2 y H3).
4. **Laboratorio.** Completar el mapa físico de E/S con el docente (F2), después el enlace Ethernet con la PC Ubuntu (H4).
5. **Prueba en la mesa con el docente** y cierre: los 6 casos obligatorios, HMI, informe PDF y video (H5, F7, F8).

## Trabajar con Git

```powershell
git clone --recurse-submodules https://github.com/SusannBal/Rob_aut.git
```

- Si ya lo clonaste sin submódulos: `git submodule update --init`.
- Automatización trabaja en este repo. Robótica trabaja en su repo (`robotica/`) y el repo común fija la revisión que se usa.
- Guarda cada evidencia (capturas, trazas, CSV) junto al caso del protocolo de pruebas que acredita.

## Pendientes con el docente

- Sensor de color o cámara, pinza y destino de la caja negra.
- Protocolo y puerto de la comunicación PLC–PC Ubuntu (libre; el docente mencionó TSEND_C).
- Qué ocurre con una caja negra en modo cíclico y cómo se reinicia el intercambio tras una emergencia.
