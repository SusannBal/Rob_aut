> **AVISO 11-dic-2026:** nombres de salidas/entradas desactualizados. Vale la tabla de documentacion/13_HMI_INICIO_PARO_Y_NOMBRES_ACTUALES.md (Q4_CX=Q0.3, Q6_CW=Q0.5, Marcha I0.6, Seta I0.7).

# 05D · HMI, parte 4: Ajustes, Recetas, Alarmas, Curvas, Usuario, tema claro/oscuro y simulación

Requisito: partes A, B y C hechas. Los colores (`Fondo`, `Tarjeta`, `Campo`, `Borde`, `Texto`, `Texto 2`, `Verde`, `Gris`, `Ámbar`, `Rojo`, `Azul`) son los de la tabla de colores de [`05C`](05C_HMI_PLANTILLA_Y_PROCESO.md), apartado 1. La receta para llenar una ficha está en [`05_GUIA_HMI.md`](05_GUIA_HMI.md), apartado 2.1.

Pantallas de esta parte y rúbrica que cubren:

| Paso | Pantalla | Rúbrica |
| --- | --- | --- |
| 1 | `Ajustes` | **B1-2**, **B2-5** (temporizadores con unidad y límites) |
| 2 | `Recetas` | extra (inspirado en tu examen) |
| 3 | `Alarmas` | **B1-2**, **B5-4**, **B5-5** |
| 4 | `Curvas` | extra |
| 5 | `Usuario` y permisos | extra |
| 6 | Tema claro/oscuro | extra |
| 7 | Simulación y revisión | todo |

En **cada** pantalla de esta parte, crea primero estos dos objetos (igual que en `Proceso`): `Titulo` (Text field `X 8, Y 4, W 100, H 16`, Tahoma 10 negrita, `255,255,255`, fondo `11,17,25`) con el nombre de la pantalla en mayúsculas, y `PestanaActiva` (Rectangle `W 80, H 2, Y 244`, relleno `Azul`, borde 0) con X = **Ajustes 80, Recetas 160, Alarmas 240, Curvas 320, Usuario 400**. El **encabezado de pantalla** (`Titulo` visto abajo) es lo que pide B1-3 («título de la pantalla»).

---

## 1. Pantalla AJUSTES (temporizadores de posicionamiento)

Referencia: `02_ajustes_oscuro.png`. Doble clic en `Ajustes`.

### 1.1 Rótulos de la pantalla

| Name | Tipo | X | Y | W | H | Contenido |
| --- | --- | --- | --- | --- | --- | --- |
| `Titulo` | Text field | 8 | 4 | 100 | 16 | `AJUSTES` |
| `Subtitulo` | Text field | 10 | 30 | 300 | 14 | `Tiempos de ajuste` (Tahoma 10 negrita, `Texto`, fondo `Fondo`) |
| `Aviso` | Text field | 10 | 45 | 460 | 10 | `Toca un valor para editarlo. Unidad: milisegundos (ms). Solo el Administrador puede cambiarlos.` (8, `Texto 2`) |

### 1.2 Las 5 tarjetas de tiempos
Cuadrícula: columnas X = **8, 164, 320**; filas Y = **58, 122**. Tarjeta: **W 148, H 58**.

| Tarjeta | Col X | Fila Y | Título | Tag del I/O field | Límite (ms) | ¿Posicionamiento? |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 8 | 58 | `Espera en lectura` | `T_Lectura_ms` | 200 – 30000 | Sí |
| 2 | 164 | 58 | `Parada antes de CZ` | `T_CZ_ms` | 200 – 30000 | Sí |
| 3 | 320 | 58 | `Parada al final (P1)` | `T_Fin_ms` | 200 – 30000 | Sí |
| 4 | 8 | 122 | `Vigilancia por tramo` | `T_Vigilancia_ms` | 1000 – 120000 | No |
| 5 | 164 | 122 | `Respuesta del robot` | `T_Robot_ms` | 1000 – 120000 | No |

**Objetos de cada tarjeta** (con `X0, Y0` = la columna y fila de la tabla):

