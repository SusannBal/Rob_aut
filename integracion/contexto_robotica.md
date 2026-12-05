> **Actualizado 4-dic.** PROFINET queda reemplazado: el robot lo controla una PC Ubuntu con ROS (nodo Python) y el PLC se comunica con ella por Ethernet (p. ej. TSEND_C; PC 192.168.125.1, PLC 192.168.125.30). Las señales PLC_/RB_ siguen igual, pero van en un DB propio del PLC. Donde este documento diga PROFINET, IO-Controller/IO-Device o periferia, léase Ethernet con la PC Ubuntu/ROS.

# Robótica para la clasificación de cajas

El ABB IRB 120 tiene dos tareas en la mesa de Automatización. Lee una caja detenida frente al cilindro CW y, en modo normal, retira la caja si es negra. El PLC Siemens S7-1200 CPU 1212C decide la ruta y acciona cintas y cilindros. La guía de IMT-343 del 20 de noviembre de 2026 define la secuencia en las páginas 5–7 y el intercambio de señales en la página 8. [Proyecto final de clasificación de cajas por color con recirculación y robot ABB](../automatizacion/enunciados/Proyecto_Final_Clasificacion_Cajas.pdf)

## Qué aporta el proyecto de Robótica

La referencia es la revisión `739a72e` del repositorio original de VEVAS. Los enlaces fijan la versión que se revisó y permiten consultar código, modelos y evidencia en su lugar de origen.

| Recurso | Uso en el proyecto final | Alcance de la evidencia |
| --- | --- | --- |
| [Consola de VEVAS Studio][consola] y [simulador del IRB 120][sim] | Visualizar el brazo y ensayar una trayectoria en la PC. El punto de entrada es `consola_vevas.py` en modo SIM. | La [sesión del corazón de 40 mm][sesion] conserva el plan y las lecturas simuladas. Es una referencia para registrar un ensayo. El color y el retiro de una caja requieren pruebas propias. |
| [Modelo cinemático][modelo] y [geometría medida de la mesa del brazo][mesa] | Reutilizar la referencia de la base y la brida. Medir en la celda la posición de lectura frente a CW, la herramienta y el destino de la caja negra. | El modelo describe el soporte del IRB 120. La posición de las tres cintas respecto de la base, el TCP de la herramienta y el volumen ocupado durante el retiro requieren levantamiento en la mesa de Automatización. |
| [Diagnóstico RWS][rws] y [bitácora de laboratorio][bitacora] | Consultar cómo el equipo contrastó su modelo con el controlador ABB IRC5. | La entrada `S1-001` registra lectura presencial de las seis juntas y diferencia de 0,0001 mm y 0,0000° entre la cinemática del proyecto y el controlador con `Base`, `wobj0` y `tool0`. Se usó el puerto SERVICE por RWS. El enlace PROFINET con Siemens requiere una evidencia distinta. |
| [Módulo RAPID VEVAS_RWS][rapid] | Referencia de cómo VEVAS intercambia datos con RAPID en Robótica. | Sus variables pertenecen al protocolo interno de trayectorias. La asignación de las diez señales de clasificación en RAPID y TIA queda por implementar y verificar. |

## Datos que intercambian el PLC y el robot

El S7-1200 actúa como **IO-Controller** y el controlador ABB como **IO-Device**. Los equipos se conectan por el switch Ethernet Allen-Bradley del tablero. Cada nombre de la tabla representa un bit PROFINET. El documento docente deja sin asignar los bytes y bits de periferia. Las ocho entradas físicas de la CPU ya corresponden a seis sensores, marcha y emergencia.

| Sentido | Señal de la guía | Significado cuando vale 1 |
| --- | --- | --- |
| PLC → ABB | `PLC_CajaEnLectura` | La caja quedó detenida frente a CW y el PLC solicita su lectura. |
| PLC → ABB | `PLC_ModoCiclico` | El modo cíclico está activo y la caja debe permanecer en la mesa. |
| PLC → ABB | `PLC_ResultadoRecibido` | El PLC guardó el resultado y el ABB puede borrarlo. |
| PLC → ABB | `PLC_Emergencia` | La parada de emergencia de la mesa está activa. |
| ABB → PLC | `RB_Listo` | El robot está en automático y sin fallas. |
| ABB → PLC | `RB_ResNegro` | La caja se clasificó como negra. |
| ABB → PLC | `RB_ResBlanco` | La caja se clasificó como blanca. |
| ABB → PLC | `RB_ResNoSeguro` | La lectura no permite clasificar la caja con seguridad. |
| ABB → PLC | `RB_RetiroCompleto` | El ABB completó el retiro de la caja negra. |
| ABB → PLC | `RB_FueraDeZona` | El brazo está fuera de la zona de CW y de la cinta 2. |

## Cómo se consume una lectura

