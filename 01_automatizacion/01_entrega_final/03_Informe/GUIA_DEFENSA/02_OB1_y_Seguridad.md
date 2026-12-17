# 02 · Main [OB1] y Seguridad

## Índice
1. Estado de revisión y fuentes · 2. Main [OB1] · 3. FC_Seguridad · 4. Tablas de verdad · 5. Scans: MARCHA y EMERGENCIA · 6. Defensa · 7. Sin comprobar y práctica

## 1. Estado
Proyecto: `Clasificacion_Cajas_TCP_FINALV2-H_20261215_1027`, offline. Main, FC_Seguridad: [VISTO EN TIA] (todas las redes). Lo que hace `FB_Secuencia_SCL` ante emergencia: [EXPORT]. Sin Monitor values. Ver etiquetas en `00_LEEME`.

## 2. Main [OB1]

**A. Ubicación:** PLC_1 → Program blocks → `Main [OB1]` → Networks 1–10. Título del bloque: "Main Program Sweep (Cycle)" (el predeterminado).
**B. Para qué sirve:** el sistema operativo lo ejecuta en **cada scan**. Aquí solo contiene llamadas; no tiene lógica propia (buena estructura).
**C. Interfaz [VISTO EN TIA]:** variables **Temp** `#EmergenciaOK`, `#Marcha_Cmd`, `#Reconocer_Cmd`, `#Falla_Vigilancia`, `#Falla_Robot`, `#Falla_Enlace`. Son "cables internos" del OB1 que se pasan de un bloque a otro; **Temp** porque se recalculan cada scan y no necesitan memoria.

| Red | Contenido [VISTO EN TIA] | Entra | Sale |
|---|---|---|---|
| 1 | `FC_Entradas` | (globales) | M_P1…M_P6, M_Emergencia_OK, M_Marcha |
| 2 | `FC_Seguridad` | M_Emergencia_OK, M_Marcha, HMI | `#EmergenciaOK`, `#Marcha_Cmd`, `#Reconocer_Cmd` |
| 3 | SCL (2 llamadas, abajo) | los tres anteriores | `#Falla_*` |
| 4 | `FC_Alarmas` | Etapa, Falla_*, Reconocer, EmergenciaOK, RB_Listo | DB_Alarmas (AlarmaEmergencia, AlarmaActiva, …) |
| 5 | `FC_Salidas` | `#EmergenciaOK` + marcas M_MA…M_CX | salidas `%Q0.0…%Q0.5` |
| 6 | `FC_HMI_Alarmas` | DB_Alarmas | `"HMI".Alarms` bits 8–11 |
| 7 | `FC_HMI_Animaciones` | marcas/salidas | `"HMI".Trend_MA/MB/P6` |
| 8 | vacía ("Reservada: sin logica") | | |
| 9 | `FC_Diagnostico_Sensores` | I4_P4, I2_P2, I6_P6 | DB_Diagnostico |
| 10 | vacía | | |

Red 3 (SCL, texto real):
```scl
"FC_Enlace_PC"();
"FB_Principal_SCL_DB"(EmergenciaOK := #EmergenciaOK,
                      Marcha_Cmd := #Marcha_Cmd,
                      Reconocer_Cmd := #Reconocer_Cmd,
                      Falla_Vigilancia => #Falla_Vigilancia,
                      Falla_Robot => #Falla_Robot,
                      Falla_Enlace => #Falla_Enlace);
```
`:=` entrega un dato al bloque (Input); `=>` recibe un resultado (Output). `"FB_Principal_SCL_DB"` es el **DB de instancia** del FB; se llama por el nombre del DB, no del FB. El comentario de la red dice que el enlace envía lo publicado en el scan anterior. [VISTO EN TIA]

