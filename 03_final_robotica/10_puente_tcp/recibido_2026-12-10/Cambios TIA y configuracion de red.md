# Cambios en TIA Portal y configuración de red (versión final del 10-dic-2026)

Proyecto TIA: `Clasificacion_Cajas_TCP` (copia recuperada de `Clasificacion_Cajas`, no el original). Compila con 0 errores. **Nada se ha descargado al PLC real todavía.** El enlace no se ha probado contra la laptop Ubuntu.

## 1. Red (medida el 9-dic-2026, subred 192.168.125.0/24, máscara 255.255.255.0)

| Equipo | IP | Notas |
|---|---|---|
| Robot IRC5 | 192.168.125.1 | No tiene PROFINET, por eso el enlace va por TCP |
| PLC S7-1200 (CPU 1212C AC/DC/Rly) | 192.168.125.30 | Ya configurada en TIA, coincide con la guía |
| Laptop Ubuntu (servidor) | 192.168.125.50 | Escucha en el puerto 2000 |
| Compu Windows (TIA) | 192.168.125.60 | Sin puerta de enlace. No usar .1, .30 ni .50 |

Roles TCP: la laptop es **servidor** (pasivo) y el PLC es **cliente activo** (TCON). El PLC se conecta a `192.168.125.50:2000`.

### Windows (cmd como administrador)
```
netsh interface ip set address name="Ethernet" static 192.168.125.60 255.255.255.0
ping 192.168.125.30
ping 192.168.125.50
```
(cambia "Ethernet" por el nombre real de tu adaptador)

### Ubuntu
```
ip -4 addr                      # debe salir 192.168.125.50/24
sudo ufw allow from 192.168.125.30 to any port 2000 proto tcp
python3 servidor_pc.py --host 192.168.125.50 --puerto 2000 --resultado blanco
```
Debe decir "Escuchando en 192.168.125.50:2000" y, cuando conecte el PLC, "PLC conectado desde 192.168.125.30". Opciones de `--resultado`: negro, blanco, nosafe, sec, rand, dos. `--no-responde` simula un robot que no contesta.

## 2. Bloques nuevos en TIA (importados desde `Enlace_TCP_PC.scl`)

| Bloque | Tipo | Función |
|---|---|---|
| `FB_Comm_PC` | FB en SCL, acceso optimizado desactivado | Cliente TCP: TCON, TSEND, TRCV, TDISCON. Latido de 4 bytes cada 100 ms, vigilante de 500 ms, reconexión cada 2 s |
| `DB_Comm_PC` | DB de instancia de `FB_Comm_PC` | Estado del enlace (`EnlaceOK`, `RB_*`, `iTCON.STATUS`) |
| `FC_Enlace_PC` | FC en SCL | Pasa las `PLC_*` de `DB_Robot` al FB y devuelve las `RB_*` a `DB_Robot` |

Parámetros de conexión (dentro de `FB_Comm_PC`):
- TCON tipo `B#16#0B` (TCP), `ActiveEstablished := TRUE` (el PLC abre la conexión).
- ID de conexión `W#16#1`, puerto local 0, puerto remoto 2000.
- Dirección remota 192.168.125.50.
- `HW_ID` = `"Local~PROFINET_interface_1"` (constante de sistema, valor 64, verificada).

### Trama (4 bytes, igual en los dos sentidos): `[0x5A, seq, bits, chk]`
`chk = 0x5A XOR seq XOR bits`.
- PLC a PC, bits: 0 CajaEnLectura, 1 ModoCiclico, 2 ResultadoRecibido, 3 Emergencia.
- PC a PLC, bits: 0 Listo, 1 ResNegro, 2 ResBlanco, 3 ResNoSeguro, 4 RetiroCompleto, 5 FueraDeZona.
- Sin trama válida en 500 ms, o 3 tramas malas seguidas, el PLC suelta la conexión y reconecta. Sin enlace, todas las `RB_*` quedan en FALSE.

### Ajustes de SCL para que compile
- `seq` es **USInt** y se copia al buffer con `USINT_TO_BYTE(#seq)`.
- Las comparaciones de bytes usan `<> B#16#0`.
- `bits := B#16#0` en vez de `0`.

