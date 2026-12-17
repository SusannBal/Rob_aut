# 06 · HMI, alarmas y diagnóstico

## Índice
1. Estado · 2. Alarmas (FC_Alarmas, FC_HMI_Alarmas) · 3. Diagnóstico · 4. HMI: tags y pantallas · 5. Cambio de un tiempo desde Ajustes (cadena E) · 6. Problema de los cinco tags · 7. Fallas · 8. Defensa · 9. Sin comprobar

> **Actualización:** también se revisaron Inicio, Curvas, Usuario, Ayuda y el editor *HMI alarms* (4 alarmas discretas, bits 8–11 de `HMI.Alarms`, sin *acknowledge tag*). Detalle y pendientes (animaciones) en `08`. Nota: el texto de Ayuda dice "PARO detiene (solo en marcha)", pero la lógica baja EmergenciaOK en cualquier etapa.

## 1. Estado
- FC_Alarmas [FC6], FC_HMI_Alarmas [FC13], FC_Diagnostico_Sensores [FC19]: [VISTO EN TIA].
- HMI: tabla "Default tag table [49]" [VISTO EN TIA]; pantallas **Ajustes, Proceso, Pruebas, Recetas, Alarmas** abiertas en el editor y varios eventos [VISTO EN TIA]. **Inicio, Curvas, Usuario, Ayuda** y el editor *HMI alarms* se revisaron después (ver `08`). Las animaciones (incluida la visibilidad/habilitación de botones): [PENDIENTE].
- Todo es offline/editor: no vi el panel real ni lo que muestra en este momento.

## 2. Alarmas

### FC_Alarmas [FC6]
**A.** 06_Alarmas_y_HMI → FC_Alarmas [FC6] → Networks 1–12 (KOP). Lo llama Main red 4.
| Red | Lógica | Efecto |
|---|---|---|
| 1 | NC `#EmergenciaOK` → bobina | `AlarmaEmergencia` = emergencia presente |
| 2 | `#Etapa = 98` → SET | mantiene la alarma aunque se libere la seta |
| 3–5 | `Reconocer_Cmd AND EmergenciaOK AND RB_Listo` → RESET | borra AlarmaVigilancia / AlarmaComunicacion / AlarmaRobotSinRespuesta |
| 6–8 | `Falla_Vigilancia` / `Falla_Robot` / `Falla_Enlace` → SET | activa la alarma correspondiente (después de los reset, así una falla vigente prevalece) |
| 9–12 | alarma específica → `AlarmaActiva` | bandera general |
Nota: RESET exige `RB_Listo`: con el enlace caído no se pueden borrar las alarmas.

| Alarma | Se activa por | Se borra con |
|---|---|---|
| Emergencia (bit 8) | seta/PARO o etapa 98 | soltar seta + salir de 98 |
| Comunicación (bit 9) | `Falla_Enlace` (RB_Listo=0 en marcha) | RECONOCER con emergencia sana y RB_Listo |
| Vigilancia (bit 10) | `tVig.Q` (caja no llegó al sensor) | RECONOCER |
| Robot sin respuesta (bit 11) | `tRobot.Q` | RECONOCER |

### FC_HMI_Alarmas [FC13]
4 redes: `"DB_Alarmas".Alarma*` → bits `"HMI".Alarms.%X8 … %X11`. (Los comentarios de red 3 y 4 conservan "Red 3 –"/"Red 4 –".) El visor de alarmas del HMI interpreta esos bits [DEDUCIDO; editor *HMI alarms* no abierto].

**Acusar vs. reconocer.** *Reconocer* (botón RECONOCER → `HMI_Reconocer` → lógica de FC_Alarmas/secuencia) cambia el estado del PLC. *Acusar* un aviso en el visor: en las 4 alarmas discretas que revisé no hay *acknowledge tag* y sus eventos Incoming/Outgoing/Acknowledge no tienen funciones, así que para esas alarmas no escribe ninguna variable del PLC. No inspeccioné otros objetos ni eventos del HMI, así que no lo generalizo. No asumas que un aviso con hora antigua sigue activo: mira su estado (activo/ido) y la hora.