1. P6 detecta la caja. Cuando termina `T_Lectura`, el PLC detiene la cinta 2 (MB) y activa `PLC_CajaEnLectura`. El grupo ajusta `T_Lectura` en la mesa.
2. El ABB mantiene activo un solo bit de resultado hasta recibir el acuse. En el orden **negro, blanco, no seguro**, las lecturas válidas son `100`, `010` y `001`. Con `000` el PLC aún espera. Si vence `T_Robot` desde la solicitud, entra en falla. La guía propone **15 s** como valor inicial. Si llegan dos bits activos, el PLC trata la lectura como no segura.
3. El PLC guarda el resultado una sola vez, activa `PLC_ResultadoRecibido` y desactiva `PLC_CajaEnLectura`. El ABB borra el resultado. Al ver los bits de resultado en cero, el PLC desactiva el acuse. Así se distingue la siguiente lectura aunque la caja recircule y vuelva a dar el mismo color.
4. En modo normal, para **negro**, el PLC espera el retiro confirmado por `RB_RetiroCompleto`. El robot también informa que salió de la zona. Para **no seguro**, CW transfiere a la cinta 3 y CZ devuelve a la cinta 2 entre P4 y P5 para repetir la lectura. Para **blanco**, CW transfiere a la cinta 3 y la caja continúa por la cinta 1 hasta el retiro junto a MA. En ambas ramas, CW requiere `RB_FueraDeZona = 1`.

Si cae `RB_Listo` o se pierde PROFINET, la mesa impide el arranque o detiene la secuencia. El HMI indica «Falla de comunicación con robot». La guía define `PLC_Emergencia` como aviso al ABB y trata el circuito de seguridad cableado por separado en la página 9.

## Acuerdos para la demostración

| Decisión pendiente | Cómo cerrarla |
| --- | --- |
| Identificación del IO-Device | La auditoría `G0-001` acredita RobotWare 6.12.01.00, EGM y PC Interface. Confirmar en el equipo la opción PROFINET Device, el puerto de proceso y la descripción GSDML aplicable. Registrar nombre PROFINET, IP, módulo de E/S, longitudes y direcciones asignadas en TIA y ABB. La dirección de SERVICE documentada pertenece al diagnóstico de Robótica. |
| Dispositivo de lectura y herramienta de retiro | Identificar el sensor o cámara disponible, acordar cómo se obtiene «no seguro» y comprobar con cajas reales las condiciones de lectura. Identificar el efector, el punto de depósito y las condiciones observables de «retiro completo» y «fuera de zona». |
| Caja negra en modo cíclico | La guía exige dejar la caja en la mesa y describe el retorno por CX al final de la cinta 1. Falta acordar la transición desde un resultado negro en cíclico. Una propuesta para el docente es conservar «negro» como lectura, continuar por CW y la ruta hasta CX y omitir la espera de retiro. Definir también el conteo. Si se desactiva el modo durante el recorrido, la caja debe finalizar junto a MA. |
| Reinicio del intercambio | Acordar cuándo se borra `RB_RetiroCompleto` y cómo ambos extremos vuelven a un estado conocido tras emergencia o reconexión. La guía fija la respuesta a dos resultados simultáneos. Para los tres activos, proponer el mismo tratamiento de lectura no segura y registrarlo como acuerdo. |

La primera evidencia que conviene producir es una traza en simulación de **no seguro → recirculación → blanco** para una misma caja. Debe mostrar dos solicitudes, dos acuses y CW habilitado únicamente con el brazo fuera de zona. Después, registrar los mismos bits en TIA y ABB durante la prueba PROFINET supervisada, junto con el resultado esperado, el observado y la conformidad. El portable de VEVAS puede apoyar la exposición. La rúbrica de IMT-343 pide acreditar el enlace entre el PLC y el ABB en la propia mesa (pág. 11).

[consola]: https://github.com/FlorenciaFrigerio/pfi-vevas-irb120/blob/739a72e39d6c5633ea6d9c1b5d2590c38e2a3bc6/04_hito3_4_control_real/02_vevas_studio/consola_vevas.py
[sim]: https://github.com/FlorenciaFrigerio/pfi-vevas-irb120/blob/739a72e39d6c5633ea6d9c1b5d2590c38e2a3bc6/04_hito3_4_control_real/02_vevas_studio/07_vevas/backend_sim.py
[sesion]: https://github.com/FlorenciaFrigerio/pfi-vevas-irb120/tree/739a72e39d6c5633ea6d9c1b5d2590c38e2a3bc6/04_hito3_4_control_real/01_docs/04_resultados/01_sesion_evidencia
[modelo]: https://github.com/FlorenciaFrigerio/pfi-vevas-irb120/blob/739a72e39d6c5633ea6d9c1b5d2590c38e2a3bc6/04_hito3_4_control_real/02_vevas_studio/07_vevas/robot_irb120.py
[mesa]: https://github.com/FlorenciaFrigerio/pfi-vevas-irb120/blob/739a72e39d6c5633ea6d9c1b5d2590c38e2a3bc6/04_hito3_4_control_real/01_docs/03_guias/11_MESA_ENTORNO.md
[rws]: https://github.com/FlorenciaFrigerio/pfi-vevas-irb120/blob/739a72e39d6c5633ea6d9c1b5d2590c38e2a3bc6/04_hito3_4_control_real/02_vevas_studio/02_herramientas/conectar_robot.py
[bitacora]: https://github.com/FlorenciaFrigerio/pfi-vevas-irb120/blob/739a72e39d6c5633ea6d9c1b5d2590c38e2a3bc6/04_hito3_4_control_real/01_docs/05_bitacora/06_bitacora.md
[rapid]: https://github.com/FlorenciaFrigerio/pfi-vevas-irb120/blob/739a72e39d6c5633ea6d9c1b5d2590c38e2a3bc6/04_hito3_4_control_real/02_vevas_studio/05_rapid/VEVAS_RWS.mod
