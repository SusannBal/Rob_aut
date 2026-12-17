> **AVISO 11-dic-2026:** nombres de salidas/entradas desactualizados. Vale la tabla de documentacion/13_HMI_INICIO_PARO_Y_NOMBRES_ACTUALES.md (Q4_CX=Q0.3, Q6_CW=Q0.5, Marcha I0.6, Seta I0.7).

# 05B · HMI, parte 2: agregar el panel, variables, listas y pantallas

Requisito: la **parte A** hecha y probada (DB `HMI` ampliado, 4.ª alarma, 3 FC nuevos). Esto se hace con `HMI_Mesa` (el panel) dentro del mismo proyecto de TIA.

Cumple en la rúbrica: **B2 (1)** variables externas con el mismo tipo que en el PLC.

---

## 1. Agregar el panel KTP400 Basic

1. **Árbol del proyecto** → doble clic en **Add new device**.
2. En la ventana, botón **HMI** (arriba a la izquierda).
3. Abre **SIMATIC Basic Panel** → **4" Display** → selecciona **KTP400 Basic PN** (referencia `6AV2 123-2DB03-0AX0`). En **Version** deja la más reciente que ofrezca tu TIA V20.
4. En **Device name** escribe `HMI_Mesa`.
5. Deja marcada la casilla **Start device wizard** (abajo) → **OK**. Se abre el asistente (las páginas pueden llamarse un poco distinto):

| Página del asistente | Qué haces |
| --- | --- |
| **PLC connections** | Clic en **Browse** → selecciona `PLC_1` → **OK** (se crea `HMI_Connection_1`) |
| **Screen layout** | Resolución 480×272 (ya viene). **Desmarca** *Header*, *Date/Time*, *Logo* (la plantilla la haces tú) |
| **Alarms** | Desmarca todo (las alarmas las configuras tú) |
| **Screens** | Déjalo vacío; las pantallas las creas tú |
| **System screens** | Desmarca todo |
| **Buttons** | Desmarca todo |

6. **Finish.** En el árbol aparece `HMI_Mesa [KTP400 Basic PN]` con sus carpetas (*Screens, HMI tags, HMI alarms, Connections, Runtime settings…*).

### 1.0 Si agregaste el panel **sin** el asistente (no pasa nada)
El asistente solo ahorra pasos; el resultado es el mismo. Con el panel `HMI_Mesa` ya en el árbol, haz a mano lo que el asistente habría hecho:
1. **Conexión al PLC:** árbol → **Devices & networks** → **Network view**. Arrastra desde el puerto verde de `HMI_Mesa` hasta el puerto verde de `PLC_1` (se dibuja la línea *PN/IE_1*). Después, botón **Connections** (arriba a la izquierda de la vista) → elige **HMI connection** → clic en `HMI_Mesa` y arrastra hasta `PLC_1`. Aparece `HMI_Connection_1`. Compruébalo en `HMI_Mesa` → **Connections**.
2. **Pantallas y alarmas:** nada que hacer; las creas tú en la parte 5.
3. **Plantilla, encabezado y botones del asistente:** no los pusiste, que es lo que queremos (la plantilla la haces tú en la parte C).
4. Si al abrir `HMI_Mesa` → **Screens** ya hay una `Screen_1` o `Pantalla_1` vacía, déjala; la renombrarás a `Proceso` en 5.1.

### 1.1 Comprobar la red
1. Árbol → **Devices & networks** → doble clic. Vista **Network view**.
2. Deben verse `PLC_1` y `HMI_Mesa` unidos por una **línea verde** (*PN/IE_1*) y por una conexión HMI.
3. Doble clic en `HMI_Mesa` → pestaña **Device view** → clic en el puerto → Inspector → **Properties → General → PROFINET interface → Ethernet addresses**: **IP address** `192.168.125.40`, **Subnet mask** `255.255.255.0`. *(Confirma con el docente que esa IP esté libre; el PLC está en `192.168.125.30`.)*

---

## 2. Variables de la HMI (todas externas, enlazadas al PLC)

Árbol → `HMI_Mesa` → **HMI tags** → doble clic en **Default tag table**. Se abre una tabla con columnas: **Name, Data type, Connection, PLC name, PLC tag, Address, Access mode, Acquisition cycle…**

### 2.1 Cómo crear **una** variable (método de la celda)
1. En la primera fila vacía (`<Add new>`) haz clic en **Name** y escribe el nombre → Enter.
2. Clic en **Connection** → elige `HMI_Connection_1`.
3. Clic en **PLC tag** → aparece el botón `…` → clic → se abre un árbol: **PLC_1 → PLC tags** (tabla de etiquetas) o **PLC_1 → Program blocks → [el DB] →** la variable. Selecciónala → ✔.
4. TIA rellena solo **Data type** y **Address**. **No los cambies.**
5. **Acquisition cycle:** columna a la derecha; elige el de la tabla de abajo.

### 2.2 Lista completa (copia exactamente estos nombres)

**Mandos (la HMI escribe):**

