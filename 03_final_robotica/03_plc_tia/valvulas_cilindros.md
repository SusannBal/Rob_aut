# Válvulas y cilindros (2026-12-03)

Fuente: dato del grupo ("las válvulas son biestables") + 2 fotos en 01_documentacion/fotos_valvulas.

## Lo que muestran las fotos
- valvulas_1.jpeg: cilindro redondo vertical, marca MICRO, con DOS racores de aire (uno arriba, uno abajo), tubo azul en cada uno. Es de doble efecto.
- valvulas_2.jpeg: cilindro de perfil (tipo ISO/perfilado) sobre la cinta, con DOS tubos azules. También doble efecto. A la derecha se ve parte del robot blanco.
- Las fotos son de CILINDROS, no de las electroválvulas. La isla de válvulas no se ve.

## Contradicción con el enunciado
El enunciado (sec. 4.8) asume electroválvulas MONOESTABLES (el cilindro retrocede al desenergizar) y dice que el grupo debe verificarlo. Si son BIESTABLES:
- Cada válvula tiene dos bobinas (avance y retroceso) y memoriza la posición.
- 3 cilindros x 2 bobinas = 6 salidas, pero la CPU 1212C solo tiene 6 salidas a relé y 3 ya las usan las cintas (MA, MB, MC). No alcanzan.
- El enunciado dice que los 3 módulos de ampliación montados NO se usan.
- Hay que confirmar físicamente cuántas bobinas están realmente cableadas a Q0.x.

## Qué fotografiar / medir (con el tablero desenergizado)
1. La isla de electroválvulas: etiqueta del fabricante y modelo de cada válvula (5/2 monoestable "1 bobina + resorte" vs biestable "2 bobinas").
2. Cuántas bobinas tiene cada válvula y cuáles tienen cable conectado.
3. Los relés de interfaz del tablero: cuántos hay y a qué salida Q0.x van.
4. Cómo llega cada cable a una salida Q0.x (borne y rótulo).
5. Los racores de cada cilindro: cuál es avance y cuál retroceso, y a qué válvula van.

## Si son biestables (para el programa del PLC)
- Se necesitan pulsos de avance y de retroceso (con T_CW, T_CZ_empuje, T_CX), no un nivel mantenido.
- Hay que fijar una posición inicial segura (retroceso) al arrancar y tras emergencia, y decidir qué pasa con la válvula al perder aire o energía.
- Las condiciones de inicio "tres cilindros retraídos" no se pueden leer (sin finales de carrera): se deduce por el último pulso.

## Pregunta al docente
¿Con válvulas biestables y solo 6 salidas, cómo se espera accionar los 3 cilindros? ¿Se pueden usar los módulos de ampliación, o hay válvulas con una sola bobina cableada?
