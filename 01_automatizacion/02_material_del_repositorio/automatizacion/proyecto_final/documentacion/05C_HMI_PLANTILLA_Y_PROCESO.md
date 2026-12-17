> **AVISO 11-dic-2026:** nombres de salidas/entradas desactualizados. Vale la tabla de documentacion/13_HMI_INICIO_PARO_Y_NOMBRES_ACTUALES.md (Q4_CX=Q0.3, Q6_CW=Q0.5, Marcha I0.6, Seta I0.7).

# 05C · HMI, parte 3: plantilla común y pantalla PROCESO

Requisito: partes A y B hechas (variables HMI, listas de textos, 6 pantallas creadas y la plantilla renombrada `Plantilla`).

Referencia visual: `hmi/referencias/01_proceso_oscuro.png` (y `_claro`). Aquí trabajas con el tema **oscuro**; el claro se agrega en la parte D (paso 5).

Cumple en la rúbrica: **B1** (1, 3, 4, 5), **B2** (2, 3, 4), **B3** (1 a 5), **B4** (1 a 5), **B5** (1, 2, 3).

> **Todas las medidas son píxeles del panel (480 × 272).** Si un objeto no cabe con la fuente indicada, baja un tamaño de fuente o ensancha el objeto, **sin tocar la posición de los demás**. Los tamaños de fuente están en puntos: etiquetas pequeñas **8**, valores **10–14**, títulos **10 en negrita**. Fuente: **Tahoma** en todo.

---

## 1. Cómo llenar cada fila de las tablas de esta parte

Cada fila es **un objeto**. Orden de columnas: *Name* (nombre del objeto), *Tipo* (de qué grupo del panel Tools), *X, Y, W, H* (**Layout**), *Relleno* (**Appearance → Background color**), *Borde* (**Appearance → Border color**, ancho 1 salvo que diga otra cosa), *Contenido* (texto o tag) y *Animación* (pestaña **Animations**). La receta paso a paso de una ficha está en [`05_GUIA_HMI.md`](05_GUIA_HMI.md), apartado 2.1.

**Atajo para no repetir clics:** cuando un objeto se parece a otro (por ejemplo los 6 sensores), configúralo **una vez completo** (con su animación), **cópialo** (Ctrl+C, Ctrl+V), cambia el **nombre**, **X/Y** y el **tag** de la animación. Las animaciones se copian con el objeto.

**Colores usados** (R,G,B):

| Nombre | R,G,B | Uso |
| --- | --- | --- |
| Fondo | `20,27,38` | fondo de pantalla |
| Barra | `11,17,25` | cabecera y barra inferior |
| Tarjeta | `30,39,53` | paneles |
| Campo | `40,51,70` | campos de entrada |
| Borde | `56,71,95` | bordes |
| Cinta | `34,45,62` | cuerpo de cintas |
| Texto | `232,238,246` | texto principal |
| Texto 2 | `143,160,184` | texto secundario |
| Verde | `46,204,113` | activo / en marcha |
| Gris | `107,122,144` | detenido |
| Ámbar | `245,166,35` | advertencia, RECONOCER |
| Rojo | `231,76,60` | falla / emergencia |
| Azul | `63,169,245` | acento |
| Negro caja | `5,8,12` | caja negra |
| Blanco caja | `244,246,249` | caja blanca |

---

## 2. Dejar lista la pantalla

1. Árbol → `HMI_Mesa` → **Screens** → doble clic en `Plantilla` (para esta parte, 3).
2. Para la parte 4, doble clic en `Proceso`.
3. En cada pantalla, clic sobre una zona vacía del área de trabajo → Inspector → **Properties → Properties → Appearance → Background color** = `Fondo` (en la plantilla se cubre con el rectángulo `Fondo`, ver más abajo).
4. Desactiva la **cuadrícula (grid)** si te estorba: menú **View → Grid**.
5. **Tamaño de pantalla**: Inspector → *Properties → General* muestra 480 × 272. No lo cambies.

---

## 3. PLANTILLA (siempre visible, misma posición en todas las pantallas)

Doble clic en `Plantilla`. Crea los objetos **en este orden** (el primero queda al fondo).

### 3.1 Fondo y cabecera

