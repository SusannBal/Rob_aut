# Guía 01 – Fase 3: hoja de pruebas del HMI junto al panel (KTP400 real)

Versión 13-dic-2026, basada en `05_INFORME_AUDITORIA_PLC_HMI.md` v2 e integrando la edición parcial previa de esta guía. **Se usa mañana, con PLC y HMI ya cargados en la mesa.** Es una hoja de papel: lo observado se anota, no se supone. Todas las casillas y columnas "Observado" están **vacías a propósito**.

## 0. Qué ya está hecho (no repetir ni "arreglar")

Verificado en TIA (configuración), **no** en la mesa:
- Ajustes tiene 5 campos, 20 botones (−500/−250/+250/+500 ms) y Restaurar con 5 `SetTag`.
- Un solo escritor de tiempos: `FB_Principal_SCL` (FB4) escribe los 9 tiempos en `DB_Ajustes` con límites; la llamada a `FC_HMI_Tiempos` se quitó de OB1 (red 8 vacía). Desde la limpieza del 13-dic ese bloque se llama **`FC_HMI_Tiempos (NU) [FC15]`** (NU = no utilizado; se conserva, no se llama). Igual con los bloques ladder antiguos: ver informe 05, sección 12.
- Nombres de pistones corregidos: tags HMI `Q6_CW` (%Q0.5) y `Q4_CX` (%Q0.3); CZ = `Q5_CZ` (%Q0.4). Los tres enlaces dibujo → tag → salida están verificados por referencias cruzadas.
- Compilaciones: PLC (compilación completa del software, repetida 13-dic 22:52, versión final v0.3) **0 errores / 50 advertencias**: 45 en `FB_Secuencia_SCL` («might not be initialized»: son lecturas de salidas del propio FB, que se conservan entre scans en el DB de instancia; el valor inicial tras descarga o paso a RUN es FALSE/0; revisado por lectura, sin defecto), 4 en `FC_Fallas (NU)` (bloque no llamado) y 1 en `FC_Alarmas` red 9 (`AlarmaEmergencia` se asigna en la red 1 antes de leerse en la red 9, en todos los caminos). **Que no cambien el comportamiento está razonado por lectura del programa; no está observado en la mesa.** HMI (sin cambios el 13-dic; compilación anterior) 0 errores / 1 advertencia (`Ajustes > Text field_1` sin texto en en-US).

**Lo que queda por averiguar mañana:** qué pistón se queda extendido y qué ocurre exactamente (sec. 6.2); qué ve el operador con cada salida; todo el comportamiento en marcha.

Según el informe 05, los tres vástagos se animan **solo por visibilidad** (aparecen con salida = 1, se ocultan con 0, sin movimiento). Anota si "sale y entra" se entiende al verlo.

Etiqueta cada registro **MESA** (mañana no se usa PLCSIM ni Runtime de PC). Lo que solo se mira en TIA (textos completos de alarmas, objeto EMERGENCIA, red 4 de `FC_HMI_Alarmas`) es de **CONFIG** y no va en esta hoja: está en la guía 02.

## 1. Cómo trabajaremos (orden)

| Bloque | Qué | ¿Marcha? | Secciones |
|---|---|---|---|
| A | Identificar la versión cargada | No | 1.1 |
| B | Panel con la mesa parada: navegación, rótulos, Ajustes, Recetas, Pruebas | **No (reposo)** | 2–5 |
| C | Una caja en marcha: pistones, colores, caja, contadores | **Sí** | 6 |
| D | Fallas y recuperación con el docente | **Sí** | 7 |
| E | Incidencias | — | 8 |

Reglas: docente presente; en A y B mesa despejada (sin cajas ni manos); en C y D una persona con la mano junto a la seta. Si algo se mueve raro: seta primero. No descargar nada nuevo durante las pruebas sin avisar. No ajustar tiempos "al vuelo" (en los casos oficiales de la guía 04 baja el paso a 0,5). No tocar el filtro de I0.6/I0.7 ni reiniciar el servidor Ubuntu.

### 0.0 Dos comprobaciones por separado al llegar (PLC y HMI)

Referencia: `Clasificacion_Cajas_TCP_20261213_2252.zap20` (v0.3). **Todavía no se cargó a la mesa**: ni el PLC ni el panel tienen garantizada esa versión.

**1. PLC (192.168.125.30)**
1. Abrir el proyecto v0.3 y poner PLC_1 en línea (Go online). Comparar offline/online (clic derecho en PLC_1 → Compare → Offline/online, o la barra de comparación de `FB_Secuencia_SCL [FB3]`).
2. Si coincide: está la v0.3. Seguir con T1.7.
3. Si **sigue la versión anterior**, en este orden:
   - registrar los **nueve tiempos actuales** (tablas 3.1 y 4.1, columna «Antes»);
   - guardar el respaldo (`.zap20`) con la hora;
   - con el docente, abrir la vista previa de **Software (only changes)** y leerla: **si anuncia reinicializar algún DB (DB_Ajustes, HMI, DB_Secuencia…) no aceptar y consultar**; nunca descarga completa ni «Stop all» sin permiso;
   - cargar solo cambios; después confirmar **online** la lógica v0.3 (T1.7) y **volver a leer los nueve valores**, comparándolos con «Antes» (T1.6).

