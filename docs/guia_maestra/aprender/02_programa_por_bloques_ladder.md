# 02 · El programa en Ladder, bloque por bloque

Esta guía es el **plano** del programa. Léela después de hacer el curso de TIA Portal y sigue las etapas de la sección 3 en orden. Cada bloque se arma con clics en TIA Portal V20 (CPU 1212C AC/DC/Rly, firmware V4.6).

> **Aviso importante.** El archivo `automatizacion/proyecto_final/tia/FB_Secuencia.scl` está en SCL (texto). Es **solo una referencia de la lógica** (qué etapa sigue a cuál, qué condición la dispara). Tu entrega va en **Ladder (KOP)**: no lo importes, léelo y traduce cada `IF` a un segmento. Los números de etapa de abajo son los mismos del SCL y del GRAFCET (`grafcet/README.md`).

**Cómo leer los segmentos.** Un *segmento* (network) es una fila de Ladder. Escribo `—[ A ]—` para un contacto normalmente abierto, `—[/A]—` para uno cerrado, `( X )` para una bobina, `[CMP ==]` para un comparador y `[MOVE]` para copiar un valor. Todo lo que escribo entre comillas es el **título** del segmento; la línea «Comentario» es lo que debes pegar en el recuadro de comentario (A2 lo exige en cada uno).

---

## 1. Lista de bloques y por qué existe cada uno

| Bloque | Tipo | Para qué sirve | Por qué separado (A1) |
| --- | --- | --- | --- |
| `OB1_Main` | OB | Solo **llama** a los demás, en orden. Cero lógica propia. | Rúbrica: «OB1 solo llama bloques». |
| `FB_Secuencia` | FB + DB instancia | Guarda `Etapa` (Int) y decide a qué etapa se pasa. Un solo paso activo. | Tiene memoria (la etapa y flancos). |
| `FB_Cinta` | FB | Maneja **una** cinta. Se usa 3 veces: instancias `MA`, `MB`, `MC`. | Mismo código, tres cintas: no se copia nada. |
| `FB_Cilindro` | FB | Maneja **un** cilindro con tiempo de empuje y de retorno. Instancias `CW`, `CZ`, `CX`. | Tiene temporizadores (memoria). |
| `FB_ComRobot` | FB | Handshake PLC–ABB: pone las señales `PLC_…`, lee las `RB_…`, guarda un único resultado. | Tiene memoria (resultado guardado). |
| `FC_Seguridad` | FC | Seta NC, enclavamientos de 7.2, paro general. Entrega `EmergenciaOK` y `Permiso…`. | Sin memoria: basta una FC. |
| `FB_Alarmas` | FB | Vigilancia (`T_Vigilancia`), robot (`T_Robot`), alarma de comunicación, emergencia, enclavada hasta reconocer. | Tiene temporizadores y memoria de alarma. |
| `FC_Animacion` | FC (opcional) | Variables auxiliares para animar el HMI (cinta que «se mueve»). | Se puede borrar sin afectar el proceso. |
| `DB_Ajustes` | DB global | Todos los tiempos (`T_Lectura`, `T_CZ`, `T_Fin`, `T_CW`, `T_CZ_empuje`, `T_CX`, `T_Retorno`, `T_Vigilancia`, `T_Robot`). | Un lugar único donde cambiar un tiempo. |
| `DB_Robot` | DB global | Las señales `PLC_CajaEnLectura`, `PLC_ModoCiclico`, `PLC_ResultadoRecibido`, `PLC_Emergencia` y `RB_Listo`, `RB_ResNegro`, `RB_ResBlanco`, `RB_ResNoSeguro`, `RB_RetiroCompleto`, `RB_FueraDeZona`. | Es la «ventana» al robot; luego se conecta a `TSEND_C`/`TRCV_C` sin tocar la lógica. |
| `DB_HMI` | DB global | `HMI_Marcha`, `HMI_Ciclico`, `HMI_Reconocer`, contadores, `Etapa` visible, textos de alarma. | La pantalla solo lee y escribe aquí. |
| `DB_Mesa` | DB global | Entradas y salidas ya con nombre: sensores `P1…P6`, `Marcha`, `Emergencia_NC`, motores y cilindros. | Una sola copia «con nombre» de las E/S físicas. |

