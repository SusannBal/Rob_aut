# Gemelo virtual de la mesa: qué medir (2026-12-03)

Objetivo: modelar a escala real las 3 cintas, los 3 cilindros, los 6 sensores, las cajas, las cámaras y la pinza, y unirlo al modelo del brazo (repo de Flor), para simular todo el proceso (y luego verlo en vivo desde el PLC).

El brazo YA está en el repo de Flor (visor 3D, IRB 120, mesa de montaje de 80x80 cm). NO incluye las cintas, cilindros ni sensores: eso es lo nuevo.

## 0. Reglas para medir
- Unidad: milímetros. Cinta métrica o calibre; si no se puede, aproximado y marcarlo "aprox".
- Medir con la mesa desenergizada y el aire cortado. No mover nada por medir.
- Una foto por elemento con la cinta métrica visible (nombre de archivo: P4_pos.jpg, CW_carrera.jpg...).
- Si dos personas miden lo mismo, anotar ambos valores.

## 1. Sistema de coordenadas (UNO SOLO para todo)
Origen = centro de la base del robot, sobre la superficie donde está montado (igual que mesa_medidas.json de Flor).
- +X = hacia el frente del brazo, +Y = a su izquierda, +Z = hacia arriba.
- Medir TODAS las posiciones desde ese origen: distancia en X, en Y y la altura Z.
- Alternativa más fácil: medir desde una esquina de la mesa de cintas y medir UNA vez la posición de la base del robot respecto a esa esquina. Yo hago la conversión.

## 2. Qué medir
### Mesa de cintas
- Largo x ancho x alto del bastidor/mesa; altura de la superficie respecto al piso.
- Posición de la mesa de cintas respecto a la base del robot (X, Y, Z de una esquina).
- Orientación: ¿hacia dónde apunta el "frente" de la mesa respecto al brazo?

### Cada cinta (MA = cinta 1, MB = cinta 2, MC = cinta 3)
- Largo y ancho de la banda útil; altura de la banda sobre la superficie.
- Posición de inicio y fin (X, Y) y sentido de avance.
- Velocidad aproximada de la banda (m/s): cronometrar una caja en un tramo de 50 cm.
- Altura de las guías laterales (si hay).

### Cilindros (CW, CZ, CX)
- Tipo (redondo o de perfil), diámetro/perfil, longitud del cuerpo.
- Carrera (cuánto sale el vástago) y longitud del vástago.
- Posición de montaje (X, Y, Z del cuerpo), dirección en que empuja.
- Tamaño de la placa o cabezal que empuja la caja.
- Posición de reposo y de empuje respecto a la caja.
- Tiempo medido de avance y de retroceso (cronómetro). Racores: cuál es avance y cuál retroceso.
- Cilindro CZ: es en pórtico; medir el pórtico (ancho, alto, recorrido).

### Sensores P1..P6
- Posición (X, Y, Z) y lado de la banda (izquierda/derecha).
- Tipo (inductivo, óptico, retroreflexivo, OMRON E3FB-TP11...) y dirección del haz.
- Distancia de detección de la caja (cuándo se enciende: foto con la caja en el punto).
- Qué dirección I0.x tiene (cuando se verifique la tabla de E/S).

### Puntos de proceso
- Entrada (inicio de la cinta 2), posición de lectura (frente a CW), reingreso (entre P4 y P5), retiro (final de la cinta 1, junto a MA).
- Para la posición de lectura: la marca exacta donde se detiene la caja.

### Cajas
- Largo x ancho x alto de la caja negra y de la blanca (y si son iguales), peso, material, acabado (brillante o mate), tapa.

### Pinza y brazo
- Tipo de pinza (neumática de 2 dedos, ventosa...), apertura abierta/cerrada, longitud desde la brida del robot hasta la punta (TCP aprox).
- Posición a la que el brazo recoge la caja negra y a dónde la deja (X, Y, Z).
- Altura de la superficie donde está montado el brazo.

### Cámaras
- Posición (X, Y, Z) y orientación (hacia dónde mira), altura sobre la banda, cuánto abarca el cuadro a la altura de la banda (largo x ancho en mm).

## 3. Entrega
Rellenar mesa_gemelo_plantilla.json (campos null) o pasarme una tabla/fotos con las medidas. No hace falta que sea perfecto: marca "aprox" lo dudoso y se refina.

## 4. Qué haré con eso
1. Visor 3D (Three.js) que lea el JSON y dibuje la mesa a escala junto al brazo del repo de Flor.
2. Animación del proceso con la misma secuencia que el PLC (etapas, sensores, cilindros, caja que se mueve) para probar la lógica sin hardware.
3. Más adelante: conectarlo al puente PC-PLC para ver en vivo el estado real (gemelo en vivo).
