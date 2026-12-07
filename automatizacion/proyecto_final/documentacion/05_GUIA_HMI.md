# HMI de la mesa de clasificación de cajas – KTP400 Basic con modo claro/oscuro (sol y luna)

**Para qué es esta guía:** construir paso a paso, en TIA Portal V20, la HMI que pide el enunciado (§6) más extras para lucirte (curvas y usuarios), con un botón ☀ / 🌙 que cambia el tema.
**Equipo:** PLC_1 S7-1200 CPU 1212C + **KTP400 Basic PN (480 × 272 px)**, simulado con PLCSIM + *WinCC Runtime Simulation*.
**Lógica del PLC que ya tienes:** `Main` con `FC_Entradas` … `FC_Salidas`, `FB_Secuencia` (`DB_Secuencia`), `DB_Ajustes [DB1]`, `HMI [DB2]`, `DB_Robot [DB3]`, `DB_Alarmas [DB15]`. Catálogo completo: `06_CATALOGO_BLOQUES_Y_DB.md`.
**Diseño de partida:** `hmi/sinoptico_maqueta.svg` (el que ya estás usando). Los PNG de referencia están en `hmi/referencias/` y son ese mismo diseño con tema claro/oscuro, barra inferior y pantallas nuevas.

> ⚠️ **Reglas que no se discuten (vienen de tus guías de examen):**
> - **Pulsador momentáneo = `SetBit` en *Press* + `ResetBit` en *Release*** (así el PLC ve un flanco limpio).
> - **Interruptor = objeto *Switch*** o `InvertBit` en *Click*.
> - **Código de colores:** verde = en marcha, gris = detenido, **rojo solo = falla**.
> - **La HMI solo escribe en el DB `HMI`** (`HMI_Marcha`, `HMI_Ciclico`, `HMI_Reconocer`) y en `DB_Ajustes`. Nunca escribe en `Q`, `M_*` ni `Etapa`.
> - La seta y el paro **nunca** se protegen con contraseña.
> - Lo que falte se califica como incorrecto y lo extra no suma: primero cumple el enunciado (Pasos 3 a 5, 7 y 8), después los extras.

> ❓ **Confirma en TU TIA** (no pude abrir el KTP400 Basic de V20): que la caja de herramientas del panel ofrece *Trend view*, *Alarm view*, *User view* y las animaciones *Appearance* y *Visibility*. Si algún objeto no aparece, avísame y adapto ese paso.

---

## 0. Qué pide el enunciado y en qué paso se cumple

| Requisito (enunciado §6) | Dónde se cumple |
| --- | --- |
| Sinóptico con 3 cintas, 3 cilindros, 6 sensores y robot, con la disposición de la mesa | Paso 4.1 a 4.3 |
| Estados: sensores detectando/libre, motores en marcha/detenidos, electroválvulas energizadas o no | Paso 4.4 |
| Animación: vástago de cada cilindro sale y entra; la caja se desplaza según la etapa | Paso 4.5 y 4.6 |
| Etapa actual, resultado de la última lectura, contadores negras/blancas/recirculaciones | Paso 4.7 |
| Mandos: modo normal/cíclico y reconocer fallas | Paso 5 |
| Ajustes: tiempos de posicionamiento | Paso 7 |
| Alarmas: emergencia, falla de comunicación con el robot, vigilancia excedida | Paso 8 |
| Extra: modo claro/oscuro, curvas, usuarios | Pasos 6, 9 y 10 |

**Pantallas:** `Mesa`, `Ajustes`, `Alarmas`, `Curvas`, `Usuario` + `Plantilla`. Referencias visuales (carpeta `hmi/referencias/`):

| Pantalla | Oscuro | Claro |
| --- | --- | --- |
| Mesa (sinóptico) | `01_sinoptico_oscuro.png` | `01_sinoptico_claro.png` |
| Ajustes | `02_ajustes_oscuro.png` | `02_ajustes_claro.png` |
| Alarmas | `03_alarmas_oscuro.png` | `03_alarmas_claro.png` |
| Curvas | `04_curvas_oscuro.png` | `04_curvas_claro.png` |
| Usuario | `05_usuario_oscuro.png` | `05_usuario_claro.png` |
| Todas juntas | `00_resumen_todas_las_pantallas.png` | |

Cada PNG está a 960 × 544 (el doble del panel) para verse bien; en TIA todo es 480 × 272 y **las coordenadas de esta guía son del panel real**. Los SVG editables están en `hmi/referencias/svg/` y el script que los genera es `generar_mockups.py`.

---

## Paso 1 – PLC: dejar los datos visibles para la HMI

### 1.1 Variables que la HMI va a leer o escribir