| Name | Tipo (panel *Tools*) | X | Y | W | H | Relleno | Borde |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `Fondo` | Basic objects → **Rectangle** | 0 | 0 | 480 | 272 | `Fondo` | ancho **0** |
| `Cabecera` | Rectangle | 0 | 0 | 480 | 24 | `Barra` | ancho 0 |
| `BarraNav` | Rectangle | 0 | 244 | 480 | 28 | `Barra` | ancho 0 |

> **Cómo poner borde 0:** Inspector → *Properties → Appearance* → *Border width* `0`. Si TIA no lo deja, pon *Border color* igual al relleno.
>
> **Si un objeto queda debajo de otro y no puedes seleccionarlo:** clic derecho → **Order → Send to back** / **Bring to front**.

### 3.2 Fecha y hora (B1-3)
Objeto: **Elements → Date/time field**.

| Propiedad | Valor |
| --- | --- |
| Name | `FechaHora` |
| X, Y, W, H | `110, 5, 106, 14` |
| Properties → General → Mode | **Output** |
| Properties → General → Display system time | ✔ marcado |
| Properties → General → Format | el más corto que muestre fecha y hora (`dd/MM/yyyy HH:mm:ss`, o el equivalente que ofrezca la lista) |
| Appearance → Background | `34,44,60` · Border width 0 |
| Texto | Tahoma 8, **negrita**, color `255,255,255`, centrado |

**Qué debes ver:** `07/12/2026  11:42:07` (con tu fecha y hora) en una caja oscura. En el simulador cuenta los segundos.

### 3.3 Estado general, modo, ABB y alarma (encabezado)

**Estado general del sistema (B3-5).** Objeto **Elements → Symbolic I/O field**.

| Propiedad | Valor |
| --- | --- |
| Name | `ChipEstado` |
| X, Y, W, H | `222, 5, 70, 14` |
| Properties → General → Mode | **Output** |
| Properties → General → Text list | `Estado_Texto` |
| Properties → General → Process → Tag | `Etapa` |
| Texto | Tahoma 8 negrita, `255,255,255`, centrado |
| Border width | 0 |
| **Animations → Display → Add new animation → Appearance** | **Tag** `Etapa`, *Type* **Range**; filas: `0` – `0` → *Background* `Gris`; `1` – `97` → `Verde`; `98` – `99` → `Rojo` |

**Modo.** Otro **Symbolic I/O field**: Name `ChipModo` · `296, 5, 56, 14` · Output · *Text list* `Modo_Texto` · *Tag* `HMI_Ciclico` · mismo texto. **Appearance** sobre `HMI_Ciclico`: Range `0` → `Gris`; `1` → `Azul`.

**ABB.** Otro **Symbolic I/O field**: Name `ChipABB` · `356, 5, 44, 14` · Output · *Text list* `ABB_Texto` · *Tag* `RB_Listo`. **Appearance** sobre `RB_Listo`: `0` → `Rojo`; `1` → `Verde`.

**Luz de alarma.** **Basic objects → Circle**: Name `LedAlarma` · `406, 7, 10, 10` (arrastra el círculo y fija W y H). **Appearance** sobre `AlarmaActiva`: *Range* `0` → *Background* `Gris`; `1` → `Rojo` y en esa fila *Flashing* = **Standard** (parpadea).

### 3.4 Barra de navegación (B1-3, B1-4)
Objeto: **Elements → Button** (6 botones). Posición Y = **244**, W = **80**, H = **28**.

| Name | X | Texto | Gráfico (opcional) | Función del evento **Click** |
| --- | --- | --- | --- | --- |
| `NavProceso` | 0 | `PROCESO` | `ic_proceso` | ActivateScreen → `Proceso` |
| `NavAjustes` | 80 | `AJUSTES` | `ic_ajustes` | ActivateScreen → `Ajustes` |
| `NavRecetas` | 160 | `RECETAS` | `ic_recetas` | ActivateScreen → `Recetas` |
| `NavAlarmas` | 240 | `ALARMAS` | `ic_alarmas` | ActivateScreen → `Alarmas` |
| `NavCurvas` | 320 | `CURVAS` | `ic_curvas` | ActivateScreen → `Curvas` |
| `NavUsuario` | 400 | `USUARIO` | `ic_usuario` | ActivateScreen → `Usuario` |