**Idea clave:** FB = bloque con memoria (cada uso lleva su DB de instancia); FC = bloque sin memoria; DB = tabla de variables. Cuando una cosa se repite (3 cintas, 3 cilindros), se hace **un FB y se usa tres veces**.

**Cómo sé que salió bien:** en el árbol del proyecto (Bloques de programa) ves 6 bloques de lógica, 4 a 5 DB, y puedes explicar en una frase qué hace cada uno.

---

## 2. Segmentos de cada bloque

### 2.1 `OB1_Main` (solo llamadas)

| Seg. | Título | Contenido (sin lógica propia) |
| --- | --- | --- |
| 1 | Seguridad primero | Llamar `FC_Seguridad`. Comentario: «Se ejecuta antes que todo para que la emergencia mande». |
| 2 | Comunicación con el robot | Llamar `FB_ComRobot` (DB `DB_ComRobot_Inst`). |
| 3 | Secuencia | Llamar `FB_Secuencia` (DB `DB_Secuencia_Inst`). |
| 4 | Cintas | Llamar `FB_Cinta` tres veces: DB `MA_Inst`, `MB_Inst`, `MC_Inst`. |
| 5 | Cilindros | Llamar `FB_Cilindro` tres veces: DB `CW_Inst`, `CZ_Inst`, `CX_Inst`. |
| 6 | Alarmas | Llamar `FB_Alarmas`. |
| 7 | Animación HMI | Llamar `FC_Animacion` (opcional). |

Los cuadros de llamada se arrastran desde el árbol del proyecto al segmento. Al soltar un FB, TIA pregunta por el DB de instancia: **Aceptar** crea uno nuevo.

### 2.2 `FC_Seguridad`

Salida `EmergenciaOK` (Bool), `PermisoCintas` (Bool), `PermisoCilindros` (Bool).

1. **«Seta NC sana».** `—[ Emergencia_NC ]—( EmergenciaOK )`. Comentario: «La seta es NC: con 24 V (1) está sana; si se pulsa o se corta el cable pasa a 0 y todo se detiene. No se invierte por software».
2. **«Permiso para cintas».** `—[ EmergenciaOK ]—[/ CW_Extendido ]—[/ CZ_Extendido ]—[/ CX_Extendido ]—( PermisoCintas )`. Comentario: «Ninguna cinta arranca con un cilindro extendido (enclavamiento 7.2)».
3. **«Permiso para cilindros».** `—[ EmergenciaOK ]—[/ MA ]—[/ MB ]—[/ MC ]—( PermisoCilindros )`. Comentario: «Ningún cilindro empuja con una cinta en marcha (enclavamiento 7.2)».
4. **«Transferencia segura CW».** `—[ RB_FueraDeZona ]—( PermisoCW_Robot )`. Comentario: «CW solo empuja si el brazo está fuera de la zona».

### 2.3 `FB_Secuencia` (el cerebro: un solo paso activo)

Variable estática `Etapa` (Int). Como es **un solo número**, es imposible tener dos pasos a la vez: eso cumple A3. Variables de flanco: `rMarcha`, `rP6`, `rP3`, `rP2`, `rP1`, `rReconocer` (usa el contacto «P_TRIG» o la instrucción `R_TRIG` desde Instrucciones básicas > Operaciones lógicas con bits).

Segmentos de **temporizadores** (siempre activos, cada uno solo corre en su etapa):