| Para qué | Variable | Dónde está | Lee/escribe |
| --- | --- | --- | --- |
| Marcha | `"HMI".HMI_Marcha` | DB `HMI` [DB2] | escribe |
| Modo cíclico | `"HMI".HMI_Ciclico` | DB `HMI` | escribe |
| Reconocer | `"HMI".HMI_Reconocer` | DB `HMI` | escribe |
| Etapa | `"DB_Secuencia".Etapa` | instancia de `FB_Secuencia` | lee |
| Resultado última lectura | `"DB_Secuencia".Resultado` | idem | lee |
| Contadores | `"DB_Secuencia".CntNegras`, `.CntBlancas`, `.CntRecirc` | idem | lee |
| Motores y cilindros | `Q1_MA` … `Q6_CX` (`%Q0.0` a `%Q0.5`) | tabla de etiquetas | lee |
| Sensores | `M_P1` … `M_P6` (`%M100.0` a `%M100.5`) | tabla de etiquetas | lee |
| Robot listo | `"DB_Robot".RB_Listo` | DB_Robot | lee |
| Tiempos | `"DB_Ajustes".T_*` (9) | DB_Ajustes | lee y escribe |
| Alarmas | `"DB_HMI_Aux".Alarms` y `"DB_Alarmas".*` | DB nuevo (Paso 2) | lee |

> Los sensores se leen de las **imágenes `M_P*`** (no de `%I`) para que también funcionen cuando simulas en PLCSIM.

### 1.2 Marcar «accesible desde HMI»
1. Abre `FB_Secuencia` (interfaz) → en `Etapa`, `Resultado`, `CntNegras`, `CntBlancas` y `CntRecirc` marca **Accessible from HMI/OPC UA/Web API** y **Visible in HMI engineering** (columnas junto a *Retain*).
2. Haz lo mismo en las variables de `DB_Ajustes`, `HMI`, `DB_Robot` y `DB_Alarmas`.
3. Compila el PLC (clic en PLC_1 → **Compile → Software (only changes)**) y vuelve a cargar a PLCSIM si la simulación estaba corriendo.

---

## Paso 2 – PLC: un DB y un FC de ayuda (alarmas y curvas)

La *Discrete alarm* de un Basic Panel dispara con **un bit de una palabra** (Word/Int), pero tus alarmas son Bool sueltos en `DB_Alarmas`. Y la *Trend view* no grafica Bool. Por eso se crean un DB y un FC pequeños, **sin tocar tu lógica existente**.

### 2.1 DB `DB_HMI_Aux`
1. **Program blocks → Add new block → Data block** → Name `DB_HMI_Aux` → *Global DB* → OK.
2. Variables (marca *Accessible* y *Visible in HMI*):

| Name | Data type | Start value | Para qué |
| --- | --- | --- | --- |
| `Alarms` | Word | 16#0 | Trigger tag de las 3 alarmas discretas |
| `Trend_MA` | Int | 0 | copia 0/1 de `Q1_MA` para la curva |
| `Trend_MB` | Int | 0 | copia 0/1 de `Q2_MB` |
| `Trend_P6` | Int | 0 | copia 0/1 de `M_P6` |

### 2.2 FC `FC_HMI` (Ladder)
**Add new block → Function (FC)** → `FC_HMI` → Language **LAD** → OK. Sin interfaz.

```
Network 1 – Alarma emergencia → bit 8
      "DB_Alarmas".AlarmaEmergencia                    "DB_HMI_Aux".Alarms.%X8
 ├────────| |───────────────────────────────────────────( )──┤

Network 2 – Alarma falla de comunicación → bit 9
      "DB_Alarmas".AlarmaComunicacion                  "DB_HMI_Aux".Alarms.%X9
 ├────────| |───────────────────────────────────────────( )──┤

Network 3 – Alarma vigilancia excedida → bit 10
      "DB_Alarmas".AlarmaVigilancia                    "DB_HMI_Aux".Alarms.%X10
 ├────────| |───────────────────────────────────────────( )──┤

Network 4 – Curva de MA (rama NA)           Network 5 – Curva de MA (rama NC)
      Q1_MA     ┌─────────┐                       Q1_MA     ┌─────────┐
 ├────| |───────┤ MOVE    │                  ├────|/|───────┤ MOVE    │
                │ IN = 1  ├─ "DB_HMI_Aux".Trend_MA          │ IN = 0  ├─ "DB_HMI_Aux".Trend_MA
                └─────────┘                                 └─────────┘

Networks 6 y 7 – igual con Q2_MB y Trend_MB
Networks 8 y 9 – igual con M_P6 y Trend_P6
```
**Cómo escribir `Alarms.%X8`:** en el campo de la bobina escribe `"DB_HMI_Aux".Alarms.%X8` (acceso por *slice*). Si TIA lo marca en rojo, usa el selector de la bobina ▸ *DB_HMI_Aux* ▸ *Alarms* ▸ *%X8*.
**Cómo armar el MOVE:** contacto `Q1_MA` → `MOVE` con `IN` = `1` y `OUT1` = `"DB_HMI_Aux".Trend_MA`; en otra red, contacto NC y `IN` = `0`.

### 2.3 Llamarlo en `Main [OB1]`
Arrastra `FC_HMI` a una **red nueva al final** de `Main` (después de `FC_Alarmas`). Compila: **0 errores**. Carga a PLCSIM.

> Esto modifica el programa. Si prefieres no tocarlo hasta tener todo probado, salta este paso y avísame para adaptar las alarmas (Paso 8) y las curvas (Paso 9).

---

## Paso 3 – Proyecto HMI, pantallas y plantilla común

