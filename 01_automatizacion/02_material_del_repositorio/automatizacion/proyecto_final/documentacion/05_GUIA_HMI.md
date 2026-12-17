# Guía de la HMI (KTP400 Basic, modo claro/oscuro): índice, mapa de TIA y rúbrica

La guía está dividida en 4 partes que se hacen **en este orden**:

| Parte | Archivo | Qué haces | Dónde |
| --- | --- | --- | --- |
| A | [`05A_HMI_PLC_DB_Y_FC.md`](05A_HMI_PLC_DB_Y_FC.md) | DB `HMI`, 4.ª alarma, 3 FC nuevos y llamarlos en `Main` | PLC_1 |
| B | [`05B_HMI_PROYECTO_Y_VARIABLES.md`](05B_HMI_PROYECTO_Y_VARIABLES.md) | Agregar el panel, variables HMI, listas de textos y gráficos | HMI_Mesa |
| C | [`05C_HMI_PLANTILLA_Y_PROCESO.md`](05C_HMI_PLANTILLA_Y_PROCESO.md) | Plantilla común y pantalla **Proceso** (sinóptico, mandos, estados, animaciones) | HMI_Mesa |
| D | [`05D_HMI_RESTO_DE_PANTALLAS.md`](05D_HMI_RESTO_DE_PANTALLAS.md) | Ajustes, Recetas, Alarmas, Curvas, Usuario, tema claro/oscuro, simulación | HMI_Mesa |

Referencias visuales: [`hmi/referencias/`](../hmi/referencias/) (los PNG que debes copiar). Los SVG editables están en `hmi/referencias/svg/` y el script `generar_mockups.py` los regenera.

---

## 1. Qué se evalúa de la HMI (rúbrica B del proyecto, 10 pts)

Cada criterio vale 2 pts y tiene **5 indicadores**; el nivel depende de cuántos se cumplen **por completo** (5 = 100 %, 4 = 75 %, 2–3 = 50 %, 0–1 = 0 %). Abajo, dónde se cumple cada indicador:

| Criterio | Indicador de la rúbrica | Dónde (parte, paso) |
| --- | --- | --- |
| **B1 Sinóptico y pantallas** | (1) Sinóptico con la disposición física: 3 cintas, 3 cilindros, 6 sensores y robot | C, 4.1 |
| | (2) Al menos 3 pantallas: **Proceso, Ajustes y Alarmas** (la guía hace 6) | B 3, C, D |
| | (3) Plantilla común con **título, fecha/hora y navegación** | C, 3 |
| | (4) Se llega a todas las pantallas y se vuelve desde cada una | C, 3.5 |
| | (5) Ningún objeto fuera de la pantalla ni tapando a otro | C, 3 y 4 (coordenadas exactas) |
| **B2 Variables y mandos** | (1) Variables externas con el mismo tipo que en el PLC | B, 2 |
| | (2) Selector de modo normal/cíclico | C, 5.2 |
| | (3) Botón de reconocimiento de fallas | C, 5.3 |
| | (4) La HMI no escribe en `%I` (bits de DB en OR con la entrada física) | ya hecho en `FC_Entradas`; C, 5.1 |
| | (5) Ajuste de temporizadores con unidad y límites mín./máx. | D, 1 (Ajustes) |
| **B3 Estados y colores** | (1) Los 6 sensores cambian de color | C, 4.3 |
| | (2) Los 3 motores cambian de color | C, 4.3 |
| | (3) Las 3 electroválvulas cambian de color | C, 4.3 (símbolos «V» junto a cada cilindro) |
| | (4) Verde activo, gris detenido, rojo falla | C, 4.3 |
| | (5) **Indicador del estado general del sistema** (EN MARCHA / DETENIDO / FALLA / EMERGENCIA) | C, 3.3 (chip del encabezado) |
| **B4 Animaciones** | (1) a (3) Los vástagos de CW, CZ y CX salen y entran | C, 4.4 |
| | (4) La caja se desplaza según el paso activo de la secuencia | C, 4.5 |
| | (5) Al menos 2 animaciones de visibilidad | C, 4.4 y 4.5 (son visibilidades) |
| **B5 Información y alarmas** | (1) Paso actual de la secuencia | C, 4.6 |
| | (2) Resultado de la última lectura | C, 4.6 |
| | (3) Contadores de negras, blancas y recirculaciones | C, 4.6 |
| | (4) **4 alarmas** (emergencia, comunicación con el robot, vigilancia, robot sin respuesta) con texto «Equipo: causa» | A 2b y 3; D, 3 |
| | (5) Visor de alarmas con acuse | D, 3 |

**Además (defensa, casos E1 a E5 y preguntas del área HMI):** el operador usa el HMI para marcha, modo cíclico y ajuste de tiempos; en E5 el HMI debe avisar de la emergencia. Los pasos de la guía cubren eso.

