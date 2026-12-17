# 04 · Cintas, cilindros y salidas

## Índice
1. Estado · 2. FC_Cintas_SCL · 3. FC_Cilindros_SCL · 4. FC_Habilitar_Salida · 5. FC_Salidas · 6. Tablas de verdad · 7. Orden→mando→salida · 8. Limitaciones (sin finales de carrera) · 9. Defensa · 10. Sin comprobar y práctica

> **Actualización:** FC_Cintas_SCL y FC_Cilindros_SCL se abrieron en pantalla; el código coincide con el export (ver `08`). Léelos como [VISTO EN TIA].

## 1. Estado
- FC_Habilitar_Salida [FC3] y FC_Salidas [FC7]: [VISTO EN TIA] (FC_Salidas redes 2–6 vistas; red 1 por tabla de tags).
- FC_Cintas_SCL [FC17] y FC_Cilindros_SCL [FC16]: **[EXPORT]** (no los abrí en pantalla; no comparados con el bloque abierto). Búscalos en `03_Cintas_y_Cilindros`.

## 2. FC_Cintas_SCL [FC17]
**A.** PLC_1 → Program blocks → 03_Cintas_y_Cilindros → FC_Cintas_SCL [FC17]. **B.** Convierte órdenes de MA/MB/MC en mandos de motor; lo llama FB_Principal_SCL (sección 2).
**C. Interfaz:** Input MA/MB/MC_Orden, CW/CZ/CX_Orden, CW/CZ/CX_Salida (estado actual del mando M_CW…), EmergenciaOK; Output Mando_MA/MB/MC, Rechazo; Temp Permiso. Es **FC** sin memoria: todo se recalcula cada scan.
```scl
#Permiso := #EmergenciaOK
            AND NOT (#CW_Orden OR #CZ_Orden OR #CX_Orden)
            AND NOT (#CW_Salida OR #CZ_Salida OR #CX_Salida);
#Mando_MA := #MA_Orden AND #Permiso;   (idem MB, MC)
#Rechazo  := (#MA_Orden OR #MB_Orden OR #MC_Orden) AND NOT #Permiso;
```
Línea por línea: `Permiso` vale 1 solo si hay emergencia sana **y** ningún cilindro está pedido ni activo. Cada motor = su orden AND permiso (no hay SET/RESET: al caer el permiso se apaga solo). `Rechazo` es diagnóstico (hay una cinta pedida pero bloqueada). Si falta la señal de estado del cilindro, `CW_Salida` queda 0 y el permiso no se bloquea por ese lado: el enclavamiento depende de las marcas `M_*`, no de sensores de posición.

## 3. FC_Cilindros_SCL [FC16]
```scl
#Permiso   := #EmergenciaOK AND NOT (#MA_Salida OR #MB_Salida OR #MC_Salida);
#Mando_CW  := #CW_Orden AND #Permiso AND #RB_FueraDeZona;
#Mando_CZ  := #CZ_Orden AND #Permiso;
#Mando_CX  := #CX_Orden AND #Permiso;
#Rechazo   := (#CW_Orden OR #CZ_Orden OR #CX_Orden) AND (NOT #Permiso OR (#CW_Orden AND NOT #RB_FueraDeZona));
```
Un cilindro solo empuja con las tres cintas detenidas; CW exige además el brazo fuera de zona (`RB_FueraDeZona`, que llega de Ubuntu). Sin esa señal (enlace caído = 0), CW **no** se activa, y en la etapa 31 `tCW` no cuenta; la etapa queda "vigilando" y vencerá `tVig` → 99.

**Tabla de verdad de CW (simplificada: todas las demás órdenes/permisos en el valor indicado)**

| CW_Orden | Permiso (EmergenciaOK y cintas paradas) | RB_FueraDeZona | Mando_CW |
|---|---|---|---|
| 1 | 1 | 1 | **1** |
| 1 | 1 | 0 | 0 |
| 1 | 0 | 1 | 0 |
| 0 | 1 | 1 | 0 |

Nota: en la etapa 31 la propia secuencia da `CW_Orden := RB_FueraDeZona`, de modo que la orden misma ya depende de la señal; FC_Cilindros repite la condición (doble protección).

## 4. FC_Habilitar_Salida [FC3]
**A.** 04_Salidas → FC_Habilitar_Salida [FC3] → Network 1 (KOP) [VISTO EN TIA]. Título: "Habilitar una salida física con la emergencia".
```
#Orden ──| |──┬── #EmergenciaOK ──| |──( )── #Salida
```
Contactos **en serie**: `Salida = Orden AND EmergenciaOK`. Es un FC reutilizado seis veces: un solo lugar de lógica (rúbrica A1: sin código copiado).