### 3.1 Agregar el panel
1. **Add new device → HMI → SIMATIC Basic Panel → 4" Display → KTP400 Basic PN** → versión más reciente que ofrezca TIA V20 → **OK**. Nómbralo `HMI_Mesa`.
2. En el asistente: **PLC connection** → *Browse* → `PLC_1`. **Screen layout:** quita cabecera y fecha (las haces tú en la plantilla). **Alarms:** desmarca. **System screens:** desmarca. **Buttons:** desmarca. **Finish.**
3. **Devices & networks** → *Network view*: comprueba que `HMI_Mesa` y `PLC_1` estén en la misma subred. IP del panel: una **libre** en la red del PLC (192.168.125.x; el PLC es .30), por ejemplo `192.168.125.40`. Confírmalo con el docente: la red del laboratorio es compartida.

### 3.2 Pantallas
Árbol → `HMI_Mesa → Screens → Add new screen`:

| Nombre | Para qué |
| --- | --- |
| `Plantilla` | Cabecera y barra inferior (se muestra en todas) |
| `Mesa` | Sinóptico (pantalla de inicio) |
| `Ajustes` | Tiempos |
| `Alarmas` | Vista de alarmas |
| `Curvas` | Tendencias |
| `Usuario` | Inicio/cierre de sesión |

**Runtime settings → General → Start screen** = `Mesa`. **Template** = `Plantilla`.

### 3.3 Plantilla (siempre visible, misma posición)
Pantalla `Plantilla`. Colores del tema **oscuro** (el claro se pone en el Paso 6).

| Objeto | Tipo | X | Y | W | H | Texto / contenido | Color fondo (oscuro) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `Fondo` | Rectangle | 0 | 0 | 480 | 272 | — | `20,27,38` |
| `Cabecera` | Rectangle | 0 | 0 | 480 | 24 | — | `11,17,25` |
| `Titulo` | Text field | 8 | 5 | 160 | 16 | `Mesa INDAEN · Clasificación` (Tahoma 10, negrita, blanco) | transparente |
| `ChipEtapa` | Symbolic I/O field | 168 | 5 | 108 | 14 | lista `Etapa_Texto` (Paso 4.7) | verde `46,204,113` |
| `ChipModo` | Symbolic I/O field | 280 | 5 | 62 | 14 | `Modo NORMAL` / `Modo CÍCLICO` (lista sobre `HMI_Ciclico`) | gris `107,122,144` |
| `ChipABB` | Symbolic I/O field | 346 | 5 | 52 | 14 | `ABB FALLA` / `ABB LISTO` (lista sobre `RB_Listo`) | rojo / verde |
| `LedAlarma` | Circle | 405 | 7 | 10 | 10 | — | gris; rojo intermitente con alarma |
| `BotonTema` | Switch | 422 | 4 | 52 | 16 | iconos ☀ / 🌙 (Paso 6) | — |
| `BarraNav` | Rectangle | 0 | 244 | 480 | 28 | — | `11,17,25` |
| `NavMesa` | Button | 0 | 244 | 96 | 28 | icono + `MESA` | — |
| `NavAjustes` | Button | 96 | 244 | 96 | 28 | icono + `AJUSTES` | — |
| `NavAlarmas` | Button | 192 | 244 | 96 | 28 | icono + `ALARMAS` | — |
| `NavCurvas` | Button | 288 | 244 | 96 | 28 | icono + `CURVAS` | — |
| `NavUsuario` | Button | 384 | 244 | 96 | 28 | icono + `USUARIO` | — |

**Cómo se hace cada botón de navegación:**
1. **Toolbox → Elements → Button** → arrástralo y ponle posición/tamaño en **Properties → Layout**.
2. **Properties → General → Mode:** *Graphic and text* (o solo texto si el icono no entra). *Text* = `MESA`.
3. **Events → Click → Add function → Screens → ActivateScreen** → *Screen name* = `Mesa`.
4. Repite cambiando texto y pantalla.

> Icono de cada botón: descárgalo de **Material Symbols / SVG Repo / Icons8** (Paso 12), conviértelo a **PNG 20 × 20 con fondo transparente** y cárgalo en **Graphics**. En el mockup: tabla (Mesa), engranaje (Ajustes), triángulo (Alarmas), curva (Curvas), persona (Usuario).

**Pestaña activa:** en cada pantalla, copia un rectángulo de acento (`63,169,245`, 96 × 2) en la posición del botón de esa sección (Y 244). En Basic no hay «botón activo» automático, por eso va en cada pantalla y no en la plantilla.

---

## Paso 4 – Pantalla MESA (sinóptico)

Coordenadas del panel (480 × 272), tomadas de `01_sinoptico_*.png`. Área libre de plantilla: Y 24 a 244.

### 4.1 Dibujo de la mesa

| Elemento | Objeto | X | Y | W | H |
| --- | --- | --- | --- | --- | --- |
| Cinta 1 (MA) | Rounded rectangle | 30 | 75 | 165 | 22 |
| Cinta 3 (MC) | Rounded rectangle | 208 | 75 | 132 | 22 |
| Cinta 2 (MB) | Rounded rectangle | 30 | 150 | 310 | 22 |
| Cilindro CZ (cuerpo) | Rounded rectangle | 197 | 65 | 11 | 110 |
| Cilindro CX (cuerpo) | Rounded rectangle | 30 | 119 | 13 | 20 |
| Cilindro CW (cuerpo) | Rounded rectangle | 350 | 119 | 13 | 20 |
| Motor MA | Circle | 22 | 78 | 16 | 16 |
| Motor MC | Circle | 332 | 78 | 16 | 16 |
| Motor MB | Circle | 22 | 153 | 16 | 16 |
| Sensores P1, P2, P3 | Circle | 60, 160, 245 | 63 | 10 | 10 |
| Sensores P4, P5, P6 | Circle | 145, 255, 295 | 174 | 10 | 10 |
| Robot ABB (tarjeta) | Rounded rectangle | 375 | 142 | 95 | 30 |