**Extras que incluye la guía** (inspirados en la rúbrica de tu examen de HMI, no obligatorios para el proyecto): **Recetas** (5 tiempos, 3 registros), **Curvas** (tendencias), **Usuario** (Operador/Administrador), **reset de contadores** y el **botón sol/luna**. Si te falta tiempo, no los hagas y asegura primero B1 a B5.

---

## 2. Mapa de la ventana de TIA Portal (dónde está cada cosa)

Cuando abres una pantalla de la HMI, TIA muestra **cinco zonas**. Te digo siempre «zona» + nombre:

| Zona | Dónde está | Qué se hace ahí |
| --- | --- | --- |
| **Árbol del proyecto** | Columna izquierda | Abrir bloques y pantallas (doble clic), agregar dispositivos, crear variables |
| **Área de trabajo** | Centro | El dibujo de la pantalla. Aquí arrastras y mueves objetos |
| **Panel de herramientas (Toolbox)** | Derecha, pestaña **Tools** | Objetos para arrastrar: *Basic objects, Elements, Controls, Graphics* |
| **Inspector (Properties)** | Franja de abajo | Con un objeto seleccionado, las pestañas **Properties / Animations / Events / Texts** |
| **Barra de herramientas** | Arriba | Compilar, cargar, guardar, simulación |

### 2.1 Cómo se llena una «ficha» de objeto
Para **cada objeto** de esta guía haces lo mismo, y yo te doy los valores:

1. **Arrastrar.** Del panel de herramientas (*Tools*, derecha) arrastra el objeto al área de trabajo y suéltalo.
2. **Posición y tamaño.** Selecciona el objeto → Inspector → **Properties → Properties → Layout** → escribe **X**, **Y**, **Width**, **Height** (en píxeles del panel). Pulsa Enter después de cada valor.
3. **Colores.** Inspector → **Properties → Properties → Appearance**: *Background color* (relleno), *Border color* (borde), *Border width* (grosor del borde). Para el color: clic en la muestra → elige *Color picker / More colors* y escribe los valores **R, G, B** de la tabla.
4. **Texto.** Inspector → **Properties → Properties → Text format** (fuente y tamaño, alineación) y **Text** (contenido). En los *Text field* el contenido se escribe haciendo doble clic sobre el objeto.
5. **Animaciones.** Inspector → pestaña **Animations** → **Display** → **Add new animation** → *Appearance* o *Visibility*. Defines el **Tag** y la tabla de rangos.
6. **Eventos.** Inspector → pestaña **Events** → **Press / Release / Click** → `<Add function>` → eliges la función y rellenas sus parámetros.
7. **Nombre del objeto.** Inspector → **Properties → Properties → General → Name** (para que luego lo encuentres en la lista de objetos).

**Qué debes ver al terminar cada objeto:** el objeto en el sitio indicado, con su color y sin nada solapado.

### 2.2 Formato de color
Siempre se da como **R,G,B** (ejemplo `20,27,38` = fondo oscuro). Si el selector de TIA pide hexadecimal, usa estas equivalencias: `#141B26` = `20,27,38`.

### 2.3 Si algo del menú no existe en tu versión
No pude abrir el KTP400 Basic en tu TIA V20: los nombres de menú de la HMI los tomé de los manuales de WinCC Basic y de tus guías (Ej6 y Ej34, de RT Advanced). Si un nombre no coincide o un objeto no existe, **dímelo y lo corrijo** en esa parte.

---

## 3. Convenciones de esta guía

- **Pantallas:** `Proceso`, `Ajustes`, `Recetas`, `Alarmas`, `Curvas`, `Usuario` (+ `Plantilla` común).
- **Variables de la HMI:** llevan el **mismo nombre** que la variable del PLC cuando es posible (`Etapa`, `CntNegras`, `Q1_MA`…), para no equivocarte.
- **Pulsador momentáneo = `SetBit` en *Press* + `ResetBit` en *Release*** sobre el **mismo** tag. **Interruptor = *Switch***.
- **Colores de estado:** verde = en marcha/activo, gris = detenido, rojo = falla.
- **La HMI solo escribe** en el DB `HMI`, en los tiempos (`HMI.T_*_ms`) y en los 3 contadores (solo el botón RESET CONTADORES). Nunca en `%I`, `%Q` ni en `Etapa`.
- **La seta y el paro nunca se protegen** con contraseña. `HMI_ParoSim` no va en la HMI.

---

## 4. Orden de trabajo sugerido (resumen)

1. Parte A completa y probada en PLCSIM (alarmas y tiempos desde el PLC).
2. Parte B (variables) y Parte C (plantilla + Proceso): con eso ya cubres casi todo B1, B2, B3, B4 y B5.
3. Parte D: Ajustes y Alarmas (rúbrica), luego Recetas, Curvas, Usuario y el tema (extras).
4. Simulación completa (Parte D, 7) y revisión de la lista de la rúbrica de arriba.
5. Capturas de cada pantalla (en claro y en oscuro) para el informe (D4 de la rúbrica pide «capturas explicadas»).
