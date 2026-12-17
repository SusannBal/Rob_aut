# Resumen de la clase del 4 de diciembre de 2026

Sacado del audio con transcripción automática (modelo pequeño, puede tener errores). Transcripción completa en `transcripcion.txt`. Lo marcado con (?) no quedó claro.

## Fechas
- **Entregables al LMS: 15 de diciembre, 23:59.** Dice que ya está modificada en el LMS.
- **Fecha de la defensa: no se dice en el audio.** Preguntar al docente o ver el LMS.
- La nota de la Parte 1 se califica sobre lo que está en el LMS. Si en la defensa corre otro programa, igual califica el entregado.

## Equipo fijo para todos los grupos
- **PLC:** Siemens CPU 1212C AC/DC/Relé, **firmware V4.6**.
- **HMI:** KTP400 Basic, **6AV2 123-2DB03-0AX0, versión 17.0.0.0**. TIA Portal V20 o V21 debe estar **parchado** para cargar en este HMI (el docente pasó un enlace con el instructivo).
- Si el firmware o la imagen del HMI es distinta, la carga demora y da problemas.

## Red (todo por cable, sin Wi-Fi ni router)
| Equipo | IP |
| --- | --- |
| Robot (la PC Ubuntu que lo controla) | 192.168.125.1 |
| PLC | 192.168.125.30 |
| HMI | 192.168.125.67 |

- Las computadoras de cada grupo **no deben usar esas IP** para no pisarlas (poner otras de 192.168.125.x).
- Llevar **dos computadoras**: una con Ubuntu y la comunicación con el robot, y otra con el proyecto de TIA Portal abierto y conectado para ver el programa en línea y hacer las tareas en vivo.

## Comunicación PLC–robot
- El protocolo lo elige el grupo. El docente mencionó el bloque **TSEND_C** (envío por Ethernet): se le pone la IP y el puerto de destino, y el puerto tiene que estar abierto del lado receptor.

## Defensa
- 60 minutos máximo. **Hay 8 minutos desde que entra el grupo para conectar y cargar** (?). Llegar con todo listo.
- Mesa: 5 casos de 4 pasos en 20 minutos (negra, blanca, no segura, cíclico, emergencia).
- Individual: pregunta de su área, tarea en vivo, pregunta cruzada. Son **cosas simples**. Ejemplos del docente: mostrar en qué parte del programa se controla el encendido de los motores, cómo ver las direcciones IP de los equipos, dónde está la parada de emergencia.
- Nadie puede ayudar al compañero en la defensa individual.