**Etiquetas (Text field, Tahoma 7, negrita):** `Cinta 1 (MA)` en (80, 66) · `Cinta 3 (MC)` en (275, 66) · `Cinta 2 (MB)` en (60, 141) · `CZ` en (197, 56) · `CX` en (30, 110) · `CW` en (350, 110) · `P1`…`P6` junto a cada sensor · `MA`, `MB`, `MC` bajo cada motor.

**Flechas de avance en las cintas:** una **Polyline** de 3 puntos (`-3,4`, `3,11`, `-3,18` relativos a su módulo), copiada cada 20 px a lo largo de la cinta. Si son demasiados objetos, usa **un solo PNG de la cinta con flechas** en dos versiones (gris y verde) y alterna con *Visibility*.

Fuente mínima legible a 40 cm: **7 px en negrita** para etiquetas, **9 a 11 px** para valores. Bordes de 1 px.

### 4.2 Botones de mando (derecha)

| Mando | Objeto | X | Y | W | H | Texto |
| --- | --- | --- | --- | --- | --- | --- |
| Marcha | Button | 390 | 30 | 80 | 22 | `MARCHA` |
| Modo cíclico | Switch | 390 | 56 | 80 | 22 | ON `CÍCLICO ON` / OFF `CÍCLICO OFF` |
| Reconocer | Button | 390 | 82 | 80 | 22 | `RECONOCER` |

Eventos y tags: **Paso 5**.

### 4.3 Estados de motores, cilindros y sensores
Todos con **Animations → Appearance → Type Range**, los dos estados definidos:

| Símbolo | Tag | Range 0 | Range 1 |
| --- | --- | --- | --- |
| Motor MA (círculo + flechas) | `Q1_MA` | **gris** `107,122,144` | **verde** `46,204,113` |
| Motor MB | `Q2_MB` | gris | verde |
| Motor MC | `Q3_MC` | gris | verde |
| Cilindro CW | `Q4_CW` | gris | verde |
| Cilindro CZ | `Q5_CZ` | gris | verde |
| Cilindro CX | `Q6_CX` | gris | verde |
| Sensor P1…P6 | `M_P1`…`M_P6` | sin relleno, borde del tema | **verde** |
| Robot ABB (punto superior) | `"DB_Robot".RB_Listo` | **rojo** | verde |
| Robot: zona de CW (punto inferior, texto `Fuera de zona (CW libre)` / `Robot en zona (CW bloqueado)`) | `"DB_Robot".RB_FueraDeZona` | **ámbar** (en zona) | verde (fuera de zona) |

Pasos para uno (ejemplo `Motor MB`):
1. Selecciona el círculo → **Properties → Animations → Appearance → Add new animation**.
2. **Tag** = `Q2_MB` · **Type** *Range*.
3. Fila 1: *Range* `0` → **Background color** gris. Fila 2: *Range* `1` → verde.
4. Repite copiando el objeto con su animación y cambiando solo el tag.

> ⚠️ **Rojo solo para falla.** Un motor parado es gris.

### 4.4 Animación de los cilindros (vástago entra y sale)
Los cilindros **no tienen finales de carrera**: la animación sigue la **orden** (`Q4`/`Q5`/`Q6`), no una posición medida. Dilo así en la presentación.

1. Dentro de cada cuerpo, dos rectángulos para el vástago. Ejemplo CZ: retraído `X 199, Y 67, W 7, H 12`; extendido `X 199, Y 67, W 7, H 106`.
2. A cada uno, **Animations → Visibility**:
   - Retraído: *Tag* `Q5_CZ`, *Range* `0 – 0`, *Visible*.
   - Extendido: *Tag* `Q5_CZ`, *Range* `1 – 1`, *Visible*.
3. CX y CW igual con `Q6_CX` y `Q4_CW` (vástagos horizontales: ancho 14, alto 8 retraído; alto 18 extendido).

### 4.5 La caja se desplaza según la etapa
Dibuja **9 cajas** (cuadrados 14 × 14, negro con borde claro). A cada una dale **Animations → Visibility** sobre `"DB_Secuencia".Etapa` con el rango indicado. Solo una se ve a la vez.

| Caja | Posición (X, Y) | Etapa visible | Dónde está |
| --- | --- | --- | --- |
| C1 | 40, 154 | 10 – 10 | inicio de cinta 2 |
| C2 | 293, 154 | 11 – 30 | en P6 (lectura) |
| C3 | 322, 79 | 31 – 32 | pasada por CW a cinta 3 |
| C4 | 250, 79 | 40 – 41 | en P3 (no seguro) |
| C5 | 199, 112 | 50 – 51 | en CZ (devuelta a cinta 2) |
| C6 | 300, 79 | 60 – 60 | cinta 3 camino a P2 |
| C7 | 160, 79 | 61 – 61 | en P2 |
| C8 | 55, 79 | 62 – 70 | en P1 / retiro manual |
| C9 | 33, 122 | 71 – 72 | CX la devuelve (cíclico) |

