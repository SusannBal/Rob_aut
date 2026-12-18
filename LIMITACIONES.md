# Limitaciones del Proyecto Final Integrador

IMT-342 Robótica · UCB Tarija · diciembre de 2026 · Grupo VEVAS

## Contexto

La mesa de clasificación, el PLC S7-1200 y el ABB IRB 120 son equipos compartidos por todos los grupos de Robótica y de Automatización. En las últimas semanas del semestre cada grupo trabajó por turnos cortos, y al empezar cada sesión había que volver a dejar la celda en nuestro estado: el IRC5 tenía cargados y corriendo programas de otros grupos (`IMT342_Automatico`, `LabJointRws`), el PLC necesitaba que se restableciera nuestro enlace, y la cámara y la iluminación de la sala cambiaban de un día a otro. A esto se sumó el estado de la cinta, que por el uso continuo de varios grupos no siempre permitía repetir corridas largas en las mismas condiciones.

Por eso, el tiempo de mesa y el estado de la cinta no nos permitieron realizar las pruebas de los KPI con la extensión y el protocolo que plantea el Pliego, como nos hubiera gustado. Con lo que tuvimos, construimos un sistema que funciona de punta a punta y lo validamos con pruebas reales.

## Lo que logramos con las pruebas reales

- La cadena completa cámara → PLC → PC → robot funciona sin coordenadas pregrabadas: la pose de agarre se corrige con la posición de la caja medida en la imagen.
- El 16 de diciembre el brazo completó **cinco ciclos seguidos** de lectura, agarre, traslado y dejado, después de corregir la cinemática inversa y la calibración de las juntas. El ciclo más corto fue de 29 s al 25 % de la velocidad de ficha.
- La visión registró **150 decisiones en línea** del 14 al 16 de diciembre. Las cajas leídas como negras o blancas quedaron lejos de los umbrales (brillo de 3 a 75 y de 224 a 246), y los casos dudosos se recircularon en lugar de arriesgar una clasificación equivocada.
- La prueba de velocidad articular C02 confirmó en el robot real la escala de tiempos que usa el sistema.
- El enlace con el PLC se mantuvo con una mediana de 8,3 tramas por segundo en 437 registros.

Los registros de todas estas pruebas están en [`03_final_robotica/pruebas_reales/`](03_final_robotica/pruebas_reales/) y [`04_final_vision/pruebas_reales/`](04_final_vision/pruebas_reales/).

## Los KPI y su alcance

| KPI del Pliego | Lo que pudimos medir | Lo que nos habría gustado completar con más tiempo de mesa |
|---|---|---|
| Error de posición < 1,5 mm | Error del modelo píxel–milímetro de 3,07 mm de media (validación dejando una muestra fuera); corrección de la calibración de q1 y q2 que llevaba la pinza al centro de la caja | Medir con Vernier el desvío de la pinza en diez corridas consecutivas |
| Ciclo < 8 s | 29 s al 25 % de la ficha, con 5 s de pausas de seguridad para la persona en la seta; el modelo de tiempos, ajustado con los cinco ciclos reales (R² = 0,994), da unos 10–12 s por pieza al 50 % sin pausas | Ensayar a mayor velocidad, lo que requería una autorización GO con un tope más alto y sesiones largas con la cinta en buen estado |
| Más del 90 % de éxito en 10 corridas | Cinco de cinco ciclos completos tras las correcciones | Una serie continua de diez corridas en una sola sesión |
| Parada segura ante caída de la red | Vigilancia del enlace en el PLC (500 ms) y en la PC (2 s), y parada física por la seta cableada del IRC5 | Medir la latencia de parada con un instrumento |
| Calibración de la cámara | Escala medida en el plano de la tapa: 0,591 mm/px | Calibración intrínseca con tablero de 15 a 20 imágenes |

## Otras limitaciones

- **Velocidad autorizada.** Cada día el docente firma la autorización GO con un tope de velocidad. Las pruebas se hicieron entre el 15 % y el 25 % de la ficha por seguridad.
- **Equipo compartido.** Antes de cada sesión había que detener los programas de otros grupos en el IRC5, volver a levantar el módulo VEVAS y restablecer el enlace del PLC, lo que reducía el tiempo útil de prueba.
- **Iluminación y cámara.** Los cambios de luz de la sala obligaron a reajustar la exposición de la cámara, y un golpe al soporte obligó a realinearla con los marcadores ArUco.
- **Alcance del brazo.** La estación de lectura queda cerca del borde del alcance del IRB 120; las cajas desplazadas más de 25 mm de la posición de referencia se recirculan.
- **Calibración píxel–milímetro.** Las 12 muestras disponibles están casi alineadas, por lo que se usa un modelo afín; una rejilla que cubra toda la zona de recogida permitiría mejorar la precisión.

## Próximos pasos

Con la celda disponible de forma continua, el siguiente paso es completar los ensayos de los KPI siguiendo el protocolo del Pliego: diez corridas con medición de Vernier, ciclos a mayor velocidad sin pausas, medición de la latencia de parada y calibración intrínseca de la cámara. El código y las herramientas para hacerlo ya están en este repositorio.