**Cómo se hace cada botón (ejemplo `NavProceso`):**
1. **Tools → Elements → Button**, arrástralo a la barra.
2. Inspector → **Properties → Properties → General → Mode**: **Text** (o *Graphic and text* si importaste el icono; en ese caso *Graphic (Off)* = `ic_proceso`).
3. **Text** → escribe `PROCESO`. Fuente Tahoma 8 negrita, color `Texto`.
4. **Layout**: X 0, Y 244, W 80, H 28.
5. **Appearance**: *Background* `Barra`, *Border width* 0.
6. **Events → Click → `<Add function>` → Screens → ActivateScreen** → *Screen name*: elige `Proceso` → *Object number* `0`.
7. Repite con los demás. **Copiar y pegar** el botón y cambiar texto, X y la pantalla ahorra clics.

**Aviso en la pestaña de alarmas.** Circle `NavAlarmasPunto` `X 308, Y 248, W 9, H 9`, relleno `Rojo`, borde 0. **Animations → Visibility** → Tag `AlarmaActiva`, *Range* `1` – `1`, *Visible*. (Si no hay alarma, no se ve.)

**Qué debes ver:** 6 botones en fila que cubren los 480 px de ancho, sin huecos ni solapes (80 × 6 = 480).

### 3.5 Pestaña activa
En **cada pantalla** (no en la plantilla) copia un **Rectangle** `PestanaActiva` de `W 80, H 2, Y 244, X` = el X del botón de esa pantalla (Proceso 0, Ajustes 80, Recetas 160, Alarmas 240, Curvas 320, Usuario 400), relleno `Azul`, borde 0. Es el indicador de «dónde estoy».

### 3.6 Botón de tema (se termina en la parte D)
Reserva el hueco `X 422, Y 4, W 52, H 16` (ver D, paso 5). No pongas otro objeto ahí.

### 3.7 Comprobación de la plantilla
- Ningún objeto sale de los 480 × 272.
- Entre `ChipABB` (hasta x 400) y `LedAlarma` (406) y el hueco del tema (422) no hay solapes.
- **Guarda** (Ctrl+S).

---

## 4. Pantalla PROCESO

Doble clic en `Proceso`. El orden de creación (de abajo hacia arriba) evita tapar objetos: **fondo → cintas → cilindros → sensores → cajas → textos y mandos**. (Con *Order → Bring to front* sube lo que haga falta.)

### 4.1 Cabecera propia de la pantalla

| Name | Tipo | X | Y | W | H | Contenido | Estilo |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `Titulo` | Basic objects → **Text field** | 8 | 4 | 100 | 16 | `PROCESO` | Tahoma 10 negrita, `255,255,255`; **relleno transparente** (*Background* = el de la barra `11,17,25`) |
| `PestanaActiva` | Rectangle | 0 | 244 | 80 | 2 | — | relleno `Azul`, borde 0 |
| `EtapaPunto` | Circle | 30 | 35 | 7 | 7 | — | *Appearance* sobre `Etapa`: `0` `Gris` · `1–97` `Verde` · `98–99` `Rojo` |
| `EtapaTexto` | Elements → **Symbolic I/O field** | 42 | 32 | 270 | 12 | Output · *Text list* `Etapa_Texto` · *Tag* `Etapa` | Tahoma 8 negrita, `Texto`, fondo `Fondo`, sin borde |

**Qué debes ver:** «PROCESO» arriba a la izquierda, y bajo la cabecera una línea con un punto de color y el texto de la etapa (por ejemplo «Etapa 0 · Reposo»).

### 4.2 Cintas, flechas y motores (B1-1, B3-2)

**Cuerpos de las cintas** (Basic objects → **Rectangle**), relleno `Cinta`, borde `Borde`:

| Name | X | Y | W | H |
| --- | --- | --- | --- | --- |
| `Cinta1` | 30 | 75 | 165 | 22 |
| `Cinta3` | 208 | 75 | 132 | 22 |
| `Cinta2` | 30 | 150 | 310 | 22 |

**Flechas de avance** (Basic objects → **Text field**, un objeto por cinta, sin relleno propio: *Background* igual al de la cinta `34,45,62`, sin borde):

