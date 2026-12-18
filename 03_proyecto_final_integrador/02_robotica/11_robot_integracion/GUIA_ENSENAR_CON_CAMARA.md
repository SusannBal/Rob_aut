# Enseñar trayectorias a mano + calibrar la cámara 1 (2026-12-14)

Medidas fijadas: cara superior de la caja **52 x 52 mm**; punto de referencia **4 mm** de diámetro
(blanco sobre la caja negra, negro sobre la blanca). Cámara 1 = PS3 Eye 640x480, etiqueta `cam1`.
Regla: el robot NO se mueve solo; se mueve a mano / FlexPendant. Los programas solo LEEN (RWS) y fotografían.
Cuando se agregue la cámara 2 se repite el mismo protocolo con `--camara cam2` y se comparan los errores.

## Antes de empezar (una vez)
1. Cuentarrevoluciones actualizados (hecho 08:03; referencia `sync_08h03`). No apagar el controlador.
2. Cámara fija y misma exposición siempre: `ensenar` la fija sola (exposición 70, ganancia 0).
3. Mesa SIN caja y sin manos: tecla `f` (aprende agujeros/tornillos que parecen punto).
4. Pegar el punto en el CENTRO de la tapa (medir con regla: 26 mm desde cada borde). Si la cámara no lo ve (4 mm ≈ 5 px),
   probar uno de 8 mm; el cálculo no depende del tamaño del punto.

## Protocolo de muestras (para que la cámara aprenda bien)
- Mínimo 3 sesiones de 'agarre' con 6-8 posiciones DISTINTAS de la caja cada una; repartir por TODA la zona de lectura
  (esquinas y centro), incluyendo ángulos de la caja distintos (0°, ~20°, ~45°).
- Brazo QUIETO 2 s antes de pulsar `g`. Pinza sobre el centro del punto (apuntando con la brida/centro de la pinza).
- Misma luz; no mover la cámara después de empezar (si se mueve, empezar sesión nueva y recalibrar).
- Para cada posición de la caja, hacer también la secuencia completa (fases 2-3-4) UNA vez bien hecha.

## Calibrar
`python3 ajustar_camara_robot.py cam1`  -> error medio/máximo en mm. Objetivo: < 3 mm (la pinza tolera ~5 mm por lado
si la caja de 52 mm cabe en los dedos). Si es peor: más puntos, o punto mal centrado, o cámara movida.
