# Solución: error «CPUcommon» al cargar a PLCSIM V20

**Síntoma.** Al hacer *Download to device* a S7-PLCSIM V20 (CPU 1212C AC/DC/Rly, firmware V4.6, TIA Portal V20) sale:

- `Error while loading: Loading has been aborted!`
- `Error downloading to module "CPUcommon".`

El hardware y el software compilaban sin errores.

**Causa que lo resolvió.** La opción del proyecto **Support simulation during block compilation** estaba desactivada. TIA lo avisa en un cuadro «Enable Simulation Support (0626:000013)»: *los bloques del proyecto no se pueden simular con S7-PLCSIM*.

**Cómo se arregló (5-dic-2026).**

1. En el cuadro *Enable Simulation Support*, pulsar **OK**. TIA activa la opción en las propiedades del proyecto (*Protection*).
2. Clic derecho en `PLC_1` → **Compile** → **Software (rebuild all blocks)**. Debe recompilar, porque los bloques tienen que quedar compilados con soporte de simulación.
3. Con PLCSIM V20 abierto e `Instance_1` encendida: clic derecho en `PLC_1` → **Download to device** → **Hardware and software (only changes)**.
4. Interfaz **PN/IE** y **PLCSIM**, **Start search**, elegir la CPU simulada, **Load** y **Finish**.
5. Poner la CPU simulada en **RUN**.

Tras esto cargó con normalidad.

## Qué se probó antes y no lo resolvió

| Prueba | Resultado |
| --- | --- |
| Bajar el firmware de la CPU a V4.5 en una copia | Mismo error |
| Revisar *Protection of confidential PLC configuration data* (desmarcada), *Access control* (Full access) y *Connection mechanisms* (comunicación segura desmarcada) | Ya estaban bien; mismo error |
| Reiniciar la instancia de PLCSIM | No era el problema |

La IP del proyecto (192.168.125.30) frente a la de la instancia (192.168.0.1) era una sospecha; no hizo falta comprobarla.

## Nota

En un primer momento se dio por supuesto que esa opción solo era necesaria con CPU S7-1500. Con PLCSIM V20 también se necesita para esta CPU S7-1200. Si el error vuelve, revisar primero esta opción.

La advertencia de compilación *PLC_1 does not contain a configured protection level* es inofensiva.