1. **«T_Lectura en etapa 11».** `—[CMP == Etapa,11]—[TON]` con `PT = DB_Ajustes.T_Lectura`. Comentario: «Posicionamiento en lectura».
2. **«T_CZ en etapa 41»** (igual, `T_CZ`). 3. **«T_Fin en etapa 62»**. 4. **«T_CW en etapa 31 con brazo fuera»**. 5. **«Retorno en 32/51/72»** (con `T_Retorno`). Un segmento por temporizador, cada uno con su comentario.

Segmentos de **transiciones** (cada uno: contacto de etapa + condición → `[MOVE nueva_etapa, Etapa]`):

| Seg. | Título | Ladder |
| --- | --- | --- |
| 10 | E0 a E1 Marcha | `[Etapa==0]—[rMarcha]—[ EmergenciaOK ]—[ RB_Listo ]—[MOVE 10→Etapa]` |
| 11 | E1 llega a P6 | `[Etapa==10]—[rP6]—[MOVE 11→Etapa]` |
| 12 | E1 posicionada | `[Etapa==11]—[ tLect.Q ]—[MOVE 20→Etapa]` |
| 13 | E2 resultado válido | `[Etapa==20]—[ ResultadoGuardado ]—[MOVE 21→Etapa]` |
| 14 | E2 acuse cerrado | `[Etapa==21]—[/ HayResultadoABB ]` con sub-ramas por `Resultado` (1, 2, 3) que escriben 30, 31 o 31 y `Ruta` |
| 15 | E3N retiro negro (normal) | `[Etapa==30]—[ RB_RetiroCompleto ]—[ RB_FueraDeZona ]—[MOVE 0→Etapa]` + sumar 1 a `CntNegras` |
| 16 | E3T CW terminó | `[Etapa==31]—[ tCW.Q ]—[MOVE 32→Etapa]` |
| 17 | CW retorna | `[Etapa==32]—[ tRet.Q ]` y `[Ruta==3]→40`, `[Ruta==2]→60` |
| 18 | Dudosa: llega a P3 | `[Etapa==40]—[rP3]→41` · `[Etapa==41]—[tCZp.Q]→50` · `[Etapa==50]—[tCZe.Q]→51` · `[Etapa==51]—[tRet.Q]→10` (sumar `CntRecirc`) |
| 19 | Blanca: P2, P1, T_Fin | `[Etapa==60]—[rP2]→61` · `[Etapa==61]—[rP1]→62` · `[Etapa==62]—[tFin.Q]→70` |
| 20 | E5B normal/cíclico | `[Etapa==70]` con `[ Ciclico ]→71`; con `[/ Ciclico ]→0` y `CntBlancas` + 1 |
| 21 | Vuelta por CX | `[Etapa==71]—[tCX.Q]→72` · `[Etapa==72]—[tRet.Q]→10` |
| 22 | Emergencia manda | `[/ EmergenciaOK ]—[MOVE 98→Etapa]` (se pone **al final** del bloque para ganar) |
| 23 | Falla 99 | `[ Alarma_Vigilancia ]` o `[ Alarma_Comunicacion ]→[MOVE 99→Etapa]` |
| 24 | Rearme | `[Etapa==98]—[ EmergenciaOK ]—[rReconocer]→0` · `[Etapa==99]—[rReconocer]—[ RB_Listo ]—[ EmergenciaOK ]→0` |

Segmentos de **salidas lógicas** (lo que las etapas piden; los FB de abajo las ejecutan): cada uno es un comparador que alimenta una bobina de `DB_Mesa`.

- **«MA pide marcha»:** `[Etapa==60]` ∥ `[Etapa==61]` ∥ `[Etapa==62]` → `( MA_Orden )`.
- **«MB pide marcha»:** etapas 10 ∥ 11 → `( MB_Orden )`. **«MC pide marcha»:** 40 ∥ 41 ∥ 60 → `( MC_Orden )`.
- **«CW pide empuje»:** `[Etapa==31]—[ RB_FueraDeZona ]→( CW_Orden )`. **CZ:** etapa 50. **CX:** etapa 71.
- **«Señales al robot»:** `[Etapa==20]→( PLC_CajaEnLectura )`; `[Etapa==21]→( PLC_ResultadoRecibido )`; `[ Ciclico ]→( PLC_ModoCiclico )`.