| Name | PLC tag | Ciclo |
| --- | --- | --- |
| `HMI_Marcha` | `"HMI".HMI_Marcha` | 100 ms |
| `HMI_Ciclico` | `"HMI".HMI_Ciclico` | 500 ms |
| `HMI_Reconocer` | `"HMI".HMI_Reconocer` | 100 ms |

**Proceso (la HMI lee):**

| Name | PLC tag | Ciclo |
| --- | --- | --- |
| `Etapa` | `"DB_Secuencia".Etapa` | 500 ms |
| `Resultado` | `"DB_Secuencia".Resultado` | 500 ms |
| `CntNegras` | `"DB_Secuencia".CntNegras` | 1 s |
| `CntBlancas` | `"DB_Secuencia".CntBlancas` | 1 s |
| `CntRecirc` | `"DB_Secuencia".CntRecirc` | 1 s |
| `RB_Listo` | `"DB_Robot".RB_Listo` | 500 ms |
| `RB_FueraDeZona` | `"DB_Robot".RB_FueraDeZona` | 500 ms |

**Salidas Q (motores y electroválvulas de cilindros):**

| Name | PLC tag | Ciclo |
| --- | --- | --- |
| `Q1_MA` | `Q1_MA` (`%Q0.0`) | 500 ms |
| `Q2_MB` | `Q2_MB` (`%Q0.1`) | 500 ms |
| `Q3_MC` | `Q3_MC` (`%Q0.2`) | 500 ms |
| `Q4_CW` | `Q4_CW` (`%Q0.3`) | 500 ms |
| `Q5_CZ` | `Q5_CZ` (`%Q0.4`) | 500 ms |
| `Q6_CX` | `Q6_CX` (`%Q0.5`) | 500 ms |

**Sensores (imágenes de entrada):**

| Name | PLC tag | Ciclo |
| --- | --- | --- |
| `M_P1` … `M_P6` | `M_P1` … `M_P6` (`%M100.0` a `%M100.5`) | 500 ms |

**Alarmas (para los indicadores):**

| Name | PLC tag | Ciclo |
| --- | --- | --- |
| `Alarms` | `"HMI".Alarms` | 500 ms |
| `AlarmaActiva` | `"DB_Alarmas".AlarmaActiva` | 500 ms |
| `AlarmaEmergencia` | `"DB_Alarmas".AlarmaEmergencia` | 500 ms |
| `AlarmaComunicacion` | `"DB_Alarmas".AlarmaComunicacion` | 500 ms |
| `AlarmaVigilancia` | `"DB_Alarmas".AlarmaVigilancia` | 500 ms |
| `AlarmaRobotSinRespuesta` | `"DB_Alarmas".AlarmaRobotSinRespuesta` | 500 ms |

**Tiempos (la HMI lee y escribe):**

| Name | PLC tag | Ciclo | Mín. | Máx. |
| --- | --- | --- | --- | --- |
| `T_Lectura_ms` | `"HMI".T_Lectura_ms` | 1 s | 200 | 30000 |
| `T_CZ_ms` | `"HMI".T_CZ_ms` | 1 s | 200 | 30000 |
| `T_Fin_ms` | `"HMI".T_Fin_ms` | 1 s | 200 | 30000 |
| `T_Vigilancia_ms` | `"HMI".T_Vigilancia_ms` | 1 s | 1000 | 120000 |
| `T_Robot_ms` | `"HMI".T_Robot_ms` | 1 s | 1000 | 120000 |

**Curvas:**

| Name | PLC tag | Ciclo |
| --- | --- | --- |
| `Trend_MA` | `"HMI".Trend_MA` | 1 s |
| `Trend_MB` | `"HMI".Trend_MB` | 1 s |
| `Trend_P6` | `"HMI".Trend_P6` | 1 s |

**Interna de la HMI (no del PLC):**

| Name | Data type | Connection | Retain | Para qué |
| --- | --- | --- | --- | --- |
| `Tema` | `Bool` | **`<Internal tag>`** | ✔ | Modo claro (1) / oscuro (0). Es una función propia de la pantalla; no la lee el PLC |

### 2.3 Límites mínimo y máximo de los 5 tiempos (rúbrica B2-5)
Para cada tag de **Tiempos**: clic en la fila → Inspector → **Properties → Properties → Range** (o *Limits*) → **Use range** ✔ → *Minimum value* y *Maximum value* de la tabla de arriba.

### 2.4 Comprobación
La tabla debe tener **37 variables**: 3 mandos + 7 proceso + 6 salidas Q + 6 sensores + 6 alarmas + 5 tiempos + 3 curvas + 1 interna (`Tema`). Ninguna debe tener la columna **Connection** vacía salvo `Tema`. **Compila la HMI** (barra superior → **Compile → Software**): 0 errores.

---

## 3. Listas de textos (para mostrar texto en vez de números)

Árbol → `HMI_Mesa` → **Text and graphic lists** → doble clic en **Text lists**. Abre la tabla. Para cada lista: fila `<Add new>` → *Name* → *Selection* **Value/Range** → en la tabla de abajo agregas entradas (*Default* + valores).

### 3.1 `Etapa_Texto`