**2. HMI (KTP400, 192.168.125.67)**
1. En el panel: Ajustes. Pantalla **nueva** = cinco filas, cuatro botones por fila (−500, −250, +250, +500 ms) y **Restaurar**, sin solapes.
2. Si aparece la pantalla **antigua**: anotar «**falta cargar `HMI_1`**» y no probar Ajustes todavía; cargar con respaldo previo (Ctrl+L, panel en Transfer) con el docente.
3. **Registrar los valores antes de pulsar Restaurar.**

Son independientes: el PLC puede estar al día con el panel viejo, o al revés. Anota el resultado de cada una en T1.7 y T1.8.

### 0.1 Ficha de operación por bloque (lo que se necesita para cada prueba)

| Bloque | Pantalla de inicio | Estado de la mesa | Qué se pulsa | Qué se mira en TIA | Qué se debe ver en la máquina | Si no coincide, anotar |
|---|---|---|---|---|---|---|
| A (1.1) | ninguna / TIA en línea | parada, sin cajas | nada | `DB_Secuencia.Etapa`, FB3 (versión 0.3) | nada se mueve | qué versión se ve, hora de descarga |
| B Ajustes (3) | Proceso → Ajustes | parada, Etapa 0, seta desenclavada | −500/−250/+250/+500, Restaurar | `HMI.T_xxx_ms`, `DB_Ajustes.T_xxx`, PT del TON | solo cambia el campo pulsado | fila, botón, valor antes/después, valor en cada eslabón |
| B Recetas (4) | Proceso → Recetas | idem | −/+ y NORMAL/LENTA | `HMI.T_CW_ms…`, `DB_Ajustes.T_CW…` | solo cambia la fila pulsada | idem |
| B Pruebas (5) | Ajustes → PRUEBAS | idem, sin MARCHA | NEGRA/BLANCA/NO SEGURO mantenidos | `HMI.Prueba_*` | el campo Resultado no cambia en reposo | botón, valor del tag, ¿volvió a 0? |
| C (6) | Proceso | seta sana, cilindros retraídos, `RB_Listo`=1, una caja en cinta 2, docente y persona en la seta | MARCHA (I0.6 o panel) | tabla de 6.6 | secuencia de etapas, pistones, caja | etapa, salida, dibujo y físico del mismo instante |
| D (7) | Proceso / Alarmas | marcha con docente | seta, parar servidor, RECONOCER | `Etapa`, `Falla_*`, `AlarmaActiva`, `HMI.Alarms` | alarma, mesa detenida | mensaje, bit, etapa, cuántos RECONOCER hicieron falta |

Si el valor observado no coincide con el esperado: **no corregir en la mesa**; fotografiar, llenar la ficha de la sección 8 y seguir.

### 1.1 Identificar la versión cargada

| # | Qué hacer | Condición | Qué mirar / variable | Esperado | Observado |
|---|---|---|---|---|---|
| T1.1 | Anotar fecha/hora de la última descarga de PLC y de HMI | Portátil en línea con 192.168.125.30 | log de descarga / "Online & diagnostics" | Es la copia con `Q6_CW`/`Q4_CX` | |
| T1.2 | Abrir OB1 en línea (solo mirar) | PLC en RUN, mesa parada | red 8 vacía; red 3 con `FB_Principal_SCL_DB` | sin llamada a `FC_HMI_Tiempos (NU) [FC15]` (el bloque sigue en el árbol marcado NU; no debe aparecer en OB1) | |
| T1.3 | Panel sin `###` | Panel en Proceso | PASO, contadores | sin `###` (si hay: **PUT/GET en la CPU** y conexión a .30). **Caso del 14-dic:** tras cargar el HMI volvieron los `###`; con el PUT/GET marcado en el proyecto y el software «up-to-date», se resolvió **descargando la configuración de hardware de PLC_1** (CPU en STOP ~11 s; pedir permiso al docente, mesa parada). Memoria del PLC ≠ copia del proyecto | |
| T1.4 | **Leer y anotar los valores actuales antes de pulsar Restaurar** | Panel en Ajustes y Recetas | tablas 3.1 y 4.1, columna "Antes" | nueve valores copiados en papel | |
| T1.5 | Observar `RB_Listo`, `RB_FueraDeZona`, `Etapa` | tabla de observación en línea | `DB_Robot.RB_Listo`, `RB_FueraDeZona`, `DB_Secuencia.Etapa` | Etapa 0 en reposo; `RB_Listo` = 1 si Ubuntu está listo | |
| T1.7 | Comprobar que el PLC cargado es la **lógica v0.3** (copia del 13-dic) | Online, FB3 abierto | propiedades de `FB_Secuencia_SCL [FB3]`: versión 0.3; línea ~39 `#EtapaAnt := #Etapa;` justo debajo de `#tVig(...)` | versión 0.3 y `EtapaAnt` junto a `tVig` (si está al final del bloque es la versión anterior) | |
| T1.8 | **Identificar el HMI que realmente está en el panel** (la corrección v0.3 solo cambió el PLC; la pantalla nueva de Ajustes se hizo antes y está en la copia local, no necesariamente en el panel) | Panel en Proceso → Ajustes | **Pantalla nueva:** cinco filas de tiempo, **cuatro botones por fila** (−500, −250, +250, +500 ms), botón **Restaurar** y botón PRUEBAS, sin solapes. **Pantalla vieja:** otro número de filas o de botones, o sin Restaurar | pantalla nueva → no hay que cargar el HMI. Pantalla vieja → **carga HMI pendiente**: avisar al docente y descargar solo `HMI_1` (Ctrl+L, panel en Transfer, 192.168.125.67) con respaldo previo; no probar Ajustes antes | |
| T1.9 | Registrar los **nueve** tiempos actuales **antes** de Restaurar (cinco de Ajustes y cuatro de Recetas) | Ajustes y Recetas | tablas 3.1 y 4.1, columna «Antes» | nueve números en papel | |
| T1.6 | Si se acaba de descargar el PLC | — | DB `HMI` reinicializado | los valores pueden volver a los iniciales o a 0: comparar con T1.4 y anotar | |