Las posiciones son aproximadas: ajústalas mirando tu mesa y la etapa real. Las etapas **0, 98 y 99** no muestran caja.

### 4.6 Indicadores de proceso

| Indicador | Objeto | X | Y | W | H | Tag / formato |
| --- | --- | --- | --- | --- | --- | --- |
| Contador negras | I/O field (Output) | 30 | 205 | 100 | 31 | `"DB_Secuencia".CntNegras` · Decimal · `999` |
| Contador blancas | I/O field | 135 | 205 | 100 | 31 | `"DB_Secuencia".CntBlancas` |
| Recirculaciones | I/O field | 240 | 205 | 100 | 31 | `"DB_Secuencia".CntRecirc` |
| Rótulos | Text field | sobre cada contador | — | — | — | `Negras`, `Blancas`, `Recirculaciones` (Tahoma 7) |
| Última lectura | Symbolic I/O field | 375 | 110 | 95 | 26 | `"DB_Secuencia".Resultado` con lista `Resultado_Texto` |
| Resumen de alarmas | Rounded rectangle + 3 círculos | 350 | 178 | 120 | 58 | Paso 8.4 |

**Listas de textos** (HMI → **Text and graphic lists → Text lists → Add new**, tipo *Value/Range*):

`Resultado_Texto`: `0` = `—`, `1` = `NEGRO`, `2` = `BLANCO`, `3` = `NO SEGURO`.

`Etapa_Texto` (ajusta si tus etapas difieren):

| Valor | Texto | Valor | Texto |
| --- | --- | --- | --- |
| 0 | Etapa 0 · Reposo | 41 | Etapa 41 · Esperando P3 |
| 10 | Etapa 10 · Avance a lectura | 50 | Etapa 50 · CZ devuelve |
| 11 | Etapa 11 · Posicionando | 51 | Etapa 51 · CZ regresa |
| 20 | Etapa 20 · Pidiendo lectura | 60 | Etapa 60 · Ruta blanca |
| 21 | Etapa 21 · Resultado recibido | 61 | Etapa 61 · Parando MC |
| 30 | Etapa 30 · Retira el robot | 62 | Etapa 62 · Parando MA |
| 31 | Etapa 31 · CW transfiere | 70 | Etapa 70 · Retiro manual |
| 32 | Etapa 32 · CW regresa | 71 | Etapa 71 · CX cíclico |
| 40 | Etapa 40 · Hacia P3 | 72 | Etapa 72 · CX regresa |
| 98 | EMERGENCIA | 99 | FALLA |

**Color del chip de etapa:** *Appearance* sobre `Etapa`: rango `0–97` verde, `98–99` **rojo**.

---

## Paso 5 – Mandos

Todos en la pantalla `Mesa`, con texto legible.

| Mando | Objeto | Texto | Eventos | Tag |
| --- | --- | --- | --- | --- |
| Marcha | Button (momentáneo) | `MARCHA` | **Press → `SetBit`** · **Release → `ResetBit`** | `"HMI".HMI_Marcha` |
| Modo cíclico | **Switch** (*Switch with text*) | ON `CÍCLICO ON` · OFF `CÍCLICO OFF` | (el Switch escribe solo) | `"HMI".HMI_Ciclico` |
| Reconocer | Button (momentáneo) | `RECONOCER` | **Press → `SetBit`** · **Release → `ResetBit`** | `"HMI".HMI_Reconocer` |

**Cómo poner Press y Release:** botón → **Events → Press → `<Add function>` → *Edit bits → SetBit*** → *Tag (Input/output)* = la variable. Luego **Events → Release → `<Add function>` → *Edit bits → ResetBit*** → **el mismo tag**.

**Colores:** `MARCHA` fondo verde `46,204,113`, texto blanco; `RECONOCER` fondo ámbar `245,166,35`, texto negro; `Cíclico` con perilla gris (OFF) o azul (ON), animada con *Appearance* sobre `HMI_Ciclico`.

**Sin seta en pantalla:** el enunciado exige la parada de emergencia física. `HMI_ParoSim` es solo de PLCSIM y **no** va en la HMI de la mesa.

---

## Paso 6 – Modo claro / oscuro (botón ☀ / 🌙)

### 6.1 Idea
Un bit **interno de la HMI** (no del PLC) llamado `Tema` decide el aspecto: `0` = oscuro (luna), `1` = claro (sol). Cada objeto «estático» (fondos, paneles, textos, cuerpos de cinta) lleva **una animación *Appearance* por rango sobre `Tema`** con dos colores. Los objetos de **estado** (motores, sensores, cilindros) ya usan *Appearance* sobre su propio tag y **no** cambian con el tema (un objeto solo admite una animación de apariencia por tag): por eso se eligieron colores de estado que se ven bien en los dos fondos.

### 6.2 Crear la variable
**HMI tags → Default tag table → Add new**: Name `Tema` · Data type **Bool** · Connection **`<Internal tag>`** · *Retain* ✔ (guarda la elección al reiniciar).