| Name | X | Y | W | H | Contenido |
| --- | --- | --- | --- | --- | --- |
| `Flechas1` | 44 | 77 | 144 | 18 | `›   ›   ›   ›   ›   ›   ›   ›` |
| `Flechas3` | 222 | 77 | 110 | 18 | `›   ›   ›   ›   ›   ›` |
| `Flechas2` | 44 | 152 | 286 | 18 | `›   ›   ›   ›   ›   ›   ›   ›   ›   ›   ›   ›   ›   ›` |

Texto: Tahoma 12 negrita. **Animations → Appearance** (color del texto, *Foreground color*): `Flechas1` tag `Q1_MA`: `0` → `74,92,120` (gris azulado), `1` → `Verde`; `Flechas3` tag `Q3_MC`; `Flechas2` tag `Q2_MB`.

**Motores** (Basic objects → **Text field** con el texto `M`, 16 × 16, relleno animado, borde `Borde`, texto blanco Tahoma 8 negrita centrado):

| Name | X | Y | Tag de la animación **Appearance** (*Background*) |
| --- | --- | --- | --- |
| `MotorMA` | 22 | 78 | `Q1_MA`: `0` `Gris` · `1` `Verde` |
| `MotorMC` | 332 | 78 | `Q3_MC`: `0` `Gris` · `1` `Verde` |
| `MotorMB` | 22 | 153 | `Q2_MB`: `0` `Gris` · `1` `Verde` |

**Etiquetas** (Text field, Tahoma 8 negrita, color `Texto`, fondo `Fondo`, sin borde, W según el texto):

| Texto | X | Y | W | H |
| --- | --- | --- | --- | --- |
| `Cinta 1 (MA)` | 80 | 62 | 62 | 11 |
| `Cinta 3 (MC)` | 275 | 62 | 62 | 11 |
| `Cinta 2 (MB)` | 60 | 137 | 62 | 11 |
| `MA` | 22 | 96 | 16 | 10 |
| `MC` | 332 | 96 | 16 | 10 |
| `MB` | 22 | 171 | 16 | 10 |

**Qué debes ver:** tres cintas con sus motores en gris y flechas grises. Al simular, el motor y las flechas de la cinta que corre se ponen verdes.

### 4.3 Sensores y electroválvulas (B3-1, B3-3, B3-4)

**Sensores** (Basic objects → **Circle**, 10 × 10, relleno `Fondo`, borde `Texto`, ancho 1):

| Name | X | Y | Etiqueta (Text field 8 negrita, 16 × 10) |
| --- | --- | --- | --- |
| `SensorP1` | 60 | 63 | `P1` en X 57, Y 52 |
| `SensorP2` | 160 | 63 | `P2` en X 157, Y 52 |
| `SensorP3` | 245 | 63 | `P3` en X 242, Y 52 |
| `SensorP4` | 145 | 174 | `P4` en X 142, Y 186 |
| `SensorP5` | 255 | 174 | `P5` en X 252, Y 186 |
| `SensorP6` | 295 | 174 | `P6` en X 292, Y 186 |

**Animations → Appearance** de cada sensor, tag `M_P1` … `M_P6`: *Range* `0` → *Background* `Fondo` (libre); `1` → `Verde` (detectando).

**Electroválvulas** (una por cilindro; Text field con `V`, 9 × 9, texto blanco Tahoma 8 negrita centrado, borde `Borde`):

| Name | X | Y | Tag **Appearance** (*Background*) |
| --- | --- | --- | --- |
| `EV_CX` | 46 | 119 | `Q6_CX`: `0` `Gris` · `1` `Verde` |
| `EV_CZ` | 211 | 100 | `Q5_CZ`: `0` `Gris` · `1` `Verde` |
| `EV_CW` | 334 | 119 | `Q4_CW`: `0` `Gris` · `1` `Verde` |

Rótulo `EV` pequeño (Text field Tahoma 8, color `Texto 2`) debajo de cada una: `EV_CX` en (50,130), `EV_CZ` en (215,111), `EV_CW` en (338,130) (10 × 10).

> **Colores de estado (B3-4):** verde = activo, gris = detenido, rojo = falla. Los motores y válvulas **nunca** se pintan de rojo por estar apagados.