Con entrada 0 el código limita a 200 ms los posicionamientos y tiempos de cilindro, y a 1000 ms vigilancia y robot. Si algún valor está en 0 **no pongas la mesa en marcha** hasta resolverlo (Restaurar o botones).

## 2. Panel con la mesa parada (reposo)

### 2.1 Navegación (ida y regreso por las nueve pantallas)

Pantallas: Inicio, Proceso, Ajustes, Recetas, Alarmas, Curvas, Usuario, Ayuda, Pruebas (Pruebas se alcanza desde Ajustes). Parte siempre de Proceso.

| # | Ruta | Qué mirar | Esperado | Observado |
|---|---|---|---|---|
| T2.1 | Proceso → Inicio → Proceso | título, fecha/hora, barra | se llega y se vuelve | |
| T2.2 | Proceso → Ajustes → Proceso | idem | idem | |
| T2.3 | Proceso → Recetas → Proceso | idem | idem | |
| T2.4 | Proceso → Alarmas → Proceso | idem | idem | |
| T2.5 | Proceso → Curvas → Proceso | idem | idem | |
| T2.6 | Proceso → Usuario → Proceso | idem | idem | |
| T2.7 | Ayuda ("?") → volver | idem | idem | |
| T2.8 | Ajustes → Pruebas → Ajustes | idem | idem | |
| T2.9 | Todas: fecha/hora cambian cada segundo; ningún objeto cortado ni encima de otro | — | sin solapes | |

### 2.2 Rótulos de estado según la situación

Textos en Proceso: EN MARCHA, EMERGENCIA, FALLA y botón PARO. Por la configuración: FALLA con `Etapa` = 99; otro texto con `Etapa` = 0; PARO con `Etapa` 1–97. El objeto EMERGENCIA aún no está identificado: **anota exactamente qué se ve**.

| # | Situación | Etapa esperada | Rótulos que se ven | PARO accesible | ¿Se solapan? |
|---|---|---|---|---|---|
| T2.10 | Reposo (mesa parada) | 0 | | | |
| T2.11 | En marcha (sec. 6) | 1–97 | | | |
| T2.12 | Emergencia (sec. 7) | 98 | | | |
| T2.13 | Falla (sec. 7) | 99 | | | |

## 3. Ajustes (cinco filas)

Cadena a comprobar: **panel → tag del DB `HMI` → `DB_Ajustes` → `PT` del temporizador** (el TON está en el DB de instancia de `FB_Secuencia_SCL`).

### 3.1 Las cinco filas (rellenar "Antes" primero, antes de Restaurar)

| Fila (nombre en panel) | Tag HMI (`HMI.`) | `DB_Ajustes.` | Etapa | Original | Límites | Antes |
|---|---|---|---|---|---|---|
| P6 a lectura | `T_Lectura_ms` | `T_Lectura` | 11 | 2000 ms | 200–30000 | |
| P3 a cilindro CZ | `T_CZ_ms` | `T_CZ` | 40 | 1000 ms | 200–30000 | |
| P1 a punto de retiro | `T_Fin_ms` | `T_Fin` | 62 | 4600 ms | 200–30000 | |
| Límite sensor/zona (vigilancia) | `T_Vigilancia_ms` | `T_Vigilancia` | etapas con cinta | 25000 ms | 1000–120000 | |
| Espera máx. robot | `T_Robot_ms` | `T_Robot` | 21 | 15000 ms | 1000–120000 | |

Efecto observable de cada fila (para saber qué mirar en la máquina; no se prueba con movimiento de cilindros en esta sección):

| Fila | Qué cambia en la mesa | Dónde se nota |
|---|---|---|
| P6 a lectura (`T_Lectura`) | cuánto marcha MB tras detectar P6 hasta detenerse en la lectura | etapa 11, duración |
| P3 a cilindro CZ (`T_CZ`) | cuánto avanza MC tras P3 hasta quedar frente a CZ (**avance de cinta, no empuje**) | etapa 40–41 |
| P1 a punto de retiro (`T_Fin`) | cuánto avanza la cinta tras P1 | etapa 62 |
| Límite sensor/zona (`T_Vigilancia`) | plazo máximo para que llegue el sensor de la etapa; si vence → falla 99 | etapas con cinta |
| Espera máx. robot (`T_Robot`) | **un solo plazo** desde la solicitud hasta el retiro del resultado (etapas 20, 21 y 30) | etapa 20–21 |