Comentario común de cada transición: «De etapa X a Y cuando Z. Solo avanza con la etapa actual (un solo paso activo)».

**Cómo sé que salió bien:** en PLCSIM, mirando `DB_Secuencia_Inst.Etapa` ves **un solo número** y cambia solo cuando se cumple la condición del segmento.

### 2.4 `FB_Cinta` (una cinta; instancias MA, MB, MC)

Entradas: `Orden` (Bool, lo pide la secuencia), `Permiso` (Bool, de `FC_Seguridad`). Salida: `Motor` (Bool). Las bobinas reales (`MA`, `MB`, `MC`) se asignan fuera del FB, en `DB_Mesa`.

1. **«Motor en marcha».** `—[ Orden ]—[ Permiso ]—( Motor )`. Comentario: «El motor gira solo si la secuencia lo pide y la seguridad lo permite. Sin permiso, se apaga solo».
2. **«Aviso de cinta activa».** `—[ Motor ]—( EnMarcha )`. Comentario: «Lo usa el HMI y FC_Animacion».

Se arma **una vez** y se llama tres veces en OB1 (A1: sin código copiado).

### 2.5 `FB_Cilindro` (instancias CW, CZ, CX)

Entradas: `Orden`, `Permiso`, `T_Empuje` (Time), `T_Retorno` (Time). Salidas: `Extender`, `Extendido`, `Retornando`.

1. **«Tiempo de empuje».** `—[ Orden ]—[ Permiso ]—[TON tEmpuje]` con `PT = T_Empuje`. Comentario: «Sin sensor de final de carrera se usa un tiempo».
2. **«Salida de extensión».** `—[ Orden ]—[ Permiso ]—[/ tEmpuje.Q ]—( Extender )`. Comentario: «Extiende mientras dure el tiempo de empuje; si falta permiso, retrae».
3. **«Estado extendido».** `—[ Extender ]—( Extendido )`.
4. **«Tiempo de retorno».** `—[ tEmpuje.Q ]—[TON tRetorno]` con `PT = T_Retorno`. `—[ tRetorno.Q ]—( Libre )`. Comentario: «Tras empujar, el cilindro vuelve; la secuencia espera `Libre` antes de arrancar una cinta».

Los tiempos llegan desde `DB_Ajustes` en la llamada de OB1 (ej.: `T_Empuje := "DB_Ajustes".T_CW`).

### 2.6 `FB_ComRobot` (handshake con el ABB)

Los datos viven en `DB_Robot`. Hoy se prueban con `HMI_…`/`Sim_…` y, cuando el docente confirme el protocolo, se reemplazan por `TSEND_C`/`TRCV_C` **sin tocar `FB_Secuencia`**.

1. **«Robot listo».** `—[ RB_Listo ]—( RobotListo )`. Comentario: «Si cae RB_Listo con la mesa en marcha, FB_Alarmas lo trata como falla de comunicación».
2. **«Contar resultados activos».** Tres `[MOVE]` con conversión (o tres contactos y un comparador `nRes`): `RB_ResNegro`, `RB_ResBlanco`, `RB_ResNoSeguro`. Comentario: «Si hay dos a la vez, se considera no seguro».
3. **«Guardar resultado único».** `[Etapa==20]—[nRes==1]—[ RB_ResNegro ]→[MOVE 1→Resultado]`; igual para blanco (2) y no seguro (3); `[nRes>1]→[MOVE 3→Resultado]`. Comentario: «Se guarda un solo resultado; el robot puede soltarlo después».
4. **«Acuse al robot».** `—[Etapa==21]—( PLC_ResultadoRecibido )`.
5. **«Solicitud de lectura».** `—[Etapa==20]—( PLC_CajaEnLectura )`.
6. **«Modo cíclico y emergencia».** `—[ Ciclico ]—( PLC_ModoCiclico )`; `—[ Emergencia ]—( PLC_Emergencia )`.
7. **«Borrar resultado».** `[Etapa==0]` o `[Etapa==10]→[MOVE 0→Resultado]`.