### 4.4 Cilindros: el vástago sale y entra (B4-1 a B4-3, B4-5)

Los cilindros **no tienen finales de carrera**: el vástago se anima con la **orden** (`Q4`, `Q5`, `Q6`), no con una posición medida. Dilo así en la defensa.

**Cuerpos** (Rectangle, relleno `Campo`, borde `Azul`, ancho 1):

| Name | X | Y | W | H |
| --- | --- | --- | --- | --- |
| `CuerpoCZ` | 197 | 99 | 11 | 49 |
| `CuerpoCX` | 30 | 119 | 13 | 20 |
| `CuerpoCW` | 350 | 119 | 13 | 20 |

> `CuerpoCZ` termina en Y 148: **no toca** la cinta 3 (que acaba en Y 97) ni la cinta 2 (que empieza en Y 150). Así no hay objetos tapados (B1-5).

**Vástagos** (Rectangle, borde 0; **dos por cilindro**: retraído y extendido; cada uno con **Animations → Visibility**):

| Name | X | Y | W | H | Visibility: Tag, Range |
| --- | --- | --- | --- | --- | --- |
| `VastagoCZ_Retraido` | 199 | 101 | 7 | 12 | `Q5_CZ`, **0 – 0**, *Visible* |
| `VastagoCZ_Extendido` | 199 | 101 | 7 | 45 | `Q5_CZ`, **1 – 1**, *Visible* |
| `VastagoCX_Retraido` | 32 | 121 | 9 | 7 | `Q6_CX`, 0 – 0 |
| `VastagoCX_Extendido` | 32 | 121 | 9 | 16 | `Q6_CX`, 1 – 1 |
| `VastagoCW_Retraido` | 352 | 121 | 9 | 7 | `Q4_CW`, 0 – 0 |
| `VastagoCW_Extendido` | 352 | 121 | 9 | 16 | `Q4_CW`, 1 – 1 |

Relleno de los **retraídos**: `Gris`; de los **extendidos**: `Verde`.

**Cómo crear una Visibility:** selecciona el vástago → Inspector → **Animations → Display → Add new animation → Visibility** → *Tag* `Q5_CZ` → *Range* From `0` To `0` → *Visible* → ✔. Para el extendido: *From* `1` *To* `1`.

**Etiquetas de cilindro** (Text field Tahoma 8 negrita, color `Azul`): `CZ` en (197, 88), `CX` en (30, 108), `CW` en (350, 108), cada una 14 × 10.

**Qué debes ver:** tres cuerpos con el vástago corto en gris. Al activar `Q5_CZ` en PLCSIM, el vástago largo verde aparece y el corto desaparece.

### 4.5 La caja se desplaza según el paso (B4-4, B4-5)

Crea **9 cajas** (Rectangle 14 × 14, relleno `Negro caja`, borde `Texto`, ancho 1). Cada una lleva **Visibility** sobre `Etapa` con un rango; **solo una se ve a la vez**.

| Name | X | Y | Visibility: Range (Etapa) | Dónde está |
| --- | --- | --- | --- | --- |
| `Caja10` | 40 | 154 | 10 – 10 | inicio de cinta 2 |
| `Caja11` | 293 | 154 | 11 – 30 | en P6 (lectura) |
| `Caja31` | 322 | 79 | 31 – 32 | transferida por CW a cinta 3 |
| `Caja40` | 250 | 79 | 40 – 41 | en P3 (no seguro) |
| `Caja50` | 199 | 118 | 50 – 51 | en CZ (devuelta a cinta 2) |
| `Caja60` | 300 | 79 | 60 – 60 | cinta 3 camino a P2 |
| `Caja61` | 160 | 79 | 61 – 61 | en P2 |
| `Caja62` | 55 | 79 | 62 – 70 | en P1 / retiro manual |
| `Caja71` | 33 | 122 | 71 – 72 | CX la devuelve (cíclico) |

Las etapas **0, 98 y 99** no muestran caja. Las posiciones son aproximadas: **afínalas viendo tu mesa** moviendo X e Y.

> **Caja blanca:** la caja siempre se dibuja negra; el resultado real se lee en «Última lectura» (4.6). Si quieres, haz una segunda caja blanca con la misma visibilidad y una condición adicional con `Resultado`; no es obligatorio.