Distinguir: **P3 a cilindro CZ** (Ajustes, `T_CZ`) = cinta; **Empuje CZ** (Recetas, `T_CZe`) = tiempo del pistón; **RET** (Recetas, `T_Ret`) = espera de retorno (sin finales de carrera).

**Si aparece `+0` u otro formato raro:** compara en orden **panel → `HMI.T_xxx_ms` → `DB_Ajustes.T_xxx` → PT del temporizador** y anótalos antes de modificar el valor; captura (foto) el campo del panel, el valor DInt en `HMI.T_xxx_ms`, el TIME en `DB_Ajustes.T_xxx` y el `PT` del temporizador. Si el valor en línea es correcto es solo formato (incidencia); si es 0, anótalo y sigue con Restaurar. (4200 era solo un ejemplo, no un original.)

### 3.2 Botones (por fila, anotando antes y después)

Condición: panel en Ajustes, mesa parada. Mirar el campo y `HMI.T_xxx_ms`.

| # | Qué pulsar | Esperado en panel | Esperado en PLC | Observado (filas 1–5) |
|---|---|---|---|---|
| T3.1 | +250 una vez | sube 250 ms, solo ese campo | `HMI.T_xxx_ms` +250 | |
| T3.2 | +500 una vez | sube 500 | +500 | |
| T3.3 | −250 una vez | baja 250 | −250 | |
| T3.4 | −500 una vez | baja 500 | −500 | |
| T3.5 | +500 repetido hasta el tope | para en 30000 (filas 1–3) o 120000 (filas 4–5) | igual | |
| T3.6 | −500 repetido hasta el mínimo | para en 200 (filas 1–3) o 1000 (filas 4–5) | igual | |
| T3.7 | Pulsar en el límite | no se rompe, no queda en 0 ni en valor raro | sin cambio | |
| T3.8 | Mirar las otras 4 filas tras cada pulsación | no cambian | sin cambio | |
| T3.12 | Número completo, sin "+" ni ceros de relleno | sí | — | |

### 3.3 Restaurar

| # | Qué hacer | Esperado | Observado |
|---|---|---|---|
| T3.9 | Poner +500 en las 5 filas y pulsar Restaurar | 2000 / 1000 / 4600 / 25000 / 15000 | |
| T3.10 | Mirar Recetas | CW/CZ/CX/RET sin cambios | |
| T3.11 | Botón PRUEBAS accesible y sin solaparse con Restaurar | sí | |

### 3.4 Cadena completa (al menos 2 filas, ideal las 5)

Con +500 en la fila anotar cada eslabón (4600 ms = `T#4s_600ms`):

| Fila | Panel | `HMI.T_xxx_ms` | `DB_Ajustes.T_xxx` | `PT` del TON | ¿Coinciden? |
|---|---|---|---|---|---|
| P6 a lectura | | | | | |
| P3 a CZ | | | | | |
| P1 final | | | | | |
| Vigilancia | | | | | |
| Robot | | | | | |

Si panel y `HMI.T_xxx_ms` coinciden pero `DB_Ajustes` no: anota valores y etapa (hay `LIMIT` en FB4); no corrijas en la mesa.

## 4. Recetas

En lenguaje sencillo:
- **P3 a cilindro CZ** (en Ajustes) = cuánto avanza la cinta 3 después de que P3 ve la caja, hasta dejarla frente a CZ.
- **Empuje CZ** (en Recetas) = cuánto tiempo la válvula de CZ está empujando.
- **RET** = la espera programada para que el cilindro vuelva. No hay finales de carrera: el PLC no sabe si volvió, solo espera ese tiempo.
- **CW** y **CX** = tiempos de empuje de esos cilindros.
- No confundir `T_CZ_ms` (avance de cinta, Ajustes) con `T_CZe_ms` (empuje, Recetas).

### 4.1 Tabla

| Fila | Tag HMI | `DB_Ajustes.` | Original | NORMAL | LENTA | Límites | Antes |
|---|---|---|---|---|---|---|---|
| CW | `T_CW_ms` | `T_CW` | 1500 | 1500 | 2500 | 200–10000 | |
| Empuje CZ | `T_CZe_ms` | `T_CZ_empuje` | 1500 | 1500 | 2500 | 200–10000 | |
| CX | `T_CX_ms` | `T_CX` | 1500 | 1500 | 2500 | 200–10000 | |
| RET | `T_Ret_ms` | `T_Retorno` | 1000 | 1000 | 1500 | 200–10000 | |

| # | Qué pulsar | Esperado | Observado |
|---|---|---|---|
| T4.1 | + en CW | +100, solo esa fila | |
| T4.2 | − en CZ, CX y RET | −100, solo esa fila | |
| T4.3 | + hasta el tope, cada fila | para en 10000 | |
| T4.4 | − hasta el mínimo, cada fila | para en 200 | |
| T4.5 | RECETA NORMAL | 1500 / 1500 / 1500 / 1000 | |
| T4.6 | RECETA LENTA | 2500 / 2500 / 2500 / 1500 | |
| T4.7 | NORMAL/LENTA no cambian Ajustes (comparar con T1.4) | sin cambios | |
| T4.8 | En línea `HMI.T_CW_ms`, `T_CZe_ms`, `T_CX_ms`, `T_Ret_ms` = `DB_Ajustes.T_CW`, `T_CZ_empuje`, `T_CX`, `T_Retorno` | coinciden | |
| T4.9 | Botones −/+ y de receta sin solaparse | sí | |