### 6.3 Botón sol/luna
1. En la plantilla, **Elements → Switch** → `X 422, Y 4, W 52, H 16` → *Format* **Switch with graphics** (o *Switch*) → *Process tag* `Tema`.
2. Gráficos (carpeta `hmi/referencias/iconos/`, 48 × 48, se reducen en el botón): OFF = `icono_luna_activo_oscuro.png`, ON = `icono_sol_activo_claro.png`. Importa en **Graphics → Graphics list**.
3. Si el Switch gráfico no deja escalar, usa un **Button** con **Events → Click → `InvertBit`** sobre `Tema` y un **Graphic I/O field** con lista de 2 imágenes (`0` luna, `1` sol).

Iconos disponibles: `icono_sol_activo_oscuro.png`, `icono_sol_inactivo_oscuro.png`, `icono_luna_activo_oscuro.png`, `icono_luna_inactivo_oscuro.png` y los mismos con `_claro`.

### 6.4 Tabla de colores por tema

| Elemento | Oscuro (`Tema` = 0) | Claro (`Tema` = 1) |
| --- | --- | --- |
| Fondo de pantalla | `20,27,38` | `238,242,247` |
| Cabecera y barra inferior | `11,17,25` | `31,59,90` |
| Tarjeta / panel | `30,39,53` | `255,255,255` |
| Campo de entrada | `40,51,70` | `227,233,241` |
| Borde | `56,71,95` | `180,192,208` |
| Texto principal | `232,238,246` | `27,38,53` |
| Texto secundario | `143,160,184` | `91,107,128` |
| Cinta (cuerpo) | `34,45,62` | `220,227,236` |
| Acento (selección, pestaña activa) | `63,169,245` | `30,120,214` |
| **Estado: marcha / OK** | `46,204,113` | (igual que oscuro; no se anima por tema) |
| **Estado: detenido** | `107,122,144` | (igual) |
| **Estado: advertencia** | `245,166,35` | (igual) |
| **Estado: falla / emergencia** | `231,76,60` | (igual) |

### 6.5 Cómo aplicar el tema a un objeto
1. Selecciona el objeto (por ejemplo el rectángulo `Fondo`).
2. **Properties → Animations → Appearance → Add new animation** → *Tag* `Tema` · *Type* **Range**.
3. Fila 1: *Range* `0` → **Background color** oscuro. Fila 2: *Range* `1` → **Background color** claro.
4. Para textos: lo mismo en **Foreground color**.
5. **Copia el objeto con su animación** para los demás del mismo color y cambia solo el contenido.

**Orden de trabajo (cada grupo, una sola vez):**
1. `Fondo` de la plantilla (afecta a todas las pantallas).
2. `Cabecera` y `BarraNav` de la plantilla y sus textos.
3. En cada pantalla: tarjetas, campos de entrada y textos.
4. Cuerpos de cinta y bordes del sinóptico.

> Si algo se queda del color viejo al cambiar el tema, le falta su animación.

### 6.6 Variante más corta (si te falta tiempo)
Aplica el tema **solo** a fondo, cabecera, barra inferior, tarjetas y textos principales. Deja cintas y bordes con un gris intermedio (`125,140,163`) que se vea bien en ambos fondos.

---

## Paso 7 – Pantalla AJUSTES (tiempos de posicionamiento)

Referencia: `02_ajustes_oscuro.png`.

1. Pantalla `Ajustes` → título `Ajustes de tiempos` (Text field, 11 px, `10, 33`).
2. **9 tarjetas** en cuadrícula 3 × 3: ancho 148, alto 53; X = 8, 164, 320; Y = 58, 117, 176.
3. Dentro de cada tarjeta: Text field con la descripción (7 px, negrita) en `X+8, Y+4`; **I/O field** en `X+8, Y+17` de `84 × 22`; Text field con el nombre del tag en `X+8, Y+41` (6 px, gris).
4. Cada **I/O field**: *Mode* **Input/output** · *Format* **Time** (o *Decimal* si tu versión no ofrece Time) · *Tag*:

| Tarjeta | Tag | Valor inicial | Rango sugerido |
| --- | --- | --- | --- |
| Espera en lectura | `"DB_Ajustes".T_Lectura` | 1 s | 0.2 – 30 s |
| Parada antes de CZ | `"DB_Ajustes".T_CZ` | 1 s | 0.2 – 30 s |
| Parada al final (P1) | `"DB_Ajustes".T_Fin` | 1 s | 0.2 – 30 s |
| Empuje de CW | `"DB_Ajustes".T_CW` | 1.5 s | 0.2 – 30 s |
| Empuje de CZ | `"DB_Ajustes".T_CZ_empuje` | 1.5 s | 0.2 – 30 s |
| Empuje de CX | `"DB_Ajustes".T_CX` | 1.5 s | 0.2 – 30 s |
| Retorno de cilindros | `"DB_Ajustes".T_Retorno` | 1 s | 0.2 – 30 s |
| Vigilancia por tramo | `"DB_Ajustes".T_Vigilancia` | 10 s | 1 – 120 s |
| Respuesta del robot | `"DB_Ajustes".T_Robot` | 15 s | 1 – 120 s |

5. **Los tres de posicionamiento** (`T_Lectura`, `T_CZ`, `T_Fin`) llevan **borde de acento** (2 px) y una insignia `POSICIÓN` (`X+98, Y+20`, 44 × 14).
6. **Límites:** en cada tag HMI → **Properties → Range** (mín./máx. de la tabla; si es `Time`, en milisegundos: 200 y 30000).
7. **Protección:** cada I/O field → **Properties → Security → Authorization** = `Parametros` (Paso 10.1).
8. Pie de pantalla: `Edición protegida: solo grupo Administrador.`