### 4.6 Información de proceso (B5-1 a B5-3) y robot

**Contadores** (cada tarjeta = Rectangle + rótulo + I/O field):

| Name | Tipo | X | Y | W | H | Contenido |
| --- | --- | --- | --- | --- | --- | --- |
| `TarjetaNegras` | Rectangle | 30 | 205 | 100 | 31 | relleno `Tarjeta`, borde `Borde` |
| `RotuloNegras` | Text field | 35 | 207 | 90 | 10 | `Negras` (Tahoma 8, `Texto 2`, centrado) |
| `CntNegras` | Elements → **I/O field** | 45 | 217 | 70 | 17 | Output · *Tag* `CntNegras` · *Format* Decimal · **3 dígitos** · 0 decimales · Tahoma 14 negrita · fondo `Tarjeta` · sin borde |
| `TarjetaBlancas` | Rectangle | 135 | 205 | 100 | 31 | igual |
| `RotuloBlancas` | Text field | 140 | 207 | 90 | 10 | `Blancas` |
| `CntBlancas` | I/O field | 150 | 217 | 70 | 17 | *Tag* `CntBlancas` |
| `TarjetaRecirc` | Rectangle | 240 | 205 | 100 | 31 | igual |
| `RotuloRecirc` | Text field | 245 | 207 | 90 | 10 | `Recirculaciones` |
| `CntRecirc` | I/O field | 255 | 217 | 70 | 17 | *Tag* `CntRecirc` |

**Última lectura:**

| Name | Tipo | X | Y | W | H | Contenido |
| --- | --- | --- | --- | --- | --- | --- |
| `TarjetaLectura` | Rectangle | 375 | 110 | 95 | 26 | relleno `Tarjeta`, borde `Borde` |
| `RotuloLectura` | Text field | 381 | 111 | 84 | 10 | `Última lectura` (8, `Texto 2`) |
| `ColorLectura` | Rectangle | 381 | 125 | 8 | 8 | **Appearance** sobre `Resultado`: `0` `Gris` · `1` `Negro caja` · `2` `Blanco caja` · `3` `Ámbar`; borde `Texto` |
| `Lectura` | Symbolic I/O field | 394 | 123 | 74 | 12 | Output · *Text list* `Resultado_Texto` · *Tag* `Resultado` · Tahoma 8 negrita |

**Robot ABB (estado y zona de CW):**

| Name | Tipo | X | Y | W | H | Contenido |
| --- | --- | --- | --- | --- | --- | --- |
| `TarjetaRobot` | Rectangle | 375 | 142 | 95 | 32 | relleno `Tarjeta`, borde `Ámbar` (2 px) |
| `RobotPuntoListo` | Circle | 380 | 147 | 7 | 7 | **Appearance** `RB_Listo`: `0` `Rojo` · `1` `Verde` |
| `RobotTexto` | Symbolic I/O field | 390 | 144 | 78 | 12 | Output · *Text list* `Robot_Texto` · *Tag* `RB_Listo` · Tahoma 8 negrita |
| `RobotPuntoZona` | Circle | 380 | 160 | 7 | 7 | **Appearance** `RB_FueraDeZona`: `0` `Ámbar` · `1` `Verde` |
| `ZonaTexto` | Symbolic I/O field | 390 | 157 | 78 | 12 | Output · *Text list* `Zona_Texto` · *Tag* `RB_FueraDeZona` · Tahoma 8 |

**Resumen de alarmas:**

| Name | Tipo | X | Y | W | H | Contenido / Animación |
| --- | --- | --- | --- | --- | --- | --- |
| `TarjetaAlarmas` | Rectangle | 350 | 178 | 120 | 58 | relleno `Tarjeta`, borde `Borde` |
| `RotuloAlarmas` | Text field | 356 | 180 | 60 | 9 | `ALARMAS` (8, `Texto 2`, negrita) |
| `LuzEmerg` | Circle | 356 | 192 | 6 | 6 | **Appearance** `AlarmaEmergencia`: `0` `Gris` · `1` `Rojo` |
| `TxtEmerg` | Text field | 365 | 190 | 100 | 9 | `Emergencia` |
| `LuzCom` | Circle | 356 | 201 | 6 | 6 | **Appearance** `AlarmaComunicacion`: `0` `Gris` · `1` `Rojo` |
| `TxtCom` | Text field | 365 | 199 | 100 | 9 | `Falla de comunicación` |
| `LuzVig` | Circle | 356 | 210 | 6 | 6 | **Appearance** `AlarmaVigilancia`: `0` `Gris` · `1` `Rojo` |
| `TxtVig` | Text field | 365 | 208 | 100 | 9 | `Vigilancia vencida` |
| `LuzRobot` | Circle | 356 | 219 | 6 | 6 | **Appearance** `AlarmaRobotSinRespuesta`: `0` `Gris` · `1` `Rojo` |
| `TxtRobot` | Text field | 365 | 217 | 100 | 9 | `Robot sin respuesta` |