## 3. Diagnóstico
FC_Diagnostico_Sensores (SCL, 21 líneas) [VISTO EN TIA]:
```scl
IF "DB_Diagnostico".Reset_Conteo THEN Conteo_S4 := 0; Conteo_S5 := 0; Conteo_S6 := 0;
ELSE
  IF "I4_P4" AND NOT "DB_Diagnostico".Ant_S4 THEN "DB_Diagnostico".Conteo_S4 := ... + 1; END_IF; ...
END_IF;
"DB_Diagnostico".Ant_S4 := "I4_P4"; Ant_S5 := "I2_P2"; Ant_S6 := "I6_P6";
```
Cuenta flancos de P4, P2, P6 (los nombres S4/S5/S6 no coinciden con P2: S5 ← I2_P2). Lee las entradas físicas `I*_P*` directamente (no las marcas). Es solo informativo; no altera la secuencia. Un FC no tiene memoria, por eso el "anterior" vive en DB_Diagnostico.

## 4. HMI

**Tags [VISTO EN TIA]** (49): AlarmaActiva/Comunicacion/Emergencia/RobotSinRespuesta/Vigilancia → `DB_Alarmas.*`; Alarms → `HMI.Alarms`; CntBlancas/Negras/Recirc, Etapa, Resultado → `DB_Secuencia.*`; HMI_Ciclico/Marcha/ParoSim/Reconocer → `HMI.*`; M_P1–M_P6, Prueba_*, Q1_MA…Q6_CW → marcas/salidas; RB_FueraDeZona, RB_Listo → `DB_Robot`; T_*_ms. Conexión `HMI_Connection_1` a PLC_1, **symbolic access**, ciclos 100 ms–1 s.

| Pantalla | Contenido [VISTO EN TIA] | Eventos vistos |
|---|---|---|
| Proceso | MARCHA, selector NORM/CÍCL, RECONOCER, PARO; NEGRAS, BLANCAS, RECIRC., PASO, LECT.; textos EMERGENCIA/FALLA; dibujo con sensores P1–P6, MA, MB, MC, CX, CZ, CW | **BotonMarcha**: Release → `ResetBit HMI_Marcha` (Press: no abierto). **BotonReconocer**: Release → `ResetBit HMI_Reconocer`. **PARO**: Press → `SetBitWhileKeyPressed(HMI_ParoSim, bit 0)` |
| Ajustes | 5 filas: P6 a lectura, P3 a cilindro CZ, P1 a punto de retiro, Límite sensor/zona, Espera máx. robot; botones −100/+100 (filas 1–3) y −500/−250/+250/+500 (filas 4–5); PRUEBAS, Restaurar | −100: `DecreaseTag(T_LecturaN_ms, 100)`; **Restaurar**: `SetTag` T_LecturaN_ms=1850, T_CZN_ms=2400, T_FinN_ms=4600, T_VigilanciaN_ms=25000 (y más abajo, no leídos completo) |
| Recetas | CW, CZ, CX, RET (ms) con −/+; RECETA NORMAL, RECETA LENTA | RECETA NORMAL: `SetTag` T_CW_ms=1500, T_CZe_ms=1500, T_CX_ms=1500, T_Ret_ms=1000 (visibles 4 primeras) |
| Pruebas | NEGRA, BLANCA, NO SEGURO; texto "Con la mesa en MARCHA, MANTÉN pulsado un botón cuando la caja llegue a lectura." | NEGRA: Press `SetBit Prueba_Negro`; Release `ResetBit Prueba_Negro` |
| Alarmas | visor (No., Time, Date, Text) + RECONOCER | no revisados |
| Inicio, Curvas, Usuario, Ayuda | [VISTO EN TIA] (ver `08`); animaciones [PENDIENTE] | |

**Funciones del sistema:** `SetBit`/`ResetBit` ponen/quitan un bit (Press/Release → botón "mantenido"); `SetBitWhileKeyPressed` pone el bit mientras se pulsa; `IncreaseTag`/`DecreaseTag` suman/restan un valor; `SetTag` escribe un valor fijo.
**Animaciones:** no abrí la pestaña Animations; un dibujo que cambia de color solo refleja el estado de la variable (por ejemplo `Q1_MA`), **no** confirma el movimiento físico.

## 5. Cambio de un tiempo desde el HMI (ejemplo E)

