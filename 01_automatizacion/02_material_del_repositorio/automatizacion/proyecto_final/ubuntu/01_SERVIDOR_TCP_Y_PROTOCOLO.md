# Ubuntu 1/3 – Servidor TCP y protocolo con el PLC

Para quien trabaja en la laptop Ubuntu. Este documento dice **qué programa debe estar corriendo, cómo habla con el PLC y qué debe hacer cuando algo falla**. Los otros dos: `02_ROBOT_ABB_Y_PRUEBAS_B0_B9.md` (brazo y pruebas) y `03_RUBRICA_EVIDENCIAS_Y_DEFENSA.md` (lo que se evalúa).

Estado al 11-dic-2026. El PLC y el protocolo **ya se probaron en la mesa real**; lo que falta es el brazo.

## 1. Qué es cada equipo

| Equipo | IP | Papel |
|---|---|---|
| PLC S7-1200 CPU 1212C | `192.168.125.30` | **Cliente TCP activo**: él abre la conexión y la reintenta cada ~3 s |
| Laptop Ubuntu (ROS / Python) | `192.168.125.50` en el laboratorio (el diseño inicial decía `.1`) | **Servidor TCP pasivo**: escucha en el puerto `2000` |
| Laptop Windows con TIA Portal | `192.168.125.60` | Solo programa el PLC |
| Panel KTP400 | `192.168.125.67` | HMI |
| Controlador ABB IRC5 | (ver doc 02) | Lo mueve la laptop Ubuntu |

La IP que **vale** es la que está escrita en el PLC como IP remota. Si cambias la IP de Ubuntu, avisa: hay que cambiarla en el PLC (`DB_Comm_PC`).

## 2. Qué debe estar corriendo

```bash
python3 servidor_pc.py --host 192.168.125.50 --puerto 2000
```

- Debe quedar escuchando (`ss -tlnp | grep 2000` muestra LISTEN).
- Abrir el puerto: `sudo ufw allow 2000/tcp`.
- `ping 192.168.125.30` debe responder.
- **Orden de arranque: primero el servidor, después el PLC.** Si el PLC ya estaba en RUN, él reintenta solo cada 3 s.
- **No reiniciar el servidor durante una prueba**: corta el enlace y el PLC pasa a falla (etapa 99).
- En el repo hay un `comunicacion/simulador_pc_ubuntu.py` de referencia para probar sin robot. **Cuidado:** ese archivo describe tramas de 8 bytes; el protocolo real del PLC es el de 4 bytes de la sección 3. Si usas el simulador, ajústalo o usa `servidor_pc.py`.

## 3. Trama (idéntica en los dos sentidos)

4 bytes fijos: `[0x5A, seq, bits, chk]`

| Byte | Contenido |
|---|---|
| 0 | Cabecera fija `0x5A` |
| 1 | `seq`: contador de vida, +1 en cada trama enviada (0..255, vuelve a 0) |
| 2 | Bits de señales (tablas abajo) |
| 3 | `chk = byte0 XOR byte1 XOR byte2` |

Una trama con cabecera distinta de `0x5A` o checksum malo **se descarta**. Tres tramas malas seguidas hacen que el PLC cierre y reconecte.

**PLC → PC (byte 2):**

| Bit | Señal | Significa |
|---|---|---|
| 0 | `PLC_CajaEnLectura` | Caja detenida frente al robot; hay que leer su color |
| 1 | `PLC_ModoCiclico` | Modo cíclico activo (la caja no se retira) |
| 2 | `PLC_ResultadoRecibido` | El PLC ya guardó el resultado; borra el tuyo |
| 3 | `PLC_Emergencia` | Seta pulsada o PARO en pantalla: **detener el brazo** |
| 4–7 | reservados | 0 |

**PC → PLC (byte 2):**

| Bit | Señal | Significa |
|---|---|---|
| 0 | `RB_Listo` | Robot en automático y sin fallas. Sin esto el PLC no deja arrancar |
| 1 | `RB_ResNegro` | Caja negra |
| 2 | `RB_ResBlanco` | Caja blanca |
| 3 | `RB_ResNoSeguro` | No se pudo leer con seguridad |
| 4 | `RB_RetiroCompleto` | El brazo terminó de retirar la caja negra |
| 5 | `RB_FueraDeZona` | El brazo está fuera de CW y de la cinta 2 |
| 6–7 | reservados | 0 |

Solo **un** bit de resultado a la vez (`100`, `010`, `001`). Si llegan dos activos, el PLC lo toma como "no seguro". `000` = el PLC sigue esperando.

## 4. Handshake de una lectura (qué debe pasar y en qué orden)

1. PLC pone `CajaEnLectura = 1`.
2. Ubuntu lee el color y sube **un** bit de resultado. Debe llegar antes de `T_Robot` (15 s) o el PLC cae a falla (99).
3. PLC guarda el resultado, pone `ResultadoRecibido = 1` y baja `CajaEnLectura`.
4. Ubuntu **borra el resultado** (los 3 bits en 0).
5. PLC ve los bits en 0 y baja `ResultadoRecibido`. Ya se puede distinguir la siguiente lectura, aunque la caja recircule y dé el mismo color.
6. Solo en modo normal con caja **negra**: Ubuntu retira la caja, baja `FueraDeZona` mientras el brazo está sobre la mesa, y al terminar sube `RetiroCompleto` ~1 s y `FueraDeZona = 1`.

El PLC solo empuja con CW si `FueraDeZona = 1`.

## 5. Pérdida de comunicación (esto se evalúa, rúbrica C2)

**Lo que hace el PLC:** si no llega trama válida en ~3 s, o hay error de lectura/escritura, cierra la conexión, pone todas las `RB_*` en 0, levanta la alarma de comunicación y reintenta cada 3 s. La secuencia no arranca sola al volver: hay que reconocer la alarma (HMI) y pulsar MARCHA.

**Lo que debe hacer Ubuntu (falta implementar y probar):**
1. Vigilar `seq` del PLC. Si no cambia en ~3 s: considerar el enlace caído, **no mover el brazo**, poner `Listo = 0` en el log, y volver a esperar conexión.
2. Al aceptar una conexión nueva, **resetear la detección de flanco de `CajaEnLectura`** (si no, puede perder o repetir una lectura).
3. Al recibir `Emergencia = 1`: detener cualquier trayectoria en curso y no iniciar otra hasta que baje.
4. Registrar en un log cada conexión, desconexión, trama inválida y su hora.

El PLC **no puede parar el brazo directamente**: la seguridad real es la seta cableada.

## 6. Qué cambió en el PLC desde la última vez que Ubuntu lo vio

- **Protocolo: no cambió.**
- HMI nuevo: pantalla *Pruebas* con botones NEGRA / BLANCA / NO SEGURO. Mientras se mantiene pulsado uno, el PLC recibe ese resultado **aunque Ubuntu no lo envíe**. En esa prueba **no mandes resultados**.
- Pantalla *Recetas*: ahora ajusta los tiempos de cilindros (CW, CZ, CX, retorno). No afecta al protocolo.
- PARO en pantalla: el PLC pasa a emergencia y manda `Emergencia = 1`.

## 7. Entregable de esta parte

- `servidor_pc.py` comentado, con IP y puerto como parámetros.
- Log de una sesión de 15 minutos sin caídas (hora de inicio, tramas enviadas/recibidas, caídas = 0).
- Log de una caída provocada (parar el servidor 5 s y volver a arrancarlo) mostrando que el PLC reconecta.