| Name (ejemplo tarjeta 1) | Tipo | X | Y | W | H | Contenido |
| --- | --- | --- | --- | --- | --- | --- |
| `Tarjeta1` | Rectangle | `X0` | `Y0` | 148 | 58 | relleno `Tarjeta`; borde `Azul` ancho 2 si es de posicionamiento, `Borde` ancho 1 si no |
| `Titulo1` | Text field | `X0`+8 | `Y0`+3 | 100 | 11 | el título (Tahoma 8 negrita, `Texto`, fondo `Tarjeta`) |
| `Valor1` | Elements → **I/O field** | `X0`+8 | `Y0`+17 | 76 | 24 | *Mode* **Input/output** · *Tag* el de la tabla · *Format* Decimal · **5 dígitos** · 0 decimales · Tahoma 14 negrita · fondo `Campo` · borde `Borde` |
| `Unidad1` | Text field | `X0`+88 | `Y0`+25 | 24 | 12 | `ms` (Tahoma 10, `Texto 2`) |
| `Rango1` | Text field | `X0`+8 | `Y0`+44 | 130 | 10 | el rango de la tabla, p. ej. `200 – 30000 ms` (8, `Texto 2`) |
| `Insignia1` | Text field | `X0`+100 | `Y0`+4 | 42 | 12 | `POSICIÓN` (8 negrita, blanco, fondo `Azul`), **solo en las tarjetas 1, 2 y 3** |

> **Texto de la unidad** y **límites mínimo y máximo** son exactamente lo que pide B2-5. Los límites ya los pusiste en el tag (Parte B, 2.3); en el I/O field puedes **confirmarlos**: Inspector → *Properties → General → Limits* (mínimo y máximo).

### 1.3 Protección
Cada `Valor1…5`: Inspector → **Properties → Security → Authorization** → `Parametros` (el grupo se crea en el paso 5).

### 1.4 Botón RESET CONTADORES (extra)

| Name | Tipo | X | Y | W | H | Contenido |
| --- | --- | --- | --- | --- | --- | --- |
| `TarjetaReset` | Rectangle | 320 | 122 | 148 | 58 | relleno `Tarjeta`, borde `Rojo` ancho 1 |
| `TituloReset` | Text field | 328 | 125 | 130 | 11 | `Contadores` (8 negrita) |
| `TextoReset` | Text field | 328 | 137 | 130 | 10 | `Negras, blancas y recirculaciones` (8, `Texto 2`) |
| `BotonReset` | Button | 328 | 152 | 132 | 22 | `RESET CONTADORES`, fondo `Rojo`, texto blanco |

Eventos de `BotonReset` → **Events → Click**, agrega **3 funciones**, una debajo de otra (`<Add function>` → **Edit tags → SetValue**):

| # | Tag | Value |
| --- | --- | --- |
| 1 | `CntNegras` | 0 |
| 2 | `CntBlancas` | 0 |
| 3 | `CntRecirc` | 0 |

*Security → Authorization* = `Parametros`. (Es el único lugar donde la HMI escribe en `DB_Secuencia`; funciona porque marcaste los contadores como escribibles en la parte A, 2.4b.)

### 1.5 Pie
`PiePagina` Text field `X 10, Y 232, W 460, H 10`: `Los cambios se guardan en el PLC al instante. Para varios valores a la vez usa la pantalla RECETAS.` (8, `Texto 2`).

### 1.6 Prueba
Simulación → entra como `admin` (paso 5) → cambia `T_Lectura_ms` a 2500 → en TIA, `"DB_Ajustes".T_Lectura` = `T#2s_500ms`. Intenta poner 100: **no lo acepta** (mínimo 200). Como `operador`, no te deja editar.

---

## 2. Pantalla RECETAS (extra)

Referencia: `03_recetas_oscuro.png`. **Confirma antes** que tu versión del KTP400 Basic tiene *Recipes* en el árbol de `HMI_Mesa`; si no, salta este paso.

### 2.1 Crear la receta
1. Árbol → `HMI_Mesa` → **Recipes** → doble clic en **Add new recipe**. Name `Recetas_Tiempos` · Display name `Recetas de tiempos`.
2. Pestaña **Elements** (5 filas; el **Display name** lleva la unidad):

