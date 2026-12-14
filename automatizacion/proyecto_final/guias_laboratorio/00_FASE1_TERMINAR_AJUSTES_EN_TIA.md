# Guía 0 – Fase 1: terminar la pantalla Ajustes en TIA Portal

Objetivo: que Ajustes tenga, para cada uno de los 5 tiempos, el valor visible y los botones **−100, −5, +5, +100**, un botón **Restaurar** y límites claros. Todo se hace en el HMI (`HMI_1`); el PLC ya tiene el mapeo hecho.

**Regla de diseño:** ningún botón ni texto puede solaparse con otro. Misma estética que Proceso (letras blancas, mismos colores de botón).

## 0. Estado de partida

| Ya hecho | Falta |
|---|---|
| 5 tiempos conectados a `DB_Ajustes` (PLC) | Botones −100, −5, +5, +100 en las 5 filas |
| 5 rótulos nuevos guardados | Botón Restaurar con sus 5 acciones |
| Botón PRUEBAS existente | Formato del valor (sin "+" ni ceros) |
| Botón Restaurar colocado (sin acciones) | Límites en los 5 tags |
| | Compilar, guardar, revisar el aviso |

## 1. Antes de tocar nada

- Un solo editor a la vez en el proyecto, y **una sola instancia de TIA**.
- Guardar copia del proyecto (Project → Save as… o copiar la carpeta) antes de editar.
- Si hay un cuadro de diálogo abierto en TIA, cerrarlo primero.

## 2. Datos de cada fila

| Fila | Rótulo | Tag HMI | Original | Mín | Máx |
|---|---|---|---:|---:|---:|
| 1 | P6 a lectura | `T_Lectura_ms` | 2000 | 200 | 30000 |
| 2 | P3 a cilindro CZ | `T_CZ_ms` | 1000 | 200 | 30000 |
| 3 | P1 a punto de retiro | `T_Fin_ms` | 4600 | 200 | 30000 |
| 4 | Límite sensor/zona | `T_Vigilancia_ms` | 25000 | 1000 | 120000 |
| 5 | Espera máx. robot | `T_Robot_ms` | 15000 | 1000 | 120000 |

(Estos son los mismos límites que aplica el PLC antes de convertir a tiempo; así lo que ve el operador coincide con lo que usa la secuencia.)

## 3. Límites en los 5 tags

1. En el árbol: `HMI_1` → *HMI tags* → *Default tag table*.
2. Clic en la fila del tag (por ejemplo `T_Lectura_ms`).
3. Abajo: pestaña **Properties** → sección **Range**.
4. Escribir **Upper** (máximo) y **Lower** (mínimo) según la tabla.
5. Repetir para los 5 tags. Confirmar volviendo a pulsar cada tag.

Los 4 tags de Recetas (`T_CW_ms`, `T_CZe_ms`, `T_CX_ms`, `T_Ret_ms`) ya tienen 200–10000.

## 4. Formato del valor (quitar "+" y ceros)

Para cada I/O field de valor en Ajustes:

1. Abrir la pantalla **Ajustes** (doble clic).
2. Clic en el campo → Properties → **General** → **Format**.
3. Display format: **Decimal**. Format pattern: **99999** (sin signo, sin ceros delante). Para Vigilancia y Robot (hasta 120000) usar **999999**.
4. Ancho del campo suficiente para 6 dígitos. Modo: **Input/Output**.
5. Si sigue apareciendo `+0000000` en el diseñador, es solo la vista previa offline. Se confirma en el panel (guía 1, sección 2).

## 5. Botones −100, −5, +5, +100

### 5.1 Un botón (plantilla)

1. Arrastrar un **Button** desde la caja de herramientas a la pantalla.
2. Properties → General → texto: `-100` (o `-5`, `+5`, `+100`).
3. Properties → **Events** → **Click** → *Add function*:
   - Para los de resta: **DecreaseTag** (Tag = el tag de la fila, Value = 100 o 5).
   - Para los de suma: **IncreaseTag** (Tag = el tag de la fila, Value = 100 o 5).
4. Aspecto: mismo color y letra que los botones de Recetas.

