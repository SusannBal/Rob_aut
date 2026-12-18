# Lo que hay que hacer CON EL DOCENTE (2026-12-03)

Regla del enunciado: pruebas con tensión y con el robot, solo con el docente presente. Nadie energiza, desconecta ni modifica potencia, protecciones, contactores ni alimentación del PLC sin su autorización.

## A. Avisarle / decisiones (primero, sin tocar nada)
- [ ] El IRC5 NO tiene la opción PROFINET (888-2/888-3). DECISIÓN DEL GRUPO: se hará con puente PC (Snap7 al PLC + RWS al robot). Informarle y confirmar que lo acepta, porque la rúbrica da 15 pts a PROFINET.
- [ ] Verificar en el FlexPendant (Información del sistema) que PROFINET realmente no esté instalado.
- [ ] El robot tiene batería de la SMB perdida, ejes 2 y 3 sin sincronizar y servicio vencido (3241 días). DECISIÓN DEL GRUPO: no habrá técnico ni cambio de batería; solo actualizar cuentarrevoluciones (ver 04_robot_abb/actualizar_cuentarrevoluciones.md). Informarle igualmente.
- [ ] Válvulas biestables vs. solo 6 salidas a relé (3 son de las cintas): ¿se usan módulos de ampliación, o hay válvulas con una sola bobina cableada?
- [ ] Caja negra en modo cíclico: ¿qué hace el sistema? ¿A dónde deja el robot las cajas negras?
- [ ] ¿Cómo se reinicia el intercambio con el robot tras emergencia o pérdida de enlace?
- [ ] Permiso para dejar el controlador del robot siempre encendido (para no perder los cuentarrevoluciones sin batería), con cartel "NO APAGAR".
- [ ] ¿Qué corte cableado exige la emergencia (bobinas o relé de seguridad)?
- [ ] ¿Se permiten cámaras (una en el brazo, dos en la cinta) y que la visión entregue el resultado de color?
- [ ] ¿La cámara de detección de personas es solo aviso? (no sustituye la emergencia)
- [ ] ¿El HMI es el KTP400 real o WinCC en simulación? No responde en 192.168.1.x.
- [ ] Fecha de la demostración y de entrega del informe.

## B. Trabajo en el robot (lo hace el docente o un técnico)
- [ ] Actualizar los cuentarrevoluciones (mover ejes a la posición de sincronización) y revisar/cambiar la batería.
- [ ] Salir de guardstop y pasar a automático. Para moverlo desde el PC: archivo GO diario, prueba verificar_c02 y límite de velocidad al 5 %.
- [ ] Montar la cámara en el brazo solo cuando el brazo esté sincronizado y supervisado.

## C. Pruebas en la mesa con tensión
- [ ] Activar PUT/GET en la CPU (TIA: propiedades de la CPU > Protección y seguridad > Mecanismos de conexión). Requiere descarga y puede detener la CPU (hoy está en RUN). Los bloques de datos a leer deben ser no optimizados.
- [ ] Verificar entradas I0.0-I0.7: tapar cada sensor P1..P6 y ver qué LED/entrada cambia. Resolver I0.6/I0.7 (emergencia/marcha posiblemente intercambiadas).
- [ ] Verificar salidas Q0.0-Q0.5 forzando UNA a la vez, con las cintas libres, las manos fuera y el aire controlado. Resolver Q0.3/Q0.5 (CW/CX posiblemente cruzados).
- [ ] Medir tiempos: T_Lectura (P6 hasta CW), T_CZ (P3 hasta CZ), T_Fin (P1 hasta MA), duración del empuje de CW, CZ, CX.
- [ ] Confirmar CW (la posición exacta de lectura) para fijar la cámara.
- [ ] Pruebas con el robot (casos negro, blanco, no seguro, cíclico, emergencia, falla de comunicación) con el docente presente y el brazo a 5 %.
