# Entrenamiento de cámara frontal 2

Fecha de entrenamiento: 2026-12-15 17:14:55

## Objetivo

Reconocer cajas y condiciones de la zona de recogida desde una perspectiva frontal complementaria.

## Configuración

- Cámara GENERAL WEBCAM
- Resolución de 640 × 480 píxeles
- Clasificador SVM lineal con C=1
- Dos regiones poligonales rectificadas
- 400 características por imagen
- 140 imágenes válidas

## Dataset

| Categoría | Fotografías |
|---|---:|
| negra | 40 |
| blanca | 25 |
| vacia | 25 |
| desplazada | 30 |
| obstruida | 20 |

## Validación cruzada

Exactitud global de 85.00 %.

| Clase | Precisión | Recall | F1 | FP | FN |
|---|---:|---:|---:|---:|---:|
| negra | 94.87% | 92.50% | 93.67% | 2 | 3 |
| blanca | 85.19% | 92.00% | 88.46% | 4 | 2 |
| vacia | 75.86% | 88.00% | 81.48% | 7 | 3 |
| desplazada | 73.33% | 73.33% | 73.33% | 8 | 8 |
| obstruida | 100.00% | 75.00% | 85.71% | 0 | 5 |

## Matriz de confusión

| Real / Predicción | negra | blanca | vacia | desplazada | obstruida |
|---|---:|---:|---:|---:|---:|
| negra | 37 | 0 | 1 | 2 | 0 |
| blanca | 0 | 23 | 1 | 1 | 0 |
| vacia | 0 | 1 | 22 | 2 | 0 |
| desplazada | 1 | 3 | 4 | 22 | 0 |
| obstruida | 1 | 0 | 1 | 3 | 15 |

## Limitaciones

Validación interna mediante cinco particiones consecutivas por categoría. Las imágenes pertenecen a la misma sesión de captura y pueden estar correlacionadas. Queda pendiente una prueba independiente en tiempo real. El modelo es experimental y no constituye una función de seguridad industrial ni autoriza movimientos del robot.
