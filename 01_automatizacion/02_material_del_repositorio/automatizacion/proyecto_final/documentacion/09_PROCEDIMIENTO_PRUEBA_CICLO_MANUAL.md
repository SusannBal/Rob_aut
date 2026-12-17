# 09 – Procedimiento para ejecutar una vuelta de prueba (a mano, desde el rearme)

Pasos para repetir la prueba del ciclo en el laboratorio **sin ayuda**, con el PLC real (192.168.125.30) y TIA Portal V20 en línea.
Estado de las pruebas del 11-dic-2026: ver `08_ESTADO_Y_PRUEBAS_ACTUALES.md`.

---

## 0. Seguridad (antes de todo)

- [ ] El docente está presente y la mesa está despejada.
- [ ] Una persona está **junto a la seta** (paro de emergencia) todo el tiempo.
- [ ] **No** pulses "Start all" ni descargues hardware durante la prueba. Si hay que descargar, usa solo *Software (only changes)* y **antes de mover la mesa**.
- [ ] Ubuntu: el servidor `servidor_pc.py --host 192.168.125.50 --puerto 2000` ya está corriendo. **No lo reinicies** (cortaría el enlace).

> **Cómo se aplica un valor (se usa en todos los pasos):** clic en la celda *Modify value* de la fila → `F2` → `Ctrl+A` → escribir el valor → `Enter` → casilla de la fila **marcada** → ícono **"Modify all selected values once and now"** (confirma con el tooltip; no confundir con las gafas Ctrl+T, que activan/apagan el monitoreo). Detalle completo en `10_PROCEDIMIENTO_CICLICO.md`, punto D. Para el modo cíclico, ver también ese documento.

## 1. Preparar TIA Portal

1. Conecta: *Go online* (Ctrl+K) al PLC_1. Debe quedar en RUN, enlace con el PC OK (`EnlaceOK` TRUE, `RB_Listo` TRUE).
2. Abre las dos tablas de observación (`Watch and force tables`):
   - **`Watch table_3`** (izquierda): para ver `DB_Secuencia.Etapa`, las salidas Q0.0–Q0.5 y los contadores.
   - **`tabla_pruebas_conexion`** (derecha): para dar órdenes con *Modify value* (Marcha, Reconocer, tiempos).
3. Activa el monitoreo con **Ctrl+T** (gafas). Si los valores se quedan grises, vuelve a pulsar Ctrl+T.
4. Pon el contador de diagnóstico a cero (opcional): `"DB_Diagnostico".Reset_Conteo` = TRUE y luego FALSE.

> En `Watch table_3`, `DB_Diagnostico` filas 28–30 son: **Conteo_S4 = P4**, **Conteo_S5 = P2** (reasignado), **Conteo_S6 = P6**.

## 2. Valores de tiempo en uso (solo en el PLC, no fijados)

| Variable | Dónde | Valor |
|---|---|---|
| `T_Lectura_ms` | `"HMI".T_Lectura_ms` | 2000 |
| `T_Fin_ms` | `"HMI".T_Fin_ms` | **4600** (valor final; se ajustó 600 → 3100 → 3800 → 4000 → 4400 → 4600) |
| `T_Vigilancia_ms` | `"HMI".T_Vigilancia_ms` | 25000 |
| `HMI_Ciclico` | `"HMI".HMI_Ciclico` | FALSE (una vuelta por Marcha) |

Se cargan con *Modify value* y la casilla marcada. **No** los pongas en `T_Vigilancia` por error: `T_Fin` es el tiempo después de P1.

## 3. Rearmar (si la etapa es 99 o 98)