| Name | Display name | Tag | Mín. | Máx. |
| --- | --- | --- | --- | --- |
| `T_Lectura_ms` | `Espera en lectura (ms)` | `T_Lectura_ms` | 200 | 30000 |
| `T_CZ_ms` | `Parada antes de CZ (ms)` | `T_CZ_ms` | 200 | 30000 |
| `T_Fin_ms` | `Parada al final P1 (ms)` | `T_Fin_ms` | 200 | 30000 |
| `T_Vigilancia_ms` | `Vigilancia por tramo (ms)` | `T_Vigilancia_ms` | 1000 | 120000 |
| `T_Robot_ms` | `Respuesta del robot (ms)` | `T_Robot_ms` | 1000 | 120000 |

3. Pestaña **Data records** (3 registros, con valores distintos):

| Registro | Espera lectura (ms) | Parada antes CZ (ms) | Parada final P1 (ms) | Vigilancia (ms) | Respuesta robot (ms) |
| --- | --- | --- | --- | --- | --- |
| `Normal` | 1000 | 1000 | 1000 | 10000 | 15000 |
| `Rapido` | 500 | 500 | 500 | 6000 | 8000 |
| `Prueba` | 3000 | 3000 | 3000 | 60000 | 60000 |

### 2.2 Pantalla `Recetas`

| Name | Tipo | X | Y | W | H | Contenido |
| --- | --- | --- | --- | --- | --- | --- |
| `Titulo` | Text field | 8 | 4 | 100 | 16 | `RECETAS` |
| `Subtitulo` | Text field | 10 | 30 | 300 | 14 | `Recetas de tiempos` |
| `VisorRecetas` | Controls → **Recipe view** | 8 | 46 | 464 | 192 | ver abajo |

Configuración del visor: Inspector → **Properties → General**: *Recipe* `Recetas_Tiempos` · *Display selection list* ✔ · *Recipe tag* y *Data record tag* **vacíos** · *Editing mode* ✔. **Toolbar**: marca **Save**, **Write to PLC** (cargar al PLC), **Read from PLC**, *Add data record*, *Save as*. **Security**: *Authorization* `Parametros`.

> En el PNG los tres botones (LEER DEL PLC, GUARDAR, CARGAR AL PLC) están dibujados como botones grandes para que se entienda; en TIA usa la **barra de herramientas del visor** (*Toolbar*). Si tu versión ofrece funciones de receta para botones, puedes hacerlos propios.

### 2.3 Prueba
Como `admin`: elige `Prueba` → **Write to PLC** → en TIA, `"HMI".T_Lectura_ms` = 3000 y, por `FC_HMI_Tiempos`, `"DB_Ajustes".T_Lectura` = `T#3s`. Elige `Rapido` → vuelve a 500. Cambia un valor en el visor → **Save** → cambia de registro y vuelve: conserva el valor. Con la mesa en marcha, el comportamiento **cambia visiblemente** (las paradas duran distinto).

---

## 3. Pantalla ALARMAS (B1-2, B5-4, B5-5)

Referencia: `04_alarmas_oscuro.png`. Doble clic en `Alarmas`.

### 3.1 Las 4 alarmas discretas (B5-4)
Árbol → `HMI_Mesa` → **HMI alarms** → doble clic en **Discrete alarms**. Cuatro filas (**Add new**):

| ID | Name | Alarm text («Equipo: causa») | Alarm class | Trigger tag | Trigger bit |
| --- | --- | --- | --- | --- | --- |
| 1 | `Alarma_Emergencia` | `Seta: parada de emergencia activada` | **Errors** | `Alarms` | **8** |
| 2 | `Alarma_Comunicacion` | `ABB: falla de comunicación con el robot` | **Errors** | `Alarms` | **9** |
| 3 | `Alarma_Vigilancia` | `Mesa: tiempo de vigilancia excedido` | **Errors** | `Alarms` | **10** |
| 4 | `Alarma_RobotSinRespuesta` | `ABB: sin respuesta a la lectura de color` | **Errors** | `Alarms` | **11** |

**Comprobación:** la columna *Trigger address* debe mostrar `Alarms.x8`, `Alarms.x9`, `Alarms.x10`, `Alarms.x11`. Si dice otra cosa, el bit está mal.

> Los textos siguen el formato **«Equipo: causa»** y son los que te piden el enunciado y la rúbrica. **Errors** porque exige acuse.

### 3.2 La pantalla