**Prueba:** inicia sesión como `admin`, cambia `T_Lectura` a 2 s → en PLCSIM, `"DB_Ajustes".T_Lectura` pasa a `T#2s`. Como `operador`, el campo no deja editar.

---

## Paso 8 – Pantalla ALARMAS

Referencia: `03_alarmas_oscuro.png`.

### 8.1 Alarmas discretas
**HMI alarms → Discrete alarms → Add new** (columna *Trigger tag* = `"DB_HMI_Aux".Alarms`; la columna *Trigger address* debe decir `Alarms.x8`, `.x9`, `.x10`):

| ID | Texto (formato «Equipo: causa») | Clase | Bit | Cómo provocarla |
| --- | --- | --- | --- | --- |
| 1 | `Seta: parada de emergencia activada` | **Errors** | **8** | en PLCSIM `I0.6` = FALSE |
| 2 | `ABB: falla de comunicación con el robot` | **Errors** | **9** | `RB_Listo` = FALSE en marcha, o sin respuesta en `T_Robot` |
| 3 | `Mesa: tiempo de vigilancia excedido` | **Errors** | **10** | no dar P6 en la etapa 10 durante `T_Vigilancia` |

> Los textos son los del enunciado (§6). Clase **Errors** porque exige acuse.

### 8.2 Vista
Pantalla `Alarmas` → **Controls → Alarm view** → `X 8, Y 46, W 464, H 150`.
**Properties → General:** *Current alarm states* · clases Errors y System · **Toolbar → Acknowledge** ✔. **No** protejas el visor ni el acuse.

### 8.3 Botón «RECONOCER ALARMAS»
Button `X 330, Y 200, W 142, H 30`, fondo ámbar. Eventos: **Press → `SetBit`** y **Release → `ResetBit`** sobre `"HMI".HMI_Reconocer` (acusa en el **PLC**) y además **Press → `AcknowledgeAlarm`** (acusa en la HMI). Los dos, para que se limpie en ambos lados.

### 8.4 Indicadores de alarma en plantilla y en Mesa
- `LedAlarma` (plantilla): *Appearance* sobre `"DB_Alarmas".AlarmaActiva`: `0` gris, `1` **rojo** con *Flashing* = *Standard*.
- Tarjeta `ALARMAS` de Mesa: 3 círculos con *Appearance* sobre `"DB_Alarmas".AlarmaEmergencia`, `.AlarmaComunicacion` y `.AlarmaVigilancia` (gris / rojo).
- `NavAlarmas`: círculo rojo con el número `1` y *Visibility* sobre `AlarmaActiva` (`1 – 1`, visible).

**Prueba:** provoca cada una → aparece en la vista y `LedAlarma` parpadea → **RECONOCER** → normaliza la causa → desaparece. (Con la causa activa, `FC_Alarmas` las mantiene.)

---

## Paso 9 – Pantalla CURVAS (extra)

Referencia: `04_curvas_oscuro.png`.

1. Pantalla `Curvas` → **Controls → Trend view** (no *f(x) trend view*) → `X 40, Y 46, W 312, H 168`.
2. **Properties → Trends**, 3 filas:

| Name (leyenda) | Color | Source (tag) | Ciclo | Eje |
| --- | --- | --- | --- | --- |
| `Etapa` | azul `63,169,245` | `"DB_Secuencia".Etapa` | **1 s** | Left |
| `MB (Q0.1)` | verde | `"DB_HMI_Aux".Trend_MB` | **1 s** | Right |
| `MA (Q0.0)` | ámbar | `"DB_HMI_Aux".Trend_MA` | **1 s** | Right |

3. **Left value axis:** *Automatic scaling* ✗ · Start **0** · End **100**.
4. **Right value axis:** ✔ mostrar · Start **0** · End **1**.
5. **Time axis:** ventana **2 min** (120 s).
6. **Table / Legend:** que se vea el nombre de cada curva y su valor.
7. Botón `PAUSA` (`X 378, Y 198, W 88, H 24`): *Toolbar* de la Trend view o eventos de pausa/arranque de tendencia.

**Prueba:** da marcha y mira cómo `Etapa` dibuja escalones y MB sube a 1.

---

## Paso 10 – USUARIO y permisos (extra)

Referencia: `05_usuario_oscuro.png`.

### 10.1 Grupos, permisos y usuarios (**Runtime user management**)
1. `HMI_Mesa → Runtime user management → User groups`: deja dos, con estos nombres exactos: `Administrador` y `Operador`.
2. **Authorizations:** agrega `Parametros` y activa:

| Permiso | Administrador | Operador |
| --- | --- | --- |
| User administration | ✔ | |
| Monitor | ✔ | ✔ |
| Operate | ✔ | ✔ |
| Parametros | ✔ | |

3. **Users:**

| Usuario | Contraseña | Grupo | Cierre automático |
| --- | --- | --- | --- |
| `admin` | la eliges tú | Administrador | ✔ 5 min |
| `operador` | la eliges tú | Operador | ✔ 5 min |

### 10.2 Qué se protege
| Objeto | Permiso |
| --- | --- |
| Los 9 campos de tiempo de Ajustes | `Parametros` |
| **MARCHA, RECONOCER, CÍCLICO, navegación, alarmas** | **ninguno** |
| **Cualquier paro de emergencia** | **nunca se protege** |