(Los 4 textos: Tahoma 8, color `Texto`, fondo `Tarjeta`, sin borde.)

---

## 5. Mandos del operador (B2-2, B2-3, B2-4)

Todos en la pantalla `Proceso`. **Ningún mando escribe en `%I`**: el programa ya une `HMI_Marcha` con la entrada física con un OR en `FC_Entradas`.

### 5.1 Botón MARCHA

| Propiedad | Valor |
| --- | --- |
| Tipo / Name | **Elements → Button** / `BotonMarcha` |
| X, Y, W, H | `390, 30, 80, 22` |
| General → Mode | **Text** · Text `MARCHA` |
| Texto | Tahoma 10 negrita, `255,255,255` |
| Appearance | Background `Verde` · Border width 0 |
| **Events → Press** | `<Add function>` → **Edit bits → SetBit** → *Tag* `HMI_Marcha` |
| **Events → Release** | `<Add function>` → **Edit bits → ResetBit** → *Tag* `HMI_Marcha` (el **mismo**) |

**Prueba:** en el simulador, al pulsar, `"HMI".HMI_Marcha` pasa a TRUE; al soltar, a FALSE.

### 5.2 Selector de modo normal / cíclico

| Propiedad | Valor |
| --- | --- |
| Tipo / Name | **Elements → Switch** / `SwitchCiclico` |
| X, Y, W, H | `390, 56, 80, 22` |
| General → Format | **Switch with text** |
| General → Process → Tag | `HMI_Ciclico` |
| Text ON / Text OFF | `CÍCLICO ON` / `CÍCLICO OFF` |
| Colores | Background `Tarjeta` en OFF y `Azul` en ON (en *Appearance → Switch*: *Color ON* / *Color OFF* si los ofrece) |
| Texto | Tahoma 8 negrita, `Texto` |

**Prueba:** tocarlo cambia `"HMI".HMI_Ciclico` entre FALSE y TRUE y mantiene su estado. En el encabezado, `ChipModo` cambia entre NORMAL y CÍCLICO.

### 5.3 Botón RECONOCER

| Propiedad | Valor |
| --- | --- |
| Tipo / Name | **Elements → Button** / `BotonReconocer` |
| X, Y, W, H | `390, 82, 80, 22` |
| Texto | `RECONOCER` · Tahoma 10 negrita, color `0,0,0` |
| Appearance | Background `Ámbar` · Border width 0 |
| **Events → Press** | **SetBit** → `HMI_Reconocer` |
| **Events → Release** | **ResetBit** → `HMI_Reconocer` |

**Por qué Press/Release:** el programa necesita un **flanco nuevo** (subir y bajar) para cada reconocimiento; si el bit queda en TRUE sigue borrando alarmas.

### 5.4 Lo que NO se pone
No hay botón de paro ni seta en pantalla: la parada de emergencia es **física** (seta cableada). `HMI_ParoSim` no se enlaza.

---

## 6. Comprobación final de la pantalla Proceso

1. **Compilar** la HMI (barra superior → *Compile → Software*): 0 errores.
2. **Ningún objeto fuera** de los 480 × 272 ni tapando información: usa el botón **Layout / Align** de la barra superior para revisar, o mira que las columnas X + W de las tablas no superen 480 y Y + H no superen 244 (salvo la barra inferior).
3. **Guarda** (Ctrl+S).

Siguiente: [`05D_HMI_RESTO_DE_PANTALLAS.md`](05D_HMI_RESTO_DE_PANTALLAS.md).