| Name | Tipo | X | Y | W | H | Contenido |
| --- | --- | --- | --- | --- | --- | --- |
| `Titulo` | Text field | 8 | 4 | 100 | 16 | `ALARMAS` |
| `Subtitulo` | Text field | 10 | 30 | 200 | 14 | `Alarmas` |
| `VisorAlarmas` | Controls → **Alarm view** | 8 | 46 | 464 | 150 | ver abajo |
| `BotonAcuse` | Button | 330 | 202 | 142 | 30 | `RECONOCER ALARMAS`, fondo `Ámbar`, texto negro Tahoma 10 negrita |
| `Pista` | Rectangle + Text field | 8 | 202 | 316 | 30 | relleno `Tarjeta`; texto `Para reanudar: reconocer y pulsar MARCHA` (Tahoma 8) |

**Visor (B5-5):** Inspector → **Properties → General** → *Alarm classes*: marca **Errors** y **System**; *Display*: alarmas actuales (**Current alarm states**), columnas *Time, Date, Status, Alarm text, Alarm class*. **Toolbar → Acknowledge** ✔ (botón de acuse integrado). **No** protejas el visor ni el acuse.

**Botón RECONOCER ALARMAS** (acusa en la HMI y en el PLC):
- **Events → Press → `<Add function>` → Edit bits → SetBit** → `HMI_Reconocer`
- **Events → Press** (segunda función) → **Alarms → AcknowledgeAlarm** → *Alarm*: `All` (o `Alarm_Emergencia`, etc.)
- **Events → Release → ResetBit** → `HMI_Reconocer`

### 3.3 Cómo provocar cada alarma (para la defensa)

| Alarma | Cómo provocarla |
| --- | --- |
| 1 Emergencia | Pulsar la seta (`I0.6` = 0) |
| 2 Comunicación | Perder `RB_Listo` con la mesa en marcha |
| 3 Vigilancia | No dar P6 en la etapa 10 hasta que venza `T_Vigilancia` |
| 4 Robot sin respuesta | Dar marcha y P6 y que el robot no responda en `T_Robot` |

**Prueba:** provoca → aparece en el visor y `LedAlarma` parpadea → **RECONOCER ALARMAS** → normaliza la causa → desaparece.

---

## 4. Pantalla CURVAS (extra)

Referencia: `05_curvas_oscuro.png`.

| Name | Tipo | X | Y | W | H | Contenido |
| --- | --- | --- | --- | --- | --- | --- |
| `Titulo` | Text field | 8 | 4 | 100 | 16 | `CURVAS` |
| `Subtitulo` | Text field | 10 | 30 | 300 | 14 | `Curvas (últimos 2 min)` |
| `VisorCurvas` | Controls → **Trend view** (**no** *f(x) trend view*) | 8 | 46 | 464 | 192 | ver abajo |

Configuración: Inspector → **Properties → Trends**. Tres filas:

| Name (leyenda) | Color | Tag | Ciclo | Eje |
| --- | --- | --- | --- | --- |
| `Etapa` | `Azul` | `Etapa` | **1 s** | Left |
| `MB (Q0.1)` | `Verde` | `Trend_MB` | **1 s** | Right |
| `MA (Q0.0)` | `Ámbar` | `Trend_MA` | **1 s** | Right |

- **Left value axis:** *Automatic scaling* ✗ · **Start 0 · End 99**.
- **Right value axis:** mostrar ✔ · **Start 0 · End 1**.
- **Time axis:** *Time range* **2 min** (120 s).
- **Table / Legend:** que se vea el nombre de cada curva (la «leyenda»).
- **Toolbar:** *Start/Stop* ✔.

**Prueba:** dar marcha: `Etapa` dibuja escalones; MB sube a 1 mientras corre la cinta 2.

---

## 5. Usuario y permisos (extra)

Referencia: `06_usuario_oscuro.png`.

### 5.1 Grupos, autorizaciones y usuarios
Árbol → `HMI_Mesa` → **Runtime user management** → pestaña **Groups**:

| Name | Display name |
| --- | --- |
| `Administrador` | Administrador |
| `Operador` | Operador |

Pestaña **Authorizations** → **Add new**: `Parametros`. Marca **Active**:

| Autorización | Administrador | Operador |
| --- | --- | --- |
| User administration | ✔ | |
| Monitor | ✔ | ✔ |
| Operate | ✔ | ✔ |
| Parametros | ✔ | |

Pestaña **Users** → **Add new**:

| User | Password | Group | Automatic logoff |
| --- | --- | --- | --- |
| `admin` | la eliges tú | Administrador | ✔ 5 min |
| `operador` | la eliges tú | Operador | ✔ 5 min |

### 5.2 Qué se protege (y qué **no**)

| Objeto | Authorization |
| --- | --- |
| `Valor1…5` (los 5 tiempos de Ajustes) | `Parametros` |
| `BotonReset` | `Parametros` |
| `VisorRecetas` | `Parametros` |
| **MARCHA, RECONOCER, CÍCLICO, navegación, visor y acuse de alarmas** | **ninguna** |

### 5.3 La pantalla `Usuario`

| Name | Tipo | X | Y | W | H | Contenido |
| --- | --- | --- | --- | --- | --- | --- |
| `Titulo` | Text field | 8 | 4 | 100 | 16 | `USUARIO` |
| `VisorUsuario` | Controls → **User view** | 236 | 48 | 236 | 110 | en *Properties → General* deja la vista simple |
| `BotonLogin` | Button | 122 | 124 | 96 | 24 | `INICIAR SESIÓN` → **Events → Click → Users → ShowLogonDialog** |
| `BotonLogout` | Button | 20 | 124 | 96 | 24 | `CERRAR SESIÓN` → **Events → Click → Users → Logoff** |

Nombre del usuario conectado: **I/O field** (Output) `X 70, Y 70, W 140, H 16` enlazado a la variable de sistema del **usuario activo** (en *Process → Tag* usa la variable del sistema `@...User` que ofrece TIA; si no está, deja solo la User view).

### 5.4 Prueba
Entrar como `operador`: puede operar y ver todo, pero **no edita tiempos, no resetea contadores y no carga recetas**. Entrar como `admin`: todo.

---

## 6. Modo claro / oscuro (botón ☀ / 🌙)

### 6.1 Idea
Una variable **interna de la HMI**, `Tema` (Bool), decide el aspecto: **0 = oscuro**, **1 = claro**. Cada objeto «estático» tiene una animación **Appearance sobre `Tema`** con los dos colores. **Un objeto solo admite una animación Appearance**: los objetos que ya tienen una por estado (`MotorXX`, sensores, flechas, válvulas, chips del encabezado, puntos de color) **conservan sus colores en los dos temas** (verde, gris, rojo y ámbar funcionan sobre ambos fondos). En el modo claro, las **cintas** quedan oscuras porque las flechas llevan su propia animación; es normal.

### 6.2 La variable
Ya la creaste en la parte B (`Tema`, Bool, `<Internal tag>`, *Retain* ✔).

### 6.3 El botón sol/luna
1. Plantilla → **Elements → Switch** → Name `SwitchTema` → `X 422, Y 4, W 52, H 16`.
2. **General → Format:** **Switch with graphics** (si no existe, usa *Switch* y pon un gráfico de fondo con la lista `Tema_Iconos`).
3. **General → Process → Tag:** `Tema`.
4. **Graphic (ON)** = `icono_sol_activo_claro` · **Graphic (OFF)** = `icono_luna_activo_oscuro` (los importaste en la parte B, 4.1).
5. Borde 0. Fondo transparente o `Barra`.

> Si el Switch gráfico no deja escalar el icono, usa un **Button** con **Events → Click → Edit bits → InvertBit → `Tema`**, y encima un **Graphic I/O field** (Output, lista `Tema_Iconos`, tag `Tema`) de 16 × 16.

### 6.4 Colores por tema

| Elemento | Oscuro (`Tema` = 0) | Claro (`Tema` = 1) |
| --- | --- | --- |
| `Fondo` (plantilla) | `20,27,38` | `238,242,247` |
| `Cabecera`, `BarraNav` | `11,17,25` | `31,59,90` |
| `Titulo` (en cada pantalla), fondo | `11,17,25` | `31,59,90` |
| `FechaHora` fondo | `34,44,60` | `52,80,112` |
| Tarjetas (`Tarjeta…`) fondo | `30,39,53` | `255,255,255` |
| Campos y I/O fields (`Campo`) fondo | `40,51,70` | `227,233,241` |
| Bordes | `56,71,95` | `180,192,208` |
| Textos principales (color de letra) | `232,238,246` | `27,38,53` |
| Textos secundarios (color de letra) | `143,160,184` | `91,107,128` |
| Fondo de los textos sueltos | = fondo de su tarjeta o de pantalla | = fondo claro correspondiente |