### 10.3 Pantalla
- Botón `INICIAR SESIÓN` (`X 122, Y 124, W 96, H 24`): **Click → `ShowLogonDialog`**.
- Botón `CERRAR SESIÓN` (`X 20, Y 124, W 96, H 24`): **Click → `Logoff`**.
- Nombre del usuario actual: **I/O field (Output)** con la variable del usuario activo de runtime (*Current user*) en `X 70, Y 70`.

---

## Paso 11 – Compilar, simular y revisión final

1. Compila la HMI (**Compile → Hardware and software**): **0 errores**.
2. Arranca **PLCSIM** con el programa cargado y en RUN. En TIA: `HMI_Mesa` → **Start runtime simulation**.
3. Prueba, en este orden:

| # | Qué probar | Resultado esperado |
| --- | --- | --- |
| 1 | Tocar ☀/🌙 | todo cambia de tema a la vez |
| 2 | `I0.6` = TRUE y **RECONOCER** | Etapa 0 · Reposo, LED gris |
| 3 | **MARCHA** | `Etapa 10` en el chip, MB verde |
| 4 | P6 en PLCSIM | sensor P6 verde, caja en P6 |
| 5 | `RB_ResBlanco` | caja pasa a CW y luego a la cinta 3 |
| 6 | Seguir P2 y P1 | cintas se paran, contador **Blancas** +1 |
| 7 | Cíclico ON | tras P1 y `T_Fin`, CX actúa y vuelve a empezar |
| 8 | `I0.6` = FALSE | `EMERGENCIA` en rojo, alarma 1, todo gris |
| 9 | No dar P6 | alarma 3 (vigilancia) y chip `FALLA` |
| 10 | Como `operador`, editar un tiempo | no deja; como `admin` sí |

4. **Guion de demostración (2 min):** tema oscuro → marcha → lectura → ruta blanca con contadores → cambiar a modo claro → emergencia → reconocer → ajustes como admin.

---

## Paso 12 – Dónde conseguir imágenes y recursos

Guarda lo que bajes en `hmi/recursos/` con la fuente y la licencia. Exporta a **PNG con fondo transparente** al tamaño final.

| Recurso | Para qué | Enlace |
| --- | --- | --- |
| Siemens HMI Template Suite | Estilo oficial de plantillas (barra de navegación, botones, iconos) | https://cache.industry.siemens.com/dl/files/767/91174767/att_1077830/v2/91174767_HMITemplateSuite_DOC_V4_en.pdf |
| Siemens, manual de Basic Panels | Qué admite el KTP400 Basic | https://cache.industry.siemens.com/dl/files/678/31032678/att_25338/v1/hmi_basic_panels_operating_instructions_en-US_en-US.pdf |
| Siemens SCE: Visualización con WinCC Basic KTP700 | Tutorial con capturas (aplica al KTP400) | https://www.automation.siemens.com/sce-static/learning-training-documents/tia-portal/visualization-s7-1200/sce-041-101-wincc-basic-ktp700-s7-1200-r1709-en.pdf |
| SVG Repo, Industry | Iconos de cinta, robot, válvula (SVG) | https://www.svgrepo.com/collection/industry-icon-collection/ |
| Icons8, Industrial | Iconos de sensores y robots | https://icons8.com/icon/set/industrial/small |
| Open Automation Software | Más de 600 imágenes de cintas y símbolos HMI | https://openautomationsoftware.com/downloads/manufacturing-symbols/ |
| Material Symbols (Google) | Iconos de navegación (home, settings, warning, show_chart, person, light_mode, dark_mode) | https://fonts.google.com/icons |
| Bibliotecas de TIA | *Libraries → Global libraries → Buttons and Switches / Graphics* | dentro del propio TIA |
| Inkscape / Figma | Editar los SVG de `hmi/referencias/svg/` | https://inkscape.org · https://www.figma.com |

Revisa la licencia antes de usar una imagen en la entrega (atribución, uso académico). Los símbolos de la biblioteca de TIA no tienen ese problema.

**SVG a PNG a tamaño exacto:** abre el SVG en Inkscape → *Archivo → Exportar PNG* → ancho 20 o 48 px → fondo transparente.

---

## Errores típicos

| Síntoma | Causa | Arreglo |
| --- | --- | --- |
| Las variables del PLC no aparecen al crear tags HMI | Variable sin «accesible desde HMI» | Paso 1.2 |
| La Trend view muestra la curva en rosa/sin datos | El tag es Bool | usar `Trend_MA`, `Trend_MB` (Paso 2) |
| La alarma no salta | Bit mal puesto o `Alarms` sin conexión | revisar *Trigger address* (`Alarms.x8`) |
| Marcha o Reconocer «se quedan pegados» | *Release* sin `ResetBit` | Paso 5 |
| Solo cambia el fondo con el tema | Faltan las animaciones por objeto | Paso 6.5 |
| Un motor pasa a rojo | Se usó rojo para «apagado» | gris para detenido, rojo solo falla |
| El panel real no conecta | IP/subred distinta del PLC o PROFINET sin nombre | misma subred y *Device name* asignado |
| Gráficos borrosos | PNG grandes escalados | exportar al tamaño final |