### 2.7 `FB_Alarmas`

1. **«Vigilancia de cinta».** `[Etapa==10 ∥ 40 ∥ 60 ∥ 61]—[TON tVig]` con `PT = T_Vigilancia`. Comentario: «Si la caja no llega al sensor en este tiempo, algo falló (caja atascada o sensor muerto)».
2. **«Alarma de vigilancia».** `—[ tVig.Q ]—(S AlarmaVigilancia)` (bobina de set). Comentario: «Se queda activa hasta reconocer».
3. **«Tiempo del robot».** `[Etapa==20 ∥ 21 ∥ 30]—[TON tRobot]` con `PT = T_Robot`.
4. **«Alarma de comunicación».** `—[ tRobot.Q ]` ∥ `—[/ RB_Listo ]—[Etapa<>0]` → `(S AlarmaComunicacion)`.
5. **«Alarma de emergencia».** `—[/ EmergenciaOK ]—( AlarmaEmergencia )`.
6. **«Reconocer».** `—[ rReconocer ]—[ EmergenciaOK ]—(R AlarmaVigilancia)` y `(R AlarmaComunicacion)`. Comentario: «Reconocer borra la alarma solo si la causa ya no está».

### 2.8 `FC_Animacion` (opcional)

1. **«Cinta 2 animada».** `—[ MB ]—[ Reloj_1Hz ]—( Anim_CintaB )`. Se repite por cinta. Comentario: «Solo para la pantalla; no afecta el proceso». Reloj: Propiedades CPU > Marcas de ciclo (`Clock_1Hz`).

### 2.9 Los DB (qué lleva cada uno)

- `DB_Ajustes`: los 9 tiempos del archivo `tia/DB_Ajustes.scl` (tipo Time, con valor inicial). Se editan desde el HMI.
- `DB_Robot`: 4 señales `PLC_…` + 6 señales `RB_…` (Bool).
- `DB_HMI`: `HMI_Marcha`, `HMI_Ciclico`, `HMI_Reconocer`, `HMI_ParoSim`, contadores `CntNegras`, `CntBlancas`, `CntRecirc`.
- `DB_Mesa`: `P1…P6`, `Marcha`, `Emergencia_NC`, `MA…MC`, `CW…CX`.

Importante: crea los DB con **Acceso optimizado** (valor por defecto) para que puedas usar nombres, no direcciones.

**Cómo sé que salió bien:** cada bloque compila sin errores (clic derecho > Compilar > Software) y OB1 solo tiene cuadros de llamada.

---

## 3. Orden de construcción en 6 etapas (con prueba en PLCSIM)

Antes de empezar: crea el proyecto, agrega la CPU 1212C (6ES7 212-1BE40-0XB0, V4.6), crea la tabla de variables y los DB. Para cada prueba: **Iniciar simulación** (icono PLCSIM), cargar, y usar una **tabla de observación** o el HMI de prueba.