Dejar la receta en **NORMAL** (valores finales) antes de los casos oficiales.

## 5. Pantalla Pruebas (mesa parada, sin MARCHA)

Variables: `Prueba_Negro`, `Prueba_Blanco`, `Prueba_NoSeguro`; campo `Resultado` (`DB_Secuencia.Resultado`: 1 negra, 2 blanca, 3 no segura). Botones momentáneos (Press = SetBit, Release = ResetBit).

| # | Qué hacer | Mirar | Esperado | Observado |
|---|---|---|---|---|
| T5.1 | Mantener NEGRA | `Prueba_Negro` | TRUE al mantener, FALSE al soltar | |
| T5.2 | Mantener BLANCA | `Prueba_Blanco` | idem | |
| T5.3 | Mantener NO SEGURO | `Prueba_NoSeguro` | idem | |
| T5.4 | Campo `Resultado` | panel | 1/2/3 solo si la secuencia lo lee; 0 en reposo es normal | |
| T5.5 | **Salir de Pruebas con el botón pulsado** (solo si el panel permite el gesto: pulsar y, sin soltar, tocar la barra) | `Prueba_*` en línea | si se queda en TRUE es hallazgo: foto y anotar; la etapa 21 espera resultados a cero. No arreglar en mesa | |
| T5.6 | Volver a Ajustes | panel | sí | |

### 5.1 Usar los botones para dar un resultado durante un ciclo (distinto de T5.1–T5.3)

T5.1–T5.3 solo prueban el botón **en reposo**. Con v0.3, para **dar un resultado a una caja en marcha** (sustituye a la lectura real del robot; **no** prueba la comunicación con Ubuntu):

| # | Paso | Variable | Esperado | Observado |
|---|---|---|---|---|
| T5.7 | Antes de MARCHA comprobar que los tres resultados están en 0 | `Prueba_Negro`, `Prueba_Blanco`, `Prueba_NoSeguro` | los tres en 0 | |
| T5.8 | Marcha; esperar la etapa 20 y `PLC_CajaEnLectura` = 1 | `DB_Robot.PLC_CajaEnLectura`, `Etapa` | sube **después** de que `Q2_MB` cayó | |
| T5.9 | Pulsar **un solo** resultado (ej. BLANCA) y mantenerlo | `Prueba_Blanco`, `Resultado` | pasa a etapa 21 | |
| T5.10 | Soltar **al ver el acuse** `PLC_ResultadoRecibido` = 1 | `PLC_ResultadoRecibido` | la secuencia sigue (30/40/60) | |
| T5.11 | Hallazgo previsto: el botón **ya estaba pulsado antes de la solicitud** | `Prueba_*`, `PLC_CajaEnLectura` | con v0.3 la solicitud **no se publica** mientras haya un resultado anterior (`nRes` ≠ 0): `PLC_CajaEnLectura` queda en 0 hasta soltar. Anotar si se queda esperando y cuánto tarda en vencer `T_Robot`/`T_Vigilancia` | |

Si se suelta tarde (después de pasar la etapa 21) o se pulsa más de un resultado, anotar qué etapa y qué valor tomó `Resultado`.

## 6. Marcha con una caja (requiere marcha)

Condición común: seta desenclavada; 3 cilindros retraídos; 3 cintas paradas; `RB_Listo` = 1; **una** caja en la entrada de la cinta 2; tiempos finales; panel en Proceso; docente presente; persona en la seta.

### 6.1 Arranque y PASO

| # | Qué hacer | Mirar en panel | Variable PLC | Esperado | Observado |
|---|---|---|---|---|---|
| T6.1 | Pulsar MARCHA | EN MARCHA, PASO | `Etapa`, `M_Marcha` | Etapa 10, MB gira | |
| T6.2 | Seguir PASO durante toda la caja | PASO | `Etapa` | 10 → 11 → 20 → 21 → (30–32 / 40–51 / 60–62 / 70–72) → 0, sin saltos | |

### 6.2 Pistones: seis filas (ida y vuelta)

Anotar **juntos y en el mismo instante**: etapa, salida, dibujo del vástago y posición física.

| # | Pistón | Fase | Etapas | Salida | Etapa vista | Salida 0/1 | Dibujo (visible/oculto) | Físico (ext./retraído) | ¿Coinciden? |
|---|---|---|---|---|---|---|---|---|---|
| T6.3 | CW | ida | 31 | `Q6_CW` %Q0.5 | | | | | |
| T6.4 | CW | vuelta | 32 | `Q6_CW` %Q0.5 | | | | | |
| T6.5 | CZ | ida | 50 | `Q5_CZ` %Q0.4 | | | | | |
| T6.6 | CZ | vuelta | 51 | `Q5_CZ` %Q0.4 | | | | | |
| T6.7 | CX | ida | 71 | `Q4_CX` %Q0.3 | | | | | |
| T6.8 | CX | vuelta | 72 | `Q4_CX` %Q0.3 | | | | | |

Notas: CW solo empuja con `RB_FueraDeZona` = 1. CX solo aparece en modo cíclico (etapa 70). Etapas 32/51/72 esperan `T_Retorno` (RET). Un pistón puede no llegar a verse porque la etapa avance rápido: si hace falta, repetir con una caja más.