**Llamadas directas desde OB1:** FC_Entradas, FC_Seguridad, FC_Enlace_PC, FB_Principal_SCL (DB16), FC_Alarmas, FC_Salidas, FC_HMI_Alarmas, FC_HMI_Animaciones, FC_Diagnostico_Sensores. **Anidadas:** `FB_Secuencia_SCL` (multiinstancia `Sec`), `FC_Cintas_SCL`, `FC_Cilindros_SCL` dentro de FB_Principal_SCL; `FC_Habilitar_Salida` ×6 dentro de FC_Salidas; `FB_Comm_PC` (instancia `DB_Comm_PC`) dentro de FC_Enlace_PC. `FB_Secuencia [FB1]` no aparece llamado: las referencias cruzadas que consulté solo muestran su DB de instancia [VISTO EN TIA].

**Orden y por qué (razón deducida; los comentarios solo documentan el de la red 3):** entradas → seguridad → secuencia (con el enlace antes) → alarmas → salidas → HMI. Si se alterara el orden, los datos se desfasarían un scan (p. ej. salidas antes de la secuencia reaccionarían un scan tarde). **No se midió** el efecto físico de un scan de retraso; no afirmo que sea visible [PENDIENTE].

**Defensa.** 20 s: "OB1 solo llama a los bloques en orden: entradas, seguridad, secuencia con la comunicación, alarmas, salidas y HMI." Mostrar: Main redes 1–5. Repregunta: "¿Por qué FC_Salidas va después de la secuencia?" → Para escribir las salidas con las órdenes del mismo scan ya calculadas. Error común: decir que FB_Secuencia [FB1] corre.

## 3. FC_Seguridad [FC2]

**A.** PLC_1 → Program blocks → 01_Entradas_y_Seguridad → FC_Seguridad [FC2] → Networks 1–3 (KOP) [VISTO EN TIA]. Título: "Seguridad: emergencia, marcha y reconocer".
**C. Interfaz:** Outputs `#EmergenciaOK`, `#Marcha_Cmd`, `#Reconocer_Cmd` (son los que recibe Main red 2). No abrí su tabla de interfaz; solo las vi en la llamada.

```
R1:  M_Emergencia_OK ──| |──┬──|/|── "HMI".HMI_ParoSim ──( )── #EmergenciaOK
R2:  M_Marcha ──| |──────────────────────────────────────( )── #Marcha_Cmd
R3:  "HMI".HMI_Reconocer (%DB2.DBX0.2) ──| |──────────────( )── #Reconocer_Cmd
```
Red 1: contactos **en serie** (AND): seta sana Y NOT paro del panel. Red 2: la marcha como **nivel**; el flanco lo toma `rMarcha` en la secuencia. Red 3: reconocer del panel.

## 4. Tablas de verdad

**EmergenciaOK = M_Emergencia_OK AND NOT HMI_ParoSim** (simplificación: solo la red 1; la secuencia también exige otras condiciones para operar)

| M_Emergencia_OK | HMI_ParoSim | EmergenciaOK |
|---|---|---|
| 1 | 0 | **1** |
| 1 | 1 | 0 |
| 0 | 0 | 0 |
| 0 | 1 | 0 |

La emergencia se comporta como "nivel": mientras valga 0 nada puede operar. PARO del HMI usa `SetBitWhileKeyPressed(HMI_ParoSim)` [VISTO EN TIA]: el bit es 1 mientras el dedo está sobre el botón.

## 5. Scans (lógicos, [DEDUCIDO] del código; sin traza real)

**MARCHA.** Scan n: el panel escribe `HMI_Marcha`=1 (asíncrono) o llega `I7_Marcha`.

| Scan | Etapa al comenzar | Entrada | Qué pasa en el programa | Etapa al terminar |
|---|---|---|---|---|
| n | 0 | M_Marcha=0→1 | `rMarcha.Q`=1 un scan. CASE 0: `rMarcha.Q AND EmergenciaOK AND RB_Listo AND sin fallas` → `Resultado:=0; Etapa:=10`. `MB_Orden`=FALSE en este scan (el CASE ya pasó) | 10 |
| n+1 | 10 | M_Marcha=1 (si sigue pulsado) | `rMarcha.Q`=0. Etapa 10 → `MB_Orden:=TRUE` → FC_Cintas → `M_MB` → FC_Salidas → `%Q0.2` | 10 |