| Etapa | Qué armas | Prueba en PLCSIM (qué debes ver) |
| --- | --- | --- |
| 1. Arranque y transporte hasta P6 | `DB_Mesa`, `DB_Ajustes`, `FC_Seguridad`, `FB_Cinta` (x3), `FB_Secuencia` solo con etapas 0, 10, 11 | Poner `Emergencia_NC = 1`, `RB_Listo = 1`, pulsar `Marcha`: `Etapa` pasa a 10 y `MB` se enciende. Activar `P6`: pasa a 11 y tras `T_Lectura` a 20. |
| 2. Solicitud y handshake con ABB simulado | `FB_ComRobot`, `DB_Robot`, simulación `Sim_…` | En etapa 20 sube `PLC_CajaEnLectura`. Pones `RB_ResBlanco = 1`: `Etapa` pasa a 21 y sube `PLC_ResultadoRecibido`. Bajas `RB_ResBlanco`: sigue. |
| 3. Los tres resultados | Etapas 30, 31, 32 y bifurcación por `Resultado` | Negro: `Etapa` 30, espera `RB_RetiroCompleto` y `RB_FueraDeZona` y vuelve a 0. Blanco y no seguro: 31, enciende `CW` solo si `RB_FueraDeZona = 1`. |
| 4. Recirculación y blanca | `FB_Cilindro` (x3), etapas 40 a 51 y 60 a 62, 70 | No seguro: `MC` hasta `P3`, `CZ` extiende y retorna, `CntRecirc` = 1 y vuelve a 10. Blanco: `MC`+`MA`, `P2`, `P1`, `T_Fin`, `CntBlancas` = 1, y a 0. |
| 5. Modo cíclico | Etapas 70, 71, 72 con `Ciclico` | Con `Ciclico = 1`: tras `T_Fin` sube `CX` y la caja vuelve a la etapa 10 sin pulsar `Marcha`. |
| 6. Emergencia y vigilancias | `FB_Alarmas`, segmentos 22 a 24 de la secuencia | Bajar `Emergencia_NC` en cualquier etapa: `Etapa` = 98 y todas las salidas apagadas. No dar `P6` por más de `T_Vigilancia`: etapa 99 y `AlarmaVigilancia`. No contestar al robot por `T_Robot`: `AlarmaComunicacion`. |

**Regla de oro:** no pases a la siguiente etapa si la anterior no repite su prueba. Guarda el proyecto con otro nombre (`Proyecto_etapa1`, etc.) como copia de seguridad.

**Cómo sé que salió bien:** completas el recorrido negro, blanco, no seguro, cíclico y emergencia en PLCSIM sin tocar ninguna salida con la mano (solo sensores simulados y señales `RB_…`).

---

## 4. Cumplimiento de la rúbrica A1 a A4

### A1 · Modularidad

| Indicador | Dónde se cumple |
| --- | --- |
| OB1 solo llama bloques | `OB1_Main`, segmentos 1 a 7, sin lógica propia |
| Bloques separados (secuencia, cintas, cilindros, robot, alarmas) | `FB_Secuencia`, `FB_Cinta`, `FB_Cilindro`, `FB_ComRobot`, `FB_Alarmas` |
| FB con DB de instancia donde hay memoria | Etapa, temporizadores y flancos: `DB_Secuencia_Inst`, `MA_Inst`…, `CX_Inst` |
| DB globales ordenados | `DB_Ajustes`, `DB_Robot`, `DB_HMI`, `DB_Mesa` |
| Sin código copiado | Una `FB_Cinta` y una `FB_Cilindro` reutilizadas 3 veces |

### A2 · Variables y comentarios

| Indicador | Dónde se cumple |
| --- | --- |
| Sin direcciones absolutas en la lógica | Todo con nombre simbólico (sección 5) |
| Nombres significativos | `Etapa`, `Resultado`, `CntRecirc`, `Permiso`… |
| Comentarios | Cada variable de la tabla lleva comentario |
| Señales `PLC_…` y `RB_…` con los nombres del enunciado | `DB_Robot` |
| Cada segmento con título y comentario | Todos los segmentos de la sección 2 (usa su «Título» y «Comentario») |

### A3 · Secuencia por pasos