Diagnóstico (marcar):
- [ ] Real vuelve, dibujo no vuelve → animación del HMI (el enlace tag↔objeto ya está verificado; mirar la visibilidad del vástago).
- [ ] Dibujo y real no vuelven y la salida sigue en 1 → secuencia (etapa/orden/temporizador): anotar etapa y tiempo.
- [ ] Salida en 0 y real no vuelve → válvula o aire: avisar al docente.

Pistón que se queda extendido: ______ Etapa: ______ Salida: ______ Qué ocurre exactamente: ____________________

### 6.3 Sensores, motores y válvulas

Esperado: verde activo, gris detenido, rojo falla.

| # | Elemento | Cómo provocarlo | Variable | Color visto | Observado |
|---|---|---|---|---|---|
| T6.9 | P1…P6 (uno por uno) | paso de la caja | entradas %I0.0–%I0.5 | | |
| T6.10 | MA, MB, MC | durante la marcha | `Q1_MA`, `Q2_MB`, `Q3_MC` | | |
| T6.11 | CW, CZ, CX | cuando empujan | `Q6_CW`, `Q5_CZ`, `Q4_CX` | | |
| T6.12 | Rojo en falla | con el docente (sec. 7) | `Etapa` 98/99 | | |

### 6.4 Recorrido y color de la caja

| # | Qué mirar | Esperado | Observado |
|---|---|---|---|
| T6.13 | La caja del dibujo se mueve según el paso | sigue `Etapa` | |
| T6.14 | Color de la caja: 0 gris claro, 1 negra, 2 blanca, 3 naranja | anotar los colores vistos | |
| T6.15 | Al menos dos objetos aparecen/desaparecen según la etapa | sí | |

### 6.5 Última lectura y contadores

| # | Qué mirar | Variable | Esperado | Observado |
|---|---|---|---|---|
| T6.16 | LECT. tras una lectura | `Resultado` | muestra el resultado | |
| T6.17 | LECT. **mientras se espera la siguiente lectura** | `Resultado` | conserva el último válido (si desaparece de golpe, anotar) | |
| T6.18 | NEGRAS (caja negra) | `CntNegras` | +1 una vez: antes __ después __ | |
| T6.19 | BLANCAS (caja blanca) | `CntBlancas` | +1: antes __ después __ | |
| T6.20 | RECIRC. (no segura) | `CntRecirc` | +1 por recirculación: antes __ después __ | |
| T6.21 | Rótulos NEGRAS, BLANCAS, RECIRC., PASO, LECT. | — | cada uno sobre su casilla | |

Decisión docente pendiente (no se resuelve en mesa): si una caja que se lee varias veces cuenta **por lectura o por caja física**, y la ruta de la negra en cíclico (guía 03). Solo anota lo observado.

### 6.6 Señales a mirar mañana en la primera prueba (caja blanca, modo normal)

Tabla de observación en línea (una sola): `DB_Secuencia.Etapa`, `Q2_MB`, `DB_Robot.PLC_CajaEnLectura`, `PLC_ResultadoRecibido`, `DB_Robot.RB_ResBlanco`, `RB_FueraDeZona`, `Q6_CW`, `Q3_MC`, `Q1_MA`, `M_P2`, `M_P1`, `FB_Principal_SCL_DB.Sec.tVig.IN`, `.ET`, `Sec.EtapaAnt`, `Sec.rP2.Q`, `DB_Diagnostico.Conteo_S4`, `Conteo_S5` (P2), `Conteo_S6` (P6).

| # | Momento | Qué comprobar | Esperado | Observado |
|---|---|---|---|---|
| T6.22 | Etapa 11 → 20 | `Q2_MB` cae **antes** (o en el mismo scan que) la etapa 20 y `PLC_CajaEnLectura` sube **después** | orden MB = 0, luego solicitud; anotar si la caja siguió deslizando tras `Q2_MB` = 0 | |
| T6.23 | Etapa 60 → 61 | `Sec.tVig.IN` baja a 0 un scan y `ET` vuelve a 0 | P1 dispone de todo `T_Vigilancia` | |
| T6.24 | Etapa 60 | `M_P2` cambia **dentro** de la etapa 60; `Sec.rP2.Q` pulsa; sube `Conteo_S5` | distinguir: sensor nunca detectó / ya estaba en 1 al entrar en 60 (sin flanco) / vigilancia que venía contando | |
| T6.25 | Si hay falla en 60–61 | etapa 99 y mensaje 3 (bit 10) | vence `T_Vigilancia` de **ese** tramo | |

**Cómo registrar algo que dura un solo ciclo de PLC** (el paso 60→61, el reinicio de `tVig`, el pulso de `rP2.Q`, la caída de `Q2_MB` antes de la solicitud): una tabla de observación que refresca cada ~100–500 ms **puede saltarse el instante**. Usar, si está disponible, una **traza** (Traces en el árbol del PLC): crear una traza con ciclo de registro = ciclo de OB1, señales `Etapa`, `Sec.EtapaAnt`, `Sec.tVig.IN`, `Sec.tVig.ET`, `Sec.rP2.Q`, `M_P2`, `Q2_MB`, `PLC_CajaEnLectura`; disparo por `Etapa` = 60; guardar la captura. Si no hay traza, anotar «no registrable» y deducir solo de lo visible (`ET` bajó a 0, `Conteo_S5` +1), sin afirmar el ciclo exacto.