### 6.5 Cómo aplicar el tema a un objeto
1. Selecciona el objeto (ejemplo `Fondo`).
2. Inspector → **Animations → Display → Add new animation → Appearance**.
3. **Tag** = `Tema` · *Type* **Range**.
4. Fila 1: *Range* `0` – `0` → **Background color** = oscuro. Fila 2: *Range* `1` – `1` → **Background color** = claro.
5. En **textos**: lo mismo en *Foreground color* (color de letra) y en *Background color* (fondo del texto).
6. **Copia ese objeto con su animación** para los de la misma familia (Ctrl+C, Ctrl+V) y cambia solo el contenido y la posición.

**Orden recomendado:**
1. `Fondo`, `Cabecera`, `BarraNav`, `FechaHora` (plantilla).
2. En cada pantalla: `Titulo`, tarjetas, campos de entrada.
3. Textos principales y secundarios de cada pantalla.
4. Cuerpos de cilindro y otros rectángulos estáticos.

### 6.6 Variante corta (si te falta tiempo)
Aplica el tema solo a `Fondo`, `Cabecera`, `BarraNav`, las tarjetas y los textos principales. Es lo que más se nota.

### 6.7 Prueba
En el simulador, toca el botón: todo el fondo, tarjetas y letras cambian a la vez. Si algo se queda del color viejo, le falta su animación.

---

## 7. Simulación y revisión final

### 7.1 Arrancar
1. PLCSIM abierto con `PLC_1` en **RUN** y el programa cargado (con las partes A hechas).
2. En TIA, selecciona `HMI_Mesa` en el árbol → barra superior → **Start simulation** (o menú **Online → Simulation → Start**). Se abre la ventana de **WinCC Runtime** con la pantalla `Proceso`.
3. Si no conecta: revisa que el PLC simulado tenga la misma IP que en la conexión `HMI_Connection_1` y que la HMI esté **compilada** sin errores.

### 7.2 Tabla de pruebas de la HMI (casos de la defensa)

| # | Qué probar | Resultado esperado | Rúbrica / caso |
| --- | --- | --- | --- |
| 1 | Navegar con los 6 botones y volver a Proceso | cada pantalla se abre y se puede volver | B1-4 |
| 2 | Ver la fecha y hora | cambia cada segundo | B1-3 |
| 3 | `I0.6` = 1 y **RECONOCER** | `DETENIDO`, etapa 0 | B3-5, B2-3 |
| 4 | **MARCHA** | `EN MARCHA`, etapa 10, MB verde y flechas verdes | B3-2, E1 |
| 5 | P6 en PLCSIM | sensor P6 verde, caja en P6 | B3-1, B4-4 |
| 6 | `RB_ResNegro` | `Lectura` = NEGRO, contador negras +1 al terminar | B5-2, B5-3, E1 |
| 7 | `RB_ResBlanco`, `RB_FueraDeZona` = 1 | CW: vástago largo verde, EV verde; caja pasa a cinta 3 | B4-1, B3-3, E2 |
| 8 | Seguir P2 y P1 | MC y MA se paran, contador blancas +1 | E2 |
| 9 | Dos bits de resultado a la vez | `NO SEGURO`, CZ actúa, recirculaciones +1 | E3 |
| 10 | Switch **CÍCLICO** ON | `ChipModo` = CÍCLICO; CX devuelve la caja | B2-2, E4 |
| 11 | `I0.6` = 0 | `EMERGENCIA` en rojo, alarma 1, todo gris | B3-5, B5-4, E5 |
| 12 | Quitar `RB_Listo` en marcha | alarma 2 «ABB: falla de comunicación…» | B5-4 |
| 13 | No responder el robot hasta `T_Robot` | alarma 4 «ABB: sin respuesta…» | B5-4 |
| 14 | No dar P6 | alarma 3 «Mesa: tiempo de vigilancia…» | B5-4 |
| 15 | RECONOCER ALARMAS | alarmas limpias, sistema listo | B5-5 |
| 16 | Cambiar un tiempo en Ajustes (como admin) | el PLC usa el nuevo valor | B2-5 |
| 17 | Tocar ☀/🌙 | todo cambia de tema | extra |

