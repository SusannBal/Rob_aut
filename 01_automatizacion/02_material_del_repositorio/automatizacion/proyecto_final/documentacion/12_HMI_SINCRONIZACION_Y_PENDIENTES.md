# 12 – HMI que no se sincroniza con el PLC, y lista de pendientes

Fecha: 11-dic-2026. PLC 192.168.125.30 · Laptop TIA 192.168.125.60 · Panel KTP400 Basic: **192.168.125.67 según el proyecto** (las guías 05B decían .40; vale lo que esté en el proyecto).

## 0. RESUELTO (11-dic-2026)

La causa del `###` era que **"Permit access with PUT/GET communication from remote partner" estaba desmarcado** en `PLC_1`. Pasos que lo arreglaron:
1. TIA **offline** (en línea las propiedades de la CPU salen en gris).
2. `PLC_1 → Properties → Protection & Security → Connection mechanisms → Permit access with PUT/GET` → marcar.
3. Compilar (0 errores) y **descargar el hardware** (el CPU pasa a STOP unos 35 s y vuelve a RUN; el enlace con Ubuntu cae y reconecta).
4. Los tiempos siguieron (2000 / 4600 / 25000); `HMI_Marcha`, `HMI_Reconocer` y `HMI_Ciclico` quedaron en FALSE.
5. El panel (IP 192.168.125.67) ya muestra datos.

Antes habían quedado descartados: IP y ping (el panel respondía), descarga del HMI (terminó con 0 errores) y variables (todas con `HMI_Connection_1`). Las secciones 1 y 2 de abajo se conservan como guía por si vuelve a pasar.

Detalle pendiente: en HMI tags, `Q4_CW` apunta al tag de PLC `Q4_CX`; corregir para que la animación de CW use `Q6_CW`.

## 1. Qué se vio

- Panel en `Proceso` y `Ajustes`: los campos numéricos muestran `###` y los tiempos `+0`; el texto de estado dice `DETENIDO`.
- Eso significa: el panel funciona (hora, pantallas), pero **no recibe datos del PLC**.
- En TIA, `HMI_1` → Connections: `HMI_Connection_1`, driver SIMATIC S7 1200, socio `PLC_1` (.30), Online marcada. Pantallas existentes: Ajustes, Alarmas, Curvas, Proceso, Recetas, Usuario. **No hay Inicio, Ayuda ni Pruebas.**

## 2. Arreglar la sincronización (hacer en este orden, parar al primer que lo arregle)

1. **IP del panel.** En el panel: *Control Panel → Transfer / Network (Ethernet)*. Debe ser **192.168.125.67**, máscara 255.255.255.0. Si tiene otra (por ejemplo .40), cámbiala a .67 **o** cambia la del proyecto para que coincidan.
2. **Cable y red.** El panel debe ir al mismo switch que el PLC. Desde la laptop, en PowerShell: `ping 192.168.125.67` y `ping 192.168.125.30`. Si el panel no responde, es red (cable, switch, IP).
3. **Conexión en TIA.** `HMI_1` → Connections → `HMI_Connection_1`: PLC address .30, Online marcada (ya está así). No pongas contraseña.
4. **Variables.** `HMI_1` → HMI tags → Default tag table: en la columna *Connection* de cada variable debe decir `HMI_Connection_1`, sin icono de error. Si alguna dice `<Internal tag>`, no leerá el PLC.
5. **Acceso desde HMI.** En `HMI [DB2]` y `DB_Secuencia [DB14]` las casillas *Accessible from HMI/OPC UA* deben estar marcadas (en `HMI [DB2]` ya lo están).
6. **Recompilar y descargar el HMI.** Árbol → `HMI_1` → clic derecho → *Compile → Hardware and software (rebuild all)* → 0 errores → clic derecho → *Download to device → Software (all)*. El panel se reinicia. (Esto es la descarga del **HMI**, no del PLC: no toca al PLC.)
7. **Prueba.** Abre `Ajustes`: deben verse 2000, 1000, 4600, 25000 y 15000. En `Proceso` se ve la etapa y se enciende el sensor al tapar P1–P6.

Si después del punto 6 sigue en `###`: mándame la captura de la pantalla *Online & diagnostics* del panel o de *Control Panel → Network* y la de la tabla de HMI tags.

## 3. Lo que hago yo con el HMI (con tu autorización)

1. Pantalla **Inicio** con botones a las 6 pantallas, y botón 🏠 en la plantilla (sale en todas).
2. Botón **?** con tarjeta de ayuda y botón Cerrar (variable interna `Ayuda_Visible`).
3. **Estado grande** con colores y el indicador de conexión con el robot (`RB_Listo`).
4. **Paro** que solo aparece con la mesa en marcha (la seta real sigue siendo física).
5. Revisar el botón de tema día/noche y la pantalla de Pruebas (solo mesa; necesita modo manual en el PLC).

## 4. Lo que haces tú (7 a 10)

| # | Pendiente | Cómo |
|---|---|---|
| 7 | Prueba del **no seguro** | Ubuntu responde `ResNoSeguro` y luego `ResBlanco`; ver `10` y `11` |
| 8 | Pruebas del **brazo B0–B9** | `11_PLAN_PRUEBAS_BRAZO_UBUNTU.md` |
| 9 | **Documentos viejos** | corregir nombres de salidas/entradas en 04, 05B–D, 06, 07, DISENO_* |
| 10 | **Hardware** | avisar al docente: cinta 3 vibra y cinta 2 da saltos |

## 5. Mensajes para Ubuntu

- Ahora: *"Sigo con el HMI. No hay cambios en el PLC ni en el protocolo. No reinicies el servidor."*
- Si el enlace con el robot se cae: *"Arranca `servidor_pc.py --host 192.168.125.50 --puerto 2000` y avísame."*
