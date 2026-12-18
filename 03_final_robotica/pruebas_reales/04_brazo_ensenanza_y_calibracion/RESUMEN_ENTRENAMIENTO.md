# Resumen del entrenamiento brazo + cámara (se reescribe al ejecutar exportar_entrenamiento.py)

Muestras con brazo: **35** (largo brida->dedos usado: 170 mm)

- calidad A: 12
- calidad B: 14
- calidad X: 9

## Angulos del robot (muestras de calidad A)

| junta | mín | máx | rango |
|---|---|---|---|
| J1 | 10.1 | 11.6 | 1.5 |
| J2 | 30.9 | 54.9 | 24.0 |
| J3 | -70.0 | -34.0 | 36.0 |
| J4 | -0.1 | -0.1 | 0.0 |
| J5 | 75.0 | 75.4 | 0.4 |
| J6 | -76.4 | 36.8 | 113.2 |

J4 y J5 se dejan fijos (J4≈0, J5≈75): el brazo trabaja con J1, J2, J3 y la muñeca J6 (giro). J2+J3+J5 mantiene la pinza casi vertical.

## Modelo aprendido: pixel de la caja -> juntas J1, J2, J3 (regresión lineal, validación dejando uno fuera)

| junta | error medio (°) | error máx (°) |
|---|---|---|
| J1 | 0.15 | 0.29 |
| J2 | 0.99 | 2.07 |
| J3 | 1.31 | 4.21 |

1° de J2 o J3 desplaza la punta unos 3-5 mm, así que errores < 0,5° son ~2 mm. Con pocas muestras esto es orientativo: mejora al sumar más posiciones.

## Validación honesta de la calibración píxel→mm (dejando una muestra fuera)

- error medio 4.1 mm, máximo 8.6 mm sobre 12 muestras de calidad A (esto es lo que se esperaría en una caja nueva, a diferencia del error dentro de la muestra)

## Calibración provisional píxel→mm sobre cada grupo

- calidad A: error medio 2.7 mm (máx 7.7) sobre 12 muestras
- calidad B: error medio 15.1 mm (máx 21.6) sobre 14 muestras: la alineación a ojo era ruidosa

## Giro de la muñeca J6 vs giro de la caja

| caja (°) | J6 (°) | muestra |
|---|---|---|
| +29.2 | 36.8 | 130938#1 |
| +0.2 | 5.8 | 132821#1 |
| -15.5 | -8.0 | 132821#2 |
| -30.2 | -23.0 | 132821#3 |
| -44.7 | -49.8 | 132821#4 |
| +14.2 | -76.4 | 134124#1 |
| +44.0 | -33.6 | 134124#2 |

(ajuste completo: `python3 giro_caja.py`)