> En paneles Basic, "Calculation script" contiene estas funciones. Los límites del tag (sección 3) impiden pasarse del mínimo o máximo.

### 5.2 Para no hacer 20 botones a mano

1. Crear la fila 1 completa (4 botones) y alinearla.
2. Seleccionar los 4 botones, copiar (Ctrl+C), pegar (Ctrl+V) y arrastrar a la fila 2.
3. **Cambiar el tag de cada botón pegado** (Events → Click → la función → Tag). Es el error más común: un botón copiado sigue moviendo el tag de la fila anterior.
4. Repetir hasta tener las 5 filas.

### 5.3 Distribución sugerida (pantalla de 480 × 272)

| Elemento | Ancho aprox. |
|---|---|
| Rótulo (blanco, Tahoma 13) | 150 |
| Campo de valor | 80 |
| −100 / −5 / +5 / +100 | 38 cada uno, con 3 px de separación |

Total ≈ 150 + 80 + 4×38 + margen = 400 px: cabe sin solaparse. Altura de fila ≈ 36 px × 5 = 180 px, más la cabecera con "ms" y, abajo, los botones **Restaurar** y **PRUEBAS** y el de volver.

Si las filas no caben, reducir la altura a 30 px o mover el rótulo encima del campo; **no** achicar los botones por debajo de 34 px de ancho (en el panel táctil no se pulsan bien).

## 6. Botón Restaurar

1. Seleccionar el botón Restaurar (junto a PRUEBAS).
2. Properties → General → texto: `RESTAURAR`.
3. Events → **Click** → añadir **5 funciones SetTag**, en este orden:

| # | Función | Tag | Valor |
|---|---|---|---:|
| 1 | SetTag | `T_Lectura_ms` | 2000 |
| 2 | SetTag | `T_CZ_ms` | 1000 |
| 3 | SetTag | `T_Fin_ms` | 4600 |
| 4 | SetTag | `T_Vigilancia_ms` | 25000 |
| 5 | SetTag | `T_Robot_ms` | 15000 |

4. No añadir nada de las recetas: Restaurar solo toca los 5 de Ajustes.
5. Colocarlo sin tapar a PRUEBAS.

## 7. Revisión visual antes de compilar

- [ ] Cinco filas con rótulo, valor y 4 botones, bien alineadas.
- [ ] PRUEBAS y Restaurar visibles y separados.
- [ ] Botón de volver intacto.
- [ ] Nada fuera del borde de la pantalla.
- [ ] Mismos colores que Proceso.

## 8. Compilar y guardar

1. Seleccionar `HMI_1` en el árbol.
2. **Ctrl+S** (guardar) y **Ctrl+B** (compilar todo).
3. Pestaña **Info → Compile**: debe decir 0 errores.
4. Si hay un aviso (hoy hay 1), **quitar el filtro "Show all messages"** y abrirlo: anotar el texto. Si es del tipo "objeto fuera de pantalla" o "tag sin conexión", corregirlo.
5. Guardar de nuevo.

## 9. Si algo sale mal

| Síntoma | Causa probable | Arreglo |
|---|---|---|
| Un botón mueve el tag equivocado | Copiado sin cambiar el tag | Events → Click → corregir Tag |
| El valor no pasa del máximo ni baja del mínimo (bien) pero queda "pegado" | Límite del tag | Es lo esperado |
| El botón no hace nada | Falta la función en Click | Añadir IncreaseTag/DecreaseTag |
| Aparece `###` | PUT/GET apagado o IP mal | Activar PUT/GET en `PLC_1`; revisar conexión |
| Restaurar deja un valor en 200 o 1000 | Valor escrito mal en SetTag | Revisar la tabla de la sección 6 |

## 10. Después de terminar la Fase 1

1. Compilar el **PLC** también (0 errores).
2. Hacer copia del proyecto.
3. Seguir con la descarga y la guía 1 (`01_FASE3_PRUEBAS_HMI_EN_LA_MESA.md`).
4. Cuando todo esté probado, decirme "sube" para subir los cambios a git.

**Para Ubuntu:** "Solo cambia la pantalla Ajustes del HMI. El protocolo TCP no cambia. No reinicies el servidor."