| Value (From – To) | Text |
| --- | --- |
| 0 | `Etapa 0 · Reposo` |
| 10 | `Etapa 10 · Avance a lectura` |
| 11 | `Etapa 11 · Posicionando en lectura` |
| 20 | `Etapa 20 · Pidiendo lectura al robot` |
| 21 | `Etapa 21 · Resultado recibido` |
| 30 | `Etapa 30 · El robot retira la caja` |
| 31 | `Etapa 31 · CW transfiere` |
| 32 | `Etapa 32 · CW regresa` |
| 40 | `Etapa 40 · Hacia P3 (recirculación)` |
| 41 | `Etapa 41 · Esperando P3` |
| 50 | `Etapa 50 · CZ devuelve la caja` |
| 51 | `Etapa 51 · CZ regresa` |
| 60 | `Etapa 60 · Ruta blanca` |
| 61 | `Etapa 61 · MC se detiene en P2` |
| 62 | `Etapa 62 · MA se detiene en P1` |
| 70 | `Etapa 70 · Retiro manual` |
| 71 | `Etapa 71 · CX devuelve (cíclico)` |
| 72 | `Etapa 72 · CX regresa` |
| 98 | `EMERGENCIA` |
| 99 | `FALLA` |

(Las etapas son las de tu `FB_Secuencia`. Si alguna no existe, quítala.) **Default:** `Etapa ?`.

### 3.2 `Estado_Texto` (indicador del estado general, B3-5)
Selection **Value/Range** y entradas con **rango** (From – To):

| From | To | Text |
| --- | --- | --- |
| 0 | 0 | `DETENIDO` |
| 1 | 97 | `EN MARCHA` |
| 98 | 98 | `EMERGENCIA` |
| 99 | 99 | `FALLA` |

### 3.3 Otras listas (todas *Value/Range*)

| Lista | Value → Text |
| --- | --- |
| `Resultado_Texto` | 0 → `—` · 1 → `NEGRO` · 2 → `BLANCO` · 3 → `NO SEGURO` |
| `Modo_Texto` | 0 → `NORMAL` · 1 → `CÍCLICO` |
| `ABB_Texto` | 0 → `ABB FALLA` · 1 → `ABB OK` |
| `Zona_Texto` | 0 → `Robot en zona (CW bloqueado)` · 1 → `Fuera de zona (CW libre)` |
| `Robot_Texto` | 0 → `Robot ABB · no listo` · 1 → `Robot ABB · listo` |

---

## 4. Gráficos (iconos) que vas a importar

Árbol → `HMI_Mesa` → **Text and graphic lists** → **Graphic lists** → doble clic.

### 4.1 Importar los PNG de los iconos
1. Árbol → `HMI_Mesa` → **Graphics** (si no existe la carpeta, usa el panel **Libraries** a la derecha → *Project library → Graphics*).
2. Clic derecho → **Add new graphic** → selecciona `hmi/referencias/iconos/icono_sol_activo_claro.png` y `icono_luna_activo_oscuro.png` (y los demás `…_inactivo_…` si los quieres).

### 4.2 Lista de gráficos `Tema_Iconos`
**Graphic lists → Add new**: Name `Tema_Iconos` · Selection **Value/Range**. Entradas: `0` → `icono_luna_activo_oscuro`; `1` → `icono_sol_activo_claro`. (Se usa en el Paso 5 de la parte D.)

### 4.3 Iconos de la barra inferior
Descarga de **Material Symbols** (https://fonts.google.com/icons) estos 6: `dashboard`, `tune`, `description`, `warning`, `show_chart`, `person`. Expórtalos a **PNG de 20 × 20 px, fondo transparente** (con Inkscape: *Archivo → Exportar PNG*, ancho 20). Impórtalos igual que en 4.1 con los nombres `ic_proceso`, `ic_ajustes`, `ic_recetas`, `ic_alarmas`, `ic_curvas`, `ic_usuario`.
*(Si no quieres descargarlos, usa botones solo con texto; no es requisito de la rúbrica.)*

---

## 5. Pantallas, plantilla y pantalla de inicio

### 5.1 Crear las 6 pantallas
Árbol → `HMI_Mesa` → **Screens** → doble clic en **Add new screen**. Se agrega `Screen_1`. Cámbiale el nombre: clic en ella → **F2** → escribe el nombre → Enter. Repite hasta tener:

`Proceso` · `Ajustes` · `Recetas` · `Alarmas` · `Curvas` · `Usuario`

Además, en **Screens** debe existir **Template** (la plantilla; TIA ya la trae). Renómbrala `Plantilla`.

### 5.2 Que todas usen la plantilla
Para cada pantalla: clic en el nombre → Inspector → **Properties → Properties → General** → marca **Use template** (por defecto ya viene marcada).

### 5.3 Pantalla de inicio
Árbol → `HMI_Mesa` → **Runtime settings** → doble clic en **General**. En **Start screen** elige `Proceso`.

### 5.4 Guardar
Barra superior → **Save project** (icono de disquete) o **Ctrl + S**.

Siguiente: [`05C_HMI_PLANTILLA_Y_PROCESO.md`](05C_HMI_PLANTILLA_Y_PROCESO.md).