1. Mira `DB_Secuencia.Etapa` en `Watch table_3`. Si es **99** (falla) o **98** (emergencia):
2. Retira la caja de la mesa.
3. Si fue la **seta**: desenclávala (gira) y confirma `I8_Emergencia` = TRUE.
4. En `tabla_pruebas_conexion`: pon `"HMI".HMI_Reconocer` en **TRUE**, aplica con *Modify all selected values once and now*, y luego **FALSE** y aplica otra vez.
5. Verifica `Etapa` = **0** y `DB_Alarmas.AlarmaVigilancia` = FALSE.
   - Si sigue en 99: repite el pulso. Si aún no sale, comprueba `RB_Listo` = TRUE y la seta sana.

## 4. Dar Marcha

1. Coloca la caja en la **cinta 2, antes de P4**. Mano fuera de la mesa. Persona en la seta.
2. En `tabla_pruebas_conexion`: `"HMI".HMI_Marcha` = **TRUE** → aplica; luego **FALSE** → aplica.
3. `Etapa` debe pasar a **10** (MB gira). Si se queda en 0, repite el pulso (el primero a veces no se registra).

## 5. Qué mirar durante la vuelta

| Etapa | Qué pasa | Sensor / salida |
|---|---|---|
| 10 | MB lleva la caja por P4, P5 hasta **P6** | contador P4 y P6 suben +1 |
| 11 | posicionamiento de lectura (`T_Lectura`) | caja debe quedar bajo CW |
| 20 / 21 | espera resultado de Ubuntu (negro/blanco/no seguro) | `CajaEnLectura`, `ResultadoRecibido` |
| 31 | **CW** empuja la caja a la cinta 3 | Q0.5 (`Q6_CW`) |
| 60 | MC + MA llevan la caja a **P2** | contador P2 (`Conteo_S5`) debe subir +1 |
| 61 | MA lleva la caja a **P1** | `I1_P1` |
| 62 | espera `T_Fin` junto a MA | – |
| 70 | fin (o CX si `HMI_Ciclico` = TRUE) | CX = Q0.3 (`Q4_CX`) |
| 0 | reposo: vuelta completa | – |
| 99 | **falla**: anota en qué etapa estaba y dónde quedó la caja | – |

Cada etapa de vigilancia (10, 60, 61…) cae a 99 si no ve el sensor en `T_Vigilancia` (25 s).

## 6. Después de la vuelta

- Apunta: etapa en que terminó, contadores P4/P2/P6 antes y después, y dónde quedó la caja.
- Si cayó en 99 **en la etapa 60**: compara `Conteo_S5` antes/después.
  - Sube +1 y aun así cae → el problema es otro (tiempo/posición).
  - **No sube** y el LED de P2 se encendió → P2 pierde el pulso (revisar filtro 0.4 ms y *pulse catch* en I0.1).
  - **No sube** y el LED **no** se enciende → sensor o posición mecánica de P2.
- Deja `HMI_Marcha`, `HMI_Reconocer` y `Reset_Conteo` en **FALSE**.

## 7. Modo cíclico (2 vueltas)

1. `"HMI".HMI_Ciclico` = TRUE y da Marcha como en el paso 4.
2. Cuando aparezca la etapa **10 por segunda vez**, pon `HMI_Ciclico` = FALSE: esa vuelta termina en reposo.
3. En la vuelta 2 se ha visto fallo en etapa 10 (no se ve P6 tras CX). Anota dónde queda la caja después de CX.

## 8. Fijar los tiempos (al terminar las pruebas)

1. *Go offline*.
2. Abre `DB_Ajustes [DB1]` y `HMI [DB2]` y escribe los **Start value**: `T_Lectura_ms`, `T_Fin_ms`, `T_Vigilancia_ms`.
3. Compila (Ctrl+B, 0 errores).
4. *Go online* → clic derecho en el bloque → *Download to device* → **Software (only changes)** (¡no la descarga completa!).
5. Confirma que el diálogo dice "Download software to device" y **no** "Stop all".

## 9. Mensaje para Ubuntu (en cada vuelta)

> Voy a dar Marcha. Ten el servidor respondiendo cada `CajaEnLectura` (negro/blanco). Si el PLC cae a falla es por vigilancia (no del enlace). **No reinicies el servidor.**
