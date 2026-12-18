# Requisitos de integración del visor en el HMI

Integrá el visor del gemelo digital en la interfaz de la celda de clasificación. El objetivo es que el usuario pueda seguir en tiempo real el movimiento de cada caja, las actuaciones de la mesa y el trabajo del brazo ABB.

Antes de implementar la integración, leé [LEEME_INTEGRACION.md](LEEME_INTEGRACION.md) y revisá el código incluido en esta carpeta. La guía describe la API JavaScript, el uso de un iframe, la conexión WebSocket y el formato de los mensajes.

## Requisitos

1. **Vista de planta.** Mostrá únicamente la vista cenital de la celda y ocultá los controles de simulación en la interfaz integrada.
2. **Sincronización en tiempo real.** Actualizá el visor con los datos que recibe la interfaz del PLC, del robot y del sistema de visión artificial.
3. **Movimiento de las cajas.** Animá cada caja según los sensores, los motores, los tiempos y las etapas reales del proceso. Conservá su identificador durante todo el recorrido, incluida la recirculación.
4. **Componentes de la mesa.** Representá la activación de los sensores P1 a P6, los motores MA, MB y MC y los cilindros CW, CZ y CX.
5. **Movimiento del ABB IRB 120.** Usá las posiciones articulares reales de J1 a J6 cuando estén disponibles. Si solo se conocen las etapas del robot, identificá el movimiento representado como estimado.
6. **Clasificación.** Representá los tres resultados de visión de acuerdo con el modo activo.
   - **Negra.** En modo normal, el ABB recoge la caja, la traslada y la deja en el recipiente naranja. Mostrá la entrega cuando se confirme la liberación.
   - **Blanca.** CW transfiere la caja a la otra cinta y la caja avanza por MC y MA hasta el final del recorrido.
   - **No segura.** CW transfiere la caja a MC. Tras detectar P3, MC la posiciona frente a CZ. CZ la devuelve a MB para otra lectura. Seguí el resultado que llegue en cada vuelta.
7. **Modos y paradas.** Respetá el modo cíclico, las paradas, las emergencias y las pérdidas de comunicación. Diferenciá el retorno cíclico por CX de la recirculación por CZ. Si se pierde la señal, congelá la última posición conocida e indicá la pérdida de comunicación.
8. **Diseño del gemelo.** Conservá la distribución y las posiciones actuales de los componentes, incluidos los motores desplazados para dejar libre el paso de CX y el recipiente abierto junto al marco del ABB.
9. **Conexiones existentes.** Reutilizá las conexiones del servidor. Adaptá las señales que ya recibe el HMI al formato del visor y evitá abrir conexiones duplicadas.
10. **Solo lectura.** Mantené el visor como componente de visualización. Las órdenes al PLC y al robot corresponden al sistema de control existente.

## Verificación de la integración

Identificá qué señales están disponibles, cuáles faltan y qué posiciones se estiman a partir de tiempos y sensores. Implementá la integración y comprobá los tres recorridos, el modo cíclico, las paradas y la recuperación tras una pérdida de comunicación. Indicá qué verificaste con datos reales, qué probaste con datos simulados y qué queda pendiente.