Si `RB_Listo`=0 (sin enlace Ubuntu) la condición de etapa 0 no se cumple y **no arranca** [DEDUCIDO]. Observado en mesa: la marcha arranca la secuencia con el sistema normal [MESA, reportado]. Que el motor gire: [MESA].

**EMERGENCIA, reconocimiento y nueva marcha.**

| Scan | Entrada | Efecto | Etapa |
|---|---|---|---|
| e | seta pulsada: `I8`=0 | FC_Entradas: `M_Emergencia_OK`=0 → FC_Seguridad: `EmergenciaOK`=0 → en la secuencia sección 3: `Etapa:=98` | 98 (desde cualquiera ≠98) |
| e (mismo scan) | | FC_Cintas/FC_Cilindros: permiso=0 → mandos 0; FC_Habilitar_Salida: `Orden AND EmergenciaOK`=0 → las 6 salidas 0 | 98 |
| e | | `PLC_Emergencia`=1 (publicado, enviado a Ubuntu en la siguiente trama); FC_Alarmas: `AlarmaEmergencia`=NOT EmergenciaOK=1 → `FC_HMI_Alarmas` → bit 8 → HMI muestra EMERGENCIA | 98 |
| e+k | seta liberada: `EmergenciaOK`=1 | sigue en 98 (no rearma sola); `Etapa=98` fija `AlarmaEmergencia` (red 2 de FC_Alarmas) | 98 |
| r | RECONOCER (flanco `rReconocer.Q`) con `EmergenciaOK`=1 | `Resultado:=0`; si hay falla pendiente → 99, si no → 0 | 0 |
| m | MARCHA nueva (flanco) con `RB_Listo` y sin fallas | → 10 | 10 |

Distingue: lo anterior es la **lógica del PLC**; que el cableado realmente pare los motores es [MESA]: reportaste que la seta física detiene todo y deja las 6 salidas en 0, aparece EMERGENCIA, RECONOCER permite una marcha nueva [MESA, reportado]. **No comprobado:** cable cortado de la seta. **No hay** evidencia de corte de potencia cableado ni de función de seguridad certificada: es parada por programa [PENDIENTE]. `PLC_Emergencia` llegó o no a Ubuntu: la lógica lo publica, la recepción en el robot [PENDIENTE] (sin traza).

## 6. Defensa
- 20 s: "La seta es NC y entra por I0.7; si se pulsa o se corta el cable, EmergenciaOK baja a 0. La secuencia va a la etapa 98 y cada salida se corta con Orden AND EmergenciaOK. Para volver hace falta soltar la seta, reconocer y dar una marcha nueva."
- 1 min: añade capas (secuencia, FC_Cintas/Cilindros, FC_Habilitar_Salida), alarma, señal al robot, y límite: parada por programa.
- Mostrar: FC_Entradas red 7 → FC_Seguridad red 1 → FB_Secuencia_SCL "3. Transiciones globales" → FC_Habilitar_Salida.
- Repregunta: "¿Es una función de seguridad certificada?" → No; es una parada por software; no se declara corte cableado.
- Error común: decir "corta la energía".

## 7. Sin comprobar y práctica
Sin comprobar: tabla de interfaz de FC_Seguridad; valores online; seta con cable cortado; recepción de `PLC_Emergencia` en Ubuntu.
Práctica: (1) Con PARO pulsado y seta sana, ¿EmergenciaOK? → 0. (2) ¿Qué evita que se rearme solo al soltar la seta? → etapa 98 exige flanco de RECONOCER y luego flanco de MARCHA. (3) ¿Qué diferencia hay entre `Marcha_Cmd` y `rMarcha.Q`? → nivel vs un scan.
Mostrar en TIA: Main redes 1–5; FC_Seguridad redes 1–3.
