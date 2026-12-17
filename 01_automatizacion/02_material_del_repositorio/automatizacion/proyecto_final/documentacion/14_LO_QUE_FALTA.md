# 14 – Lo que falta (11-dic-2026)

Lista ordenada de pendientes, según el enunciado y la rúbrica de IMT-343. Lo marcado ✔ ya está hecho.

## A. Para descargar y probar en la mesa (lo más urgente)

| # | Pendiente | Detalle |
|---|---|---|
| 1 | Descargar PLC | `FB_Principal_SCL` + DB `HMI` (4 variables nuevas). Solo **Software (only changes)**, con backup. El DB `HMI` se reinicializa |
| 2 | Descargar HMI | `HMI_1` → Ctrl+L, panel en Transfer, 192.168.125.67 |
| 3 | Probar Recetas | − / + en CW, CZ, CX, RET; botones NORMAL y LENTA; límites 200–10000 ms |
| 4 | Probar color de cajas | 0 gris, 1 negro, 2 blanco, 3 naranja |
| 5 | Pistón que no vuelve | Sin diagnosticar. Anotar qué pistón se queda extendido y mirar en línea si la salida (`Q0.3/Q0.4/Q0.5`) baja. Si baja, el fallo es de la animación; si no, de la secuencia |
| 6 | Pantalla Pruebas | Probar NEGRA/BLANCA/NO SEGURO con la mesa en marcha |

## B. HMI (rúbrica B)

- ✔ Rótulos y casillas de Proceso, FALLA separada de PARO, cajas por color, Recetas con tiempos.
- Límites mín/máx de las 5 casillas de Ajustes: ya tienen límites los tags nuevos; revisar los 5 antiguos.
- Revisar que EMERGENCIA / EN MARCHA no toquen PARO en el panel (se alternan por visibilidad).
- Alarmas con texto "Equipo: causa" y visor con acuse (B5): verificar.
- Día/noche: sin verificar.
- Tarjeta "Última lectura" (`ColorLectura` + `Lectura`): repuesta solo en parte; la 5.ª casilla de Proceso ya muestra `Resultado`.

## C. PLC (rúbrica A)

- Comentarios de las marcas `Prueba_Negro`, `Prueba_Blanco`, `Prueba_NoSeguro` y de todas las E/S y marcas (A2.1). Se dejó para después.
- Limpiar `tabla_pruebas_conexion`: no dejar valores TRUE en `HMI_Marcha` ni `HMI_Ciclico` (riesgo de arranque accidental).
- Fallos de hardware vistos: cinta 3 vibra, cinta 2 da saltos; fallos intermitentes en etapa 60 (P2) y etapa 10 (vuelta 2).

## D. Comunicación y robot (parte de Ubuntu)

Ver `../ubuntu/01_SERVIDOR_TCP_Y_PROTOCOLO.md`, `02_ROBOT_ABB_Y_PRUEBAS_B0_B9.md` y `03_RUBRICA_EVIDENCIAS_Y_DEFENSA.md`.

- Detección de pérdida de enlace en el lado Ubuntu (el PLC ya la tiene).
- Decisiones abiertas del brazo (cómo leer el color, retiro, zona libre, negro en cíclico).
- Pruebas B0 a B9 con el brazo.

## E. Informe (se deja para después)

Tablas de E/S con continuidad, componentes con fotos, GRAFCET, diagrama de red, 6 casos de prueba, video, problemas y conclusiones.

## F. Defensa (se deja para después)

Ensayar E1–E5, sobre todo E5 (emergencia). Los 4 integrantes deben conocer todo el proyecto.