| Señal | Fila 60 (antes) | Primer scan en 61 | Segundo scan en 61 |
|---|---|---|---|
| `Etapa` | 60 | 61 | 61 |
| `Sec.EtapaAnt` | 60 | 60 | 61 |
| `Sec.tVig.IN` | 1 | **0** (reinicio) | 1 |
| `Sec.tVig.ET` | n | **0** | cuenta desde 0 |
| `Q2_MB` / `PLC_CajaEnLectura` (11→20) | `Q2_MB` = 0 un scan antes | — | `PLC_CajaEnLectura` sube después |

Valores observados: ______ (dejar en blanco hasta la mesa).

Los flancos de P2/P6 **no se cambiaron**: se mantienen hasta registrar qué ocurre. `T_Robot` sigue siendo **un solo plazo** (solicitud + acuse + retiro); el rótulo «Espera máx. robot» lo refleja.

## 7. Fallas y recuperación (con el docente)

| Mensaje | Bit `HMI.Alarms` | Alarma | Causa en PLC |
|---|---|---|---|
| 1 | 8 | Alarma_Emergencia "Seta: parada de emergencia" | `EmergenciaOK` = 0 / Etapa 98 |
| 2 | 9 | Alarma_Comunicacion "ABB: falla de comunicación…" | `Falla_Enlace` |
| 3 | 10 | Alarma_Vigilancia "Mesa: tiempo de vigilancia excedido…" | `Falla_Vigilancia` |
| 4 | 11 | Alarma_RobotSinRespuesta "ABB: sin respuesta a la lectura…" | `Falla_Robot` |

Texto completo visto en el visor: 1 ____________ 2 ____________ 3 ____________ 4 ____________

| # | Cómo provocarla | Variable PLC | Esperado | Observado |
|---|---|---|---|---|
| T7.1 | Seta pulsada con la mesa en marcha | `Etapa`, `AlarmaEmergencia`, `Q1_MA…Q4_CX` | Etapa 98; bit 8; seis salidas a 0; `PLC_Emergencia` = 1 | |
| T7.2 | Servidor Ubuntu parado ~5 s o `RB_Listo` = 0 (**no reiniciar Ubuntu**; avisar a su compañero) | `Falla_Enlace` | mensaje 2, bit 9 | |
| T7.3 | Robot conectado que no responde: no enviar resultado y esperar `T_Robot` (15 s) | `Falla_Robot` | mensaje 4, bit 11 (no la 2) | |
| T7.4 | Caja que no llega a un sensor; esperar `T_Vigilancia` (25 s) | `Falla_Vigilancia` | mensaje 3, bit 10; etapa 99 | |

### 7.1 Acuse, rearme y marcha nueva (columnas separadas)

| Alarma | Aparece en el visor | Acuse en el visor | RECONOCER del proceso (rearme PLC) | Etapa tras rearmar | ¿Arranca solo? | Marcha nueva necesaria |
|---|---|---|---|---|---|---|
| 1 / bit 8 | | | | | | |
| 2 / bit 9 | | | | | | |
| 3 / bit 10 | | | | | | |
| 4 / bit 11 | | | | | | |

Reglas del código (versión v0.3, 13-dic): salida de 98 = seta sana + flanco de RECONOCER → etapa 0 **si no hay falla pendiente**; **si hay `Falla_*` pendiente vuelve a 99** (no se borran) y se necesita un segundo RECONOCER; salida de 99 = RECONOCER + `RB_Listo` + seta sana → etapa 0; luego hace falta marcha nueva (con falla pendiente la marcha no arranca). Con la causa activa, RECONOCER no rearma. Acuse del visor y RECONOCER son cosas distintas: probar ambas.

**Cuatro cosas distintas (no confundir):** (1) **número de mensaje** 1–4 = fila en el visor; (2) **bit** 8–11 de `HMI.Alarms` = el mismo mensaje en el PLC (mensaje n = bit n+7); (3) **acuse del visor** = reconoce el mensaje en el panel, **no** toca el PLC ni arranca nada; (4) **RECONOCER** (`HMI_Reconocer`) = rearme del PLC (borra alarmas/fallas si la causa terminó); (5) **MARCHA** = única orden que arranca la mesa, siempre nueva tras cualquier rearme.

**Recorrido A – emergencia sin falla previa**

| Paso | Acción | Esperado | Observado |
|---|---|---|---|
| A1 | Mesa en marcha, pulsar seta | Etapa 98, mensaje 1 (bit 8), salidas a 0 | |
| A2 | Desenclavar la seta | sigue en 98, `EmergenciaOK` = 1, mesa parada | |
| A3 | Acuse en el visor | el mensaje se acusa, Etapa sigue 98 | |
| A4 | **Un** RECONOCER | Etapa 0, sin fallas | |
| A5 | MARCHA nueva | Etapa 10, arranca | |

**Recorrido B – falla 99 → seta → 98 → reconocer → 99 → segundo reconocimiento → 0 → marcha nueva** (con la causa de la falla **aún presente o la falla sin borrar**)

