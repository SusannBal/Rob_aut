# Actualizar los cuentarrevoluciones del IRB 120 (decisión del grupo, 2026-12-03)

Contexto: el registro del IRC5 muestra batería de la SMB perdida (38200), ejes rob1_2 y rob1_3 no sincronizados (50057) y cuentarrevoluciones sin actualizar (20032/10036). El grupo decidió que NO habrá cambio de batería ni técnico: solo actualizar los cuentarrevoluciones.

ESTE DOCUMENTO ES UNA GUÍA GENERAL, NO EL MANUAL. Verificar cada dato contra el manual del producto IRB 120 / IRC5 y contra las marcas físicas del robot antes de actuar. No fue probado por mí.

## Consecuencias que hay que aceptar
- Sin batería, los cuentarrevoluciones se pierden CADA VEZ que se apaga el controlador. Hay que repetir la actualización en cada sesión de trabajo.
- La precisión depende de qué tan bien se alinean las marcas de sincronización. Un error de alineación se traslada a toda la posición del robot (décimas de grado). Para retirar cajas negras es suficiente; para precisión no.
- El aviso 38200 seguirá apareciendo. Es normal mientras no haya batería.
- Es MANTENIMIENTO del robot, no solo del proyecto: avisar igualmente al docente que se hizo.

## Decisión del grupo: dejar el controlador SIEMPRE ENCENDIDO
- Mientras esté encendido, la SMB sigue alimentada y los cuentarrevoluciones se conservan; se actualizan una sola vez.
- Un corte de luz o apagado accidental los pierde: hay que repetir el procedimiento. Poner cartel "NO APAGAR" y, si se puede, UPS.
- Pedir permiso al docente/encargado del laboratorio para dejarlo encendido sin supervisión.
- Encendido pero con motores apagados (guardstop) el brazo no se mueve. Nadie lo activa sin el grupo.
- No reiniciar desde el FlexPendant sin confirmar en el manual si corta la alimentación de la SMB.

## Seguridad antes de empezar
- Zona del brazo libre: sin personas, cajas ni cables en su alcance. Cámaras y cables fuera del recorrido.
- Dos personas: una con el FlexPendant (dispositivo de habilitación) y otra mirando el robot, con la mano cerca de la parada de emergencia.
- Selector en MANUAL (reducida, MANR). Mover solo ejes sueltos (jog por eje), a velocidad baja y por pasos cortos. Sin movimiento lineal ni de reorientación, porque la posición no es fiable.
- Mover cada eje hacia su marca con cuidado de no chocar con la mesa. El eje 2 y el 3 son los que más pueden golpear.
- Parar y avisar ante cualquier ruido, golpe o límite.

## Pasos (FlexPendant, RobotWare 6; verificar nombres en pantalla)
1. Mantener pulsado el dispositivo de habilitación (sale de guardstop y pone Motores ON).
2. Mover cada eje a su posición de calibración/sincronización: alinear las marcas de sincronización del eje (rayas o muescas en el brazo y en el eje). Para el IRB 120 la posición de calibración suele tener los ejes en 0° (confirmar en el manual y por las marcas).
3. Menú ABB > Calibración > seleccionar ROB_1 > Actualizar cuentarrevoluciones (Update Revolution Counters).
4. Elegir los ejes a actualizar (los que el controlador marca como no sincronizados, o todos si el manual lo indica) y confirmar.
5. Comprobar que el valor mostrado de cada eje coincide con la posición física (por ejemplo, 0° donde estaban las marcas).
6. Verificar el resultado: el estado debe dejar de marcar "no sincronizado". Desde el PC (solo lectura): python3 02_herramientas/conectar_robot.py --ip 192.168.125.1 --ping y revisar que "Juntas" ya no dé error y que el registro no muestre nuevos 50057/20032.

## No hacer
- No ejecutar la calibración fina o por péndulo si no se sabe qué se está haciendo: cambia los offsets de calibración del robot.
- No mover en automático ni lanzar RAPID hasta que los ejes estén sincronizados y revisada la zona.
- No intentarlo desde el PC: solo lectura mientras tanto.

## Después
- Anotar en la bitácora: fecha, hora, quién lo hizo y qué ejes se actualizaron.
- Para mover desde el PC: archivo GO, verificar_c02 y velocidad al 5 % (repo de Flor).
