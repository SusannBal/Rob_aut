# 13 · HMI: pantalla Inicio, botón PARO y nombres vigentes (11-dic-2026)

## 1. Cambios hechos en el HMI (HMI_1, KTP400 Basic, 192.168.125.67)

| Cambio | Detalle |
|---|---|
| Pantalla **Inicio** | 6 botones grandes (3×2): Proceso, Ajustes, Alarmas, Curvas, Recetas, Usuario. Cada uno hace `ActivateScreen`. |
| Pantalla de arranque | Runtime settings → Start screen = **Inicio** (antes Proceso). |
| Botón **Inicio** | Está en la plantilla (esquina superior izquierda) → aparece en todas las pantallas. |
| Botón **PARO** (pantalla Proceso, rojo, bajo RECONOCER) | `SetBitWhileKeyPressed` sobre el HMI tag `HMI_ParoSim` (DB `HMI` DBX0.3). Visible **solo cuando Etapa está entre 1 y 97** (mesa en marcha). |
| **Ayuda "?"** (plantilla, esquina superior derecha) | Botón "?" → `ActivateScreen Ayuda`. La pantalla **Ayuda** tiene el texto (blanco) y el botón **VOLVER** (`ActivatePreviousScreen`). (Primer intento con tarjeta emergente en la plantilla se descartó: se veía encima del sinóptico en el editor.) El tag interno `Ayuda_Visible` quedó sin uso. |
| **Estado grande** (pantalla Inicio, abajo) | Campo simbólico (salida) `Etapa` con lista `Estado_Texto` (0 DETENIDO, 1–97 EN MARCHA, 98 EMERGENCIA, 99 FALLA), fuente 19 px centrada. Al lado, campo `RB_Listo` con lista `Robot_Texto` ("Robot ABB · listo / no listo"). Sin solapes. |
| Tags cruzados CW/CX | `Q4_CW` → PLC tag `Q6_CW`; `Q6_CX` → PLC tag `Q4_CX`. |
| Polling | 100 ms en sensores, motores, cilindros y Etapa. |
| PUT/GET | Activado en PLC_1 (sin esto el panel mostraba ###). |

## 2. Cómo actúa el PARO

`FC_Seguridad`, red 1: `EmergenciaOK = M_Emergencia_OK AND NOT "HMI".HMI_ParoSim`. Al pulsar PARO, `EmergenciaOK` cae a 0 → etapa 98, salidas a 0, alarma de emergencia. Se rearma con RECONOCER.

- **No sustituye la seta física** (I0.7, NC). Es un paro por pantalla.
- El botón se oculta al entrar a 98/99 y en reposo (Etapa 0).
- El bit se suelta solo al soltar el botón; la descarga del HMI lo deja en FALSE.

## 3. Nombres vigentes (los documentos 04, 05B–D, 06, 07 y DISENO_* usan nombres anteriores)

| Salida | Nombre vigente (tag PLC) | Dirección |
|---|---|---|
| Motor A | `Q1_MA` | Q0.0 |
| Motor C | `Q3_MC` | Q0.1 |
| Motor B | `Q2_MB` | Q0.2 |
| Cilindro CX | `Q4_CX` | Q0.3 |
| Cilindro CZ | `Q5_CZ` | Q0.4 |
| Cilindro CW | `Q6_CW` | Q0.5 |

Entradas: P1–P6 = I0.0–I0.5; **Marcha = I0.6**; **Seta = I0.7 (NC)**. En los documentos viejos aparecen `I7_Emergencia_NC`/`I8_Marcha` y `Q4_CW`/`Q6_CX` con el cruce anterior: **vale lo de esta tabla**.

## 4. Pendiente (no hecho todavía)

- Descargar al PLC el cambio de FB_Principal_SCL (sección 6) y al panel el HMI; probar la pantalla Pruebas con la mesa en MARCHA.
- Modo día/noche: solo documentado en 05D §6, sin verificar.
- Prueba "no seguro" y plan del brazo (doc 11).
- Limpiar la tabla `tabla_pruebas_conexion` (valores Modify TRUE sobrantes en HMI_Marcha y HMI_Ciclico).

## 5. Pantalla Pruebas (inyección de resultado) — PENDIENTE DE DESCARGAR

- **HMI**: pantalla *Pruebas* con botones NEGRA / BLANCA / NO SEGURO (Press = SetBit, Release = ResetBit: el resultado vale solo mientras se mantiene pulsado) y un campo con el `Resultado` actual. Se entra desde **Ajustes → PRUEBAS**.
- **PLC** (compilado sin errores, aún sin descargar): marcas nuevas `Prueba_Negro %M200.6`, `Prueba_Blanco %M200.7`, `Prueba_NoSeguro %M201.0` (tabla de variables por defecto). En `FB_Principal_SCL` las tres entradas de resultado pasan a `RB_ResX := "DB_Robot".RB_ResX OR "Prueba_X"`. Con ellas en FALSE el comportamiento es idéntico al anterior; el resto del programa y el protocolo TCP no cambian.
- Uso: mesa en MARCHA; cuando la caja llegue a lectura, mantener pulsado el botón hasta que la etapa avance (la etapa 21 espera que el resultado baje).
- Descarga PLC: solo "Software (only changes)", con backup previo; nunca descarga completa.

## 6. Para Ubuntu

"Solo cambió el HMI (Inicio con estado y robot, Ayuda, PARO por pantalla, pantalla Pruebas). En el PLC solo se añadió un OR con 3 marcas de prueba al resultado (sin descargar aún; con las marcas en FALSE no cambia nada). El protocolo TCP no cambió. No reinicies el servidor. Si pulsan PARO en pantalla, el PLC pasa a emergencia (bit3 de PLC→PC = 1). Cuando se pulse un botón de Pruebas, la etapa 20 recibirá un resultado aunque tú no lo envíes: no mandes resultados en esa prueba."

## 7. Pantalla Recetas = tiempos de cilindros (nuevo)

- Se quito la vista de recetas estandar. Ahora **Recetas** tiene 4 filas: `CW`, `CZ`, `CX`, `RET` (ms) con cuadro de valor y botones **-** / **+** (paso 100 ms, limites 200 a 10000 ms en el tag).
- Dos botones de receta: **RECETA NORMAL** (1500/1500/1500/1000) y **RECETA LENTA** (2500/2500/2500/1500).
- PLC: el DB `HMI [DB2]` tiene 4 variables nuevas (DInt, ms): `T_CW_ms`, `T_CZe_ms`, `T_CX_ms`, `T_Ret_ms` (offsets 30, 34, 38, 42). `FB_Principal_SCL` las pasa cada ciclo a `DB_Ajustes` (`T_CW`, `T_CZ_empuje`, `T_CX`, `T_Retorno`) con LIMIT 200 a 10000 ms.
- Tags HMI nuevos: `T_CW_ms`, `T_CZe_ms`, `T_CX_ms`, `T_Ret_ms`.
- Proceso: 5 rotulos sobre las casillas (NEGRAS, BLANCAS, RECIRC., PASO, LECT.); la 5.a casilla muestra `Resultado`. Las 8 cajas cambian de color con `Resultado`: 0 gris, 1 negro, 2 blanco, 3 naranja.
- **Al descargar el PLC se reinicializa el DB HMI** a sus valores iniciales (2000/1000/4600/25000/15000 ms y 1500/1500/1500/1000 ms).