| Paso | Acción | Esperado | Observado |
|---|---|---|---|
| B1 | Provocar una falla (ej. T7.4) | Etapa 99, mensaje 3 (bit 10) | |
| B2 | Pulsar seta | Etapa 98 (se conserva `Falla_*`) | |
| B3 | Desenclavar la seta y **primer** RECONOCER | vuelve a **99** (la falla sigue pendiente) | |
| B4 | Eliminar la causa (`RB_Listo` = 1, caja retirada) y **segundo** RECONOCER | Etapa 0, fallas y alarmas a 0 | |
| B5 | Acuse del visor / pulsar MARCHA sin haber hecho B4 | no arranca | |
| B6 | MARCHA nueva | Etapa 10 | |

Regla: **un** RECONOCER cuando no hay falla pendiente (A4); **dos** cuando hay falla pendiente tras la seta (B3 y B4). Anotar cuántos hicieron falta en la mesa.

### 7.2 Dos reconocimientos consecutivos

Mirar `HMI.HMI_Reconocer` antes / al pulsar / tras soltar.

| # | Qué hacer | Esperado | Observado |
|---|---|---|---|
| T7.5 | Con una falla activa y la causa presente, pulsar RECONOCER | 0 → 1 → 0; no rearma | |
| T7.6 | Quitar la causa y pulsar RECONOCER | 0 → 1 → 0; etapa 0 | |
| T7.7 | Segunda falla seguida y RECONOCER otra vez | igual; el bit acaba en 0 | |
| T7.8 | Si el bit queda en 1 tras soltar | hallazgo: foto y anotar | |
| T7.9 | RECONOCER desde Alarmas y desde Proceso | mismo efecto | |

### 7.3 PARO del panel

| # | Qué hacer | Esperado | Observado |
|---|---|---|---|
| T7.10 | PARO del panel en marcha | emergencia (`HMI_ParoSim`), aviso, `PLC_Emergencia` = 1 | |
| T7.11 | ¿PARO accesible en cada situación de T2.10–T2.13? | anotar cuándo se ve | |

## 8. Ficha de incidencia (una por problema)

| Campo | |
|---|---|
| Nº / prueba de esta guía (ej. T6.4) | |
| Pantalla | |
| Etapa (PASO / `Etapa`) | |
| Acción (qué pulsé o qué hacía la mesa) | |
| Esperado | |
| Observado | |
| Foto / video (archivo) | |

| Nº | Prueba | Pantalla | Etapa | Acción | Esperado | Observado | Foto/video |
|---|---|---|---|---|---|---|---|
| 1 | | | | | | | |
| 2 | | | | | | | |
| 3 | | | | | | | |
| 4 | | | | | | | |
| 5 | | | | | | | |

Trae todo completo: cada fila es una tarea concreta para TIA.



---

> **Actualización 14-dic-2026 (Ajustes):** los pasos de Ajustes son ahora ±250 ms y ±500 ms (antes ±0,5 s y ±1 s, demasiado grandes; 14-dic, copia local, compilado 0 errores/1 advertencia, **pendiente de cargar a `HMI_1` en el panel**) (Recetas sigue en ±100 ms). Los cinco campos y botones usan tags HMI nuevos (T_LecturaN_ms, T_CZN_ms, T_FinN_ms, T_VigilanciaN_ms, T_RobotN_ms) porque los originales dejaban el panel en 0 sin leer ni escribir. Ver guía 07. Las casillas de resultados siguen vacías: se llenan en la mesa.




> **Actualización 14-dic-2026 (tarde, pasos por fila):** en Ajustes, las filas **P6 a lectura, P3 a cilindro CZ y P1 a punto de retiro** tienen solo dos botones, **−100 y +100 ms**; el valor también se escribe tocando el campo (E/S, formato 99999). Las filas **Límite sensor/zona** y **Espera máx. robot** conservan −500/−250/+250/+500 ms. Cambio en la copia local, HMI compilado (0 errores, 1 advertencia), **pendiente de cargar a HMI_1**. Donde esta guía dice «cuatro botones por fila», leer: filas 1–3 con dos botones, filas 4–5 con cuatro. T3.1–T3.4 se aplican según la fila (±100 en 1–3; ±250/±500 en 4–5).


> **Actualización 14-dic-2026 (campos de edición):** en las filas **P6, P3 y P1** el campo original quedó solo de **salida** (muestra el valor) y se añadió **un campo de solo entrada** a su derecha, junto a los botones −100/+100, para teclear el valor (mismo tag, formato 99999). Las filas Límite sensor/zona y Espera máx. robot no cambian. HMI compilado (0 errores, 1 advertencia), **pendiente de cargar a HMI_1**. Comprobar en el panel: al tocar el campo de entrada aparece el teclado numérico y el campo de salida muestra el mismo valor.



> **Actualización 15-dic-2026:** `FB_Secuencia_SCL` y el resto del PLC se probaron en la mesa con A1/A2 cargados (resumen en la guía 04). En el PLC se agregó `FC_Habilitar_Salida` [FC3], llamado seis veces desde `FC_Salidas`; los bloques `(NU)` que menciona esta guía ya se borraron del proyecto, y la animación de cajas y pistones se actualizó después de redactar esta guía. Las casillas siguen vacías: las llena el grupo.