## 3. Cambio en un bloque existente: OB1 (Main), red 3

Se añadió UNA línea al inicio de la red SCL, antes de `"FB_Principal_SCL_DB"(...)`:
```
"FC_Enlace_PC"();
```
Así las `RB_*` se actualizan justo antes de la secuencia. No se tocó nada más: ni `FB_Principal_SCL`, ni `FB_Secuencia_SCL`, ni los FC de cintas y cilindros, ni la HMI, ni `DB_Robot`.

Código de `FC_Enlace_PC`:
```
"DB_Comm_PC"(HW_ID := "Local~PROFINET_interface_1",
             CajaEnLectura := "DB_Robot".PLC_CajaEnLectura,
             ModoCiclico := "DB_Robot".PLC_ModoCiclico,
             ResultadoRecibido := "DB_Robot".PLC_ResultadoRecibido,
             Emergencia := "DB_Robot".PLC_Emergencia);
"DB_Robot".RB_Listo := "DB_Comm_PC".RB_Listo;
"DB_Robot".RB_ResNegro := "DB_Comm_PC".RB_ResNegro;
"DB_Robot".RB_ResBlanco := "DB_Comm_PC".RB_ResBlanco;
"DB_Robot".RB_ResNoSeguro := "DB_Comm_PC".RB_ResNoSeguro;
"DB_Robot".RB_RetiroCompleto := "DB_Comm_PC".RB_RetiroCompleto;
"DB_Robot".RB_FueraDeZona := "DB_Comm_PC".RB_FueraDeZona;
```

## 4. Prueba en PLCSIM (después de los cambios)

- La prueba fue parcial. En PLCSIM se vio que la emergencia quedó enclavada en la etapa 98 y no se pudieron probar los escenarios S2 a S13.
- Después de la prueba se dejó el programa como arriba (la línea `"FC_Enlace_PC"();` está en OB1), compilado y guardado. TIA quedó offline.
- Hallazgo: los comentarios de `I7_Marcha` (%I0.6, dice "Emergencia NC") e `I8_Emergencia` (%I0.7, dice "Pulsador verde NA de marcha") están cruzados. No se cambiaron; revisar el cableado real en la mesa.

## 5. Verificaciones hechas

| Qué | Resultado |
|---|---|
| Importación del `.scl` | 0 errores, 0 advertencias |
| Compilar PLC_1 (rebuild all) | 0 errores, 42 advertencias (se esperaban ~37 de `FB_Secuencia_SCL`; no se revisó el detalle de las otras 5) |
| IP del PLC | 192.168.125.30 / 255.255.255.0 |
| Constante HW_ID | `Local~PROFINET_interface_1` = 64 |
| `DB_Robot [DB3]` | Tiene las 10 señales `PLC_*` y `RB_*` |
| Lado PC (Python) | 10 de 10 pruebas automáticas OK con un PLC simulado |

## 6. Cómo deshacer

1. En OB1, red 3, borrar `"FC_Enlace_PC"();`.
2. Borrar `FC_Enlace_PC`, `DB_Comm_PC` y `FB_Comm_PC`, en ese orden.
3. Opcional: quitar `Enlace_TCP_PC.scl` de External source files.

## 7. Si TCON da error en la prueba real

Poner en una tabla de observación `"DB_Comm_PC".iTCON.STATUS` y pasarme el valor. Diagnóstico rápido:
- Ping entre las tres compus.
- Servidor escuchando: `ss -ltnp | grep 2000` en Ubuntu.
- Firewall: `sudo ufw status`.
- IP y puerto del FB coinciden con los del servidor (192.168.125.50:2000).
- Paquetes: `sudo tcpdump -i any port 2000` en Ubuntu.

## 8. Pendientes

- Backup del PLC real (Upload device as new station + Archive) antes de descargar.
- Descargar con el docente presente y la mesa despejada. No pulsar "Start all" hasta confirmar la mesa libre.
- Segunda pasada en PLCSIM (rearme de emergencia y escenarios S2 a S13) si hay tiempo.
- Revisar de dónde salen las 42 advertencias.
- Confirmar con el docente el enlace TCP (el IRC5 no tiene PROFINET). El docente ya permite combinar SCL y Ladder.