| Indicador | Dónde se cumple |
| --- | --- |
| Estructura por pasos | `FB_Secuencia`: `Etapa` con valores 0, 10 a 72, 98, 99 |
| Un solo paso activo | `Etapa` es un solo Int: una transición escribe un único valor |
| Transiciones claras | Segmentos 10 a 21 (una condición por segmento) |
| Tiempos de posicionamiento | `T_Lectura`, `T_CZ`, `T_Fin` en `DB_Ajustes` |
| Casos negro, blanco, no seguro, cíclico | Etapas 30, 31 a 62, 70 a 72 |

### A4 · Seguridad y vigilancias

| Indicador | Dónde se cumple |
| --- | --- |
| Seta NC | `FC_Seguridad` seg. 1; `EmergenciaOK` |
| Enclavamientos | `FC_Seguridad` seg. 2 y 3; `Permiso` en cada FB |
| `T_Vigilancia` | `FB_Alarmas` seg. 1 y 2 |
| `T_Robot` | `FB_Alarmas` seg. 3 y 4 |
| Rearme controlado | `FB_Secuencia` seg. 24 y `FB_Alarmas` seg. 6 |

**Cómo sé que salió bien:** puedes señalar con el dedo, en TIA, un segmento por cada fila de estas tablas.

---

## 5. Convención de nombres y cero direcciones absolutas

**Regla:** en la lógica nunca escribas `%I0.0` ni `%Q0.1`. Escribe el nombre. Las direcciones aparecen **una sola vez**, en la tabla de variables.

Pasos:
1. Árbol del proyecto > **Variables PLC** > **Tabla de variables estándar** > doble clic.
2. En cada fila escribe **Nombre**, **Tipo**, **Dirección** y **Comentario**. Puedes partir de `automatizacion/proyecto_final/tia/tabla_variables.csv` (las filas con «Hipótesis» o «Discrepancia» se verifican en la mesa antes de entregar).
3. En un segmento, al escribir sobre un contacto vacío, empieza a teclear el nombre (ej. `P6`) y elige de la lista.
4. Para ver si quedó alguna absoluta: menú **Herramientas > Referencias cruzadas** o activa la vista **Direcciones simbólicas** en el segmento.

| Elemento | Convención | Ejemplo |
| --- | --- | --- |
| Sensores y pulsadores | Nombre del enunciado | `P1`…`P6`, `Marcha`, `Emergencia_NC` |
| Motores y cilindros | Nombre del enunciado | `MA`, `MB`, `MC`, `CW`, `CZ`, `CX` |
| Señales al robot | `PLC_` + nombre | `PLC_CajaEnLectura` |
| Señales del robot | `RB_` + nombre | `RB_ResNegro` |
| Pantalla | `HMI_` + nombre | `HMI_Marcha` |
| Simulación | `Sim_` + nombre | `Sim_Lectura1` |
| Tiempos | `T_` + nombre | `T_Lectura` |
| Contadores | `Cnt` + nombre | `CntNegras` |
| Bloques | `FB_`, `FC_`, `DB_`; instancias `<nombre>_Inst` | `FB_Cinta`, `MB_Inst` |
| Flancos / temporizadores locales | prefijo `r` / `t` | `rP6`, `tLect` |

Datos internos (no E/S): defínelos dentro del bloque (variables *Static* o *Temp*), nunca en marcas `%M` sin nombre. Y NO uses nombres con espacios, tildes o `ñ`.

**Cómo sé que salió bien:** hacer clic en cualquier contacto y ver su nombre (nunca `%I…`), y la referencia cruzada muestra cada `P1…P6` usado en `FB_Secuencia` o `FC_Seguridad`.

---

*Nota final.* Las asignaciones de dirección (I0.6 y I0.7, CW y CX) tienen discrepancias abiertas en `tabla_variables.csv`: verifícalas con el cableado real de la mesa antes de la prueba final. La decisión sobre el negro en modo cíclico queda pendiente con el docente (el SCL asume que sigue la ruta blanca).