| Orden | EmergenciaOK | Salida |
|---|---|---|
| 0 | 0 | 0 |
| 0 | 1 | 0 |
| 1 | 0 | 0 |
| 1 | 1 | **1** |

(La tabla simplifica: la orden que llega ya pasó por los enclavamientos.)

## 5. FC_Salidas [FC7]
**A.** 04_Salidas → FC_Salidas [FC7] → Networks 1–6 [VISTO EN TIA]. Input `#EmergenciaOK`. Cada red llama `FC_Habilitar_Salida(Orden := marca, EmergenciaOK := #EmergenciaOK, Salida => %Q)`.

| Red | Orden (marca) | Salida física |
|---|---|---|
| 1 | M_MA %M200.0 | Q1_MA %Q0.0 |
| 2 | M_MB %M200.1 | Q2_MB %Q0.2 |
| 3 | M_MC %M200.2 | Q3_MC %Q0.1 |
| 4 | M_CW %M200.3 | Q6_CW %Q0.5 |
| 5 | M_CZ %M200.4 | Q5_CZ %Q0.4 |
| 6 | M_CX %M200.5 | Q4_CX %Q0.3 |

Ojo con el orden: `Q2_MB` es `%Q0.2` y `Q3_MC` es `%Q0.1` (no siguen el número). **Escribir una misma salida desde dos bloques haría que ganara el último que se ejecute**; aquí solo FC_Salidas escribe `%Q`.

## 6. Orden → mando → salida (ejemplo MB)
`Etapa 10` → `MB_Orden`=1 (FB_Secuencia_SCL) → `FC_Cintas_SCL` (`Mando_MB` = orden AND permiso) → `"M_MB" := #Mando_MB` (FB_Principal_SCL) → `FC_Salidas` red 2 → `FC_Habilitar_Salida` (AND EmergenciaOK) → `Q2_MB %Q0.2`. Todo esto es lógica del PLC [VISTO EN TIA / EXPORT]. Que el motor realmente gire: [MESA, reportado: motores y válvulas ida y vuelta bien]. **Una salida activa no confirma el movimiento**; solo mirar la mesa lo confirma.

| Entrada o dato | De dónde viene | Qué hace | Resultado | A dónde va |
|---|---|---|---|---|
| MB_Orden | FB_Secuencia_SCL | AND permiso | Mando_MB | `M_MB` |
| M_MB | FB_Principal_SCL | AND EmergenciaOK | Salida | `%Q0.2` |
| CX_Orden | secuencia (71) | AND permiso | Mando_CX | `M_CX` → `%Q0.3` |

## 7. Sin finales de carrera
No hay sensores de posición de cilindro en el programa; se controlan por **tiempo** (T_CW, T_CZ_empuje, T_CX, T_Retorno) [EXPORT, comentarios del código]. Válvulas **monoestables** (retroceden al desenergizar; supuesto del enunciado 4.8). Consecuencia: el PLC no detecta un cilindro atascado, sin aire o una válvula averiada; el programa seguiría la secuencia. Los "forzados de CX y CZ" que reportaste durante diagnósticos son pruebas físicas manuales; no tengo registro de ellos [PENDIENTE].

## 8. Defensa
- 20 s: "Cada actuador pasa por tres capas: la secuencia da una orden, FC_Cintas y FC_Cilindros la convierten en mando con enclavamientos, y FC_Salidas, vía FC_Habilitar_Salida, la saca por la salida solo si la emergencia está sana."
- Mostrar: FC_Cintas_SCL `Permiso`; FC_Cilindros_SCL `Mando_CW`; FC_Habilitar_Salida; FC_Salidas red 2.
- Repregunta: "¿Cómo sabes que el cilindro llegó?" → No lo sé por sensor; se controla por tiempo; no hay finales de carrera conectados.
- Error común: decir que la salida activa prueba que el cilindro se movió.

## 9. Sin comprobar · Práctica
Sin comprobar: código de FC_Cintas/Cilindros en pantalla; red 1 de FC_Salidas abierta; cableado real salida-actuador; valores online.
Práctica: (1) ¿Quién controla CW? FB_Secuencia_SCL (orden) → FC_Cilindros_SCL (Mando_CW) → M_CW → FC_Salidas red 4 → Q6_CW. (2) ¿Qué pasa si `RB_FueraDeZona`=0 en la etapa 31? CW no actúa; tVig vencerá → 99. (3) ¿Puede MA girar con CX activa? No: `Permiso`=0.