```
campo "P6 a lectura" (I/O field_6, Mode: Output, formato 99999)
 → tag HMI T_LecturaN_ms  [VISTO EN TIA, General → Process → Tag]
 → PLC tag HMI.T_Lectura_ms  (DInt)  [VISTO EN TIA, campo "PLC tag" de la misma pantalla]
 → FB_Principal_SCL: DB_Ajustes.T_Lectura := DINT_TO_TIME(LIMIT(200, HMI.T_Lectura_ms, 30000))
 → #Sec(T_Lectura := DB_Ajustes.T_Lectura)
 → PT de #tLect (TON_TIME) en FB_Secuencia_SCL
```
- El campo mostrado es de **salida** (Mode: Output): muestra el valor; el cambio se hace con los botones −100/+100 (`DecreaseTag/IncreaseTag` sobre `T_LecturaN_ms`) [VISTO EN TIA]. El segundo campo de cada fila no lo abrí [PENDIENTE].
- Los tags `T_LecturaN_ms`, `T_CZN_ms`, `T_FinN_ms`, `T_VigilanciaN_ms` (…N) son los **tags nuevos**; la variable del PLC sigue siendo `HMI.T_Lectura_ms`. No los confundas.
- LIMIT: si el panel pide 100 → DB_Ajustes recibe 200 ms; 1850 → 1850; 40000 → 30000.
- **Start value ≠ valor actual:** 1850 es el Start value del DB y el valor que carga *Restaurar*; el valor vigente en la CPU/panel [PENDIENTE: online].
- Diferencia entre fuentes: Start value de T_CZ_ms=2400 (DB y Restaurar) vs. 1000 de guías antiguas; el informe actual dice 2400. No elijo uno sin ver el valor online.

## 6. El problema de los cinco tags de Ajustes
Observado (guía 07 y sesión): un campo ligado a un tag antiguo mostraba un valor equivocado/0 mientras que un tag nuevo apuntando a `HMI.T_Lectura_ms` mostraba 2000 y otro ligado a `T_CW_ms` mostraba 1500. Se crearon tags nuevos (…N) y se ligaron los campos y botones (lo comprobé hoy en `Properties`/`Events`). **La causa interna exacta no quedó demostrada**; no la afirmes. Antes del `###` se resolvió activando PUT/GET (memoria del proyecto). [MESA reportado; TIA hoy: enlace actual visto]

## 7. Fallas y diagnóstico
| Caso | Qué revisar primero | Valor esperado / lectura |
|---|---|---|
| El panel cambia un número pero el PLC no | tag del campo (`PLC tag` en General), PUT/GET, acceso absoluto al DB HMI | PLC tag = `HMI.T_*_ms`; el valor online del DB cambia (online) |
| Alarma antigua en el visor | estado y hora del aviso; bits `HMI.Alarms` online | si bit=0 y el aviso sigue, es histórico/no acusado |
| Prueba_* activa | variables `Prueba_*` online | deben ser 0 en operación real |
| Etapa en 98/99 | `Etapa` y las alarmas; RECONOCER, seta, `RB_Listo` | 98: soltar seta+reconocer; 99: reconocer con RB_Listo=1 |
Nada de forzar salidas ni descargar durante una prueba sin coordinación y supervisión del docente.

## 8. Defensa
- 20 s: "El HMI lee y escribe variables simbólicas del DB HMI y de DB_Secuencia; los tiempos se editan con botones que suman o restan 100 ms al tag y el PLC los limita y convierte antes de usarlos."
- Mostrar: Ajustes → campo → General (Tag/PLC tag) → botón → Events; luego FB_Principal_SCL `LIMIT`.
- Repregunta: "¿Qué pasa si el HMI escribe 5 ms?" → el PLC usa 200 ms (LIMIT).
- Error: decir que el HMI define el tiempo directamente; el PLC lo limita.

## 9. Sin comprobar
Pantallas Inicio, Curvas, Usuario, Ayuda; HMI alarms; animaciones; segundo campo de cada fila de Ajustes; Press de MARCHA/RECONOCER; lo que muestra el panel físico; valores online.
Práctica: (1) ¿Cuál es el tag del campo "P6 a lectura"? `T_LecturaN_ms`. (2) ¿Y la variable PLC? `HMI.T_Lectura_ms`. (3) ¿Qué función usa PARO? `SetBitWhileKeyPressed`.