### 7.3 Capturas para el informe
Con la simulación activa, una captura de cada pantalla en **oscuro y claro** (Windows: tecla **Win + Shift + S**). Para el informe (D3-4: «capturas explicadas»): pie de cada una explicando qué se ve, qué variable lo mueve y qué requisito cumple. Guarda en `hmi/capturas/`.

### 7.4 Revisión final
- Revisa la tabla de rúbrica de [`05_GUIA_HMI.md`](05_GUIA_HMI.md), apartado 1: marca cada indicador.
- **Ningún objeto** sale de la pantalla ni tapa a otro.
- Solo hay **rojo para falla/emergencia**.
- Los mandos son **Press SetBit / Release ResetBit** (Marcha y Reconocer) o *Switch* (Cíclico).
- La seta no está protegida (de hecho no existe en la pantalla).
- **Guarda y compila** la HMI.

### 7.5 Pasar al panel real (laboratorio)
1. Conecta el KTP400 al switch, en la misma subred que el PLC.
2. En el panel: **Control Panel → Transfer**, activa **Transfer Channel** (Ethernet) y pon la IP `192.168.125.40`.
3. En TIA: `HMI_Mesa` → **Download to device** → *PG/PC interface* `PN/IE`, *Start search*, selecciona el panel → **Load**.
4. Pregunta al docente si la IP está libre y cómo se carga (el panel y el PLC están en una red compartida).

---

## 8. Errores típicos

| Síntoma | Causa | Arreglo |
| --- | --- | --- |
| Las variables del PLC no aparecen al crear tags HMI | Falta «accesible desde HMI» | Parte A, 2.3 |
| La alarma no salta | Trigger bit mal (`x8` sin el tag correcto) o `Alarms` sin conexión | revisa *Trigger address* |
| Marcha o Reconocer «se quedan pegados» | *Release* sin `ResetBit` | Parte C, 5.1 |
| Solo cambia el fondo con el tema | Faltan animaciones por objeto | 6.5 |
| Un motor sale rojo | Rojo usado para «apagado» | gris para detenido, rojo solo falla |
| La Trend view no muestra curva | El tag es Bool | usar `Trend_MA`/`Trend_MB` (Parte A, 4) |
| El tiempo cambia pero el PLC no lo usa | `FC_HMI_Tiempos` no está en `Main` | Parte A, 5 |
| Cambias `DB_Ajustes` y vuelve al valor anterior | `FC_HMI_Tiempos` lo reescribe | edita `HMI.T_*_ms` |
| El panel real no conecta | IP/subred distinta del PLC | misma subred, *Transfer* activo |
| Gráficos borrosos | PNG grandes escalados | exportar al tamaño final |

---

## 9. Dónde conseguir imágenes y recursos

| Recurso | Para qué | Enlace |
| --- | --- | --- |
| Siemens HMI Template Suite | Estilo oficial de plantillas, botones, iconos | https://cache.industry.siemens.com/dl/files/767/91174767/att_1077830/v2/91174767_HMITemplateSuite_DOC_V4_en.pdf |
| Siemens, manual de Basic Panels | Qué admite el KTP400 Basic | https://cache.industry.siemens.com/dl/files/678/31032678/att_25338/v1/hmi_basic_panels_operating_instructions_en-US_en-US.pdf |
| Siemens SCE: WinCC Basic KTP700 | Tutorial con capturas (aplica al KTP400) | https://www.automation.siemens.com/sce-static/learning-training-documents/tia-portal/visualization-s7-1200/sce-041-101-wincc-basic-ktp700-s7-1200-r1709-en.pdf |
| Material Symbols (Google) | Iconos de navegación y de tema | https://fonts.google.com/icons |
| SVG Repo, Industry | Iconos de cinta, robot, válvula | https://www.svgrepo.com/collection/industry-icon-collection/ |
| Icons8, Industrial | Sensores y robots (revisa la licencia) | https://icons8.com/icon/set/industrial/small |
| Open Automation Software | +600 imágenes de cintas y símbolos | https://openautomationsoftware.com/downloads/manufacturing-symbols/ |
| Inkscape / Figma | Editar los SVG de `hmi/referencias/svg/` | https://inkscape.org · https://www.figma.com |

Revisa la licencia antes de usar una imagen en la entrega. Los símbolos de la biblioteca de TIA no tienen ese problema.
