# Guía maestra 01 · Qué debe hacer Robótica (grupo VEVAS)

Orden de trabajo del ABB IRB 120 + IRC5 para el proyecto final. Sin Raspberry Pi: todo corre en una PC Windows y en el IRC5. Fuentes: [contexto de Robótica](../../integracion/contexto_robotica.md), [requisitos](../../automatizacion/proyecto_final/guia_01_requisitos.md), [idea del 26/11](../ideas/2026-11-26.md), [Robótica (submódulo, rev. 739a72e)](../../../../02_robotica/01_proyecto_vevas/). Raíz de VEVAS Studio en esta guía: `robotica/04_hito3_4_control_real/02_vevas_studio/` (abreviada `VS/`).

**Límite honesto.** VEVAS ya mueve el brazo (figuras, juntas, RWS). **No** trae lectura de color, señales PLC_/RB_ por Ethernet ni retiro de cajas: eso se construye en los pasos 2 y 3 y se marca como evidencia propia.

## Paso 1 · Arrancar VEVAS Studio en simulación (Windows)

**Qué hacer.** Instalar Python 3 y NumPy, y abrir la consola en modo `sim`.

```powershell
cd robotica\04_hito3_4_control_real\02_vevas_studio
python -m pip install -r requirements.txt
python consola_vevas.py --modo sim --puerto 9012 --abrir
```

(`vevas.py` también arranca; `consola_vevas.py` es el lanzador con `--modo sim|ros|rws`. Ver [01_COMO_EJECUTAR.md](../../../../02_robotica/01_proyecto_vevas/04_hito3_4_control_real/01_COMO_EJECUTAR.md).)

- [ ] Python y dependencias instalados (`python --version`, `pip` sin errores).
- [ ] Se abre `http://127.0.0.1:9012/` con el brazo 3D.
- [ ] Pulsar **ARMAR**, elegir *Corazón* (YZ, 40 mm, 5 %), **Calcular y verificar** y **Confirmar ejecución**.
- [ ] (Opcional) `python -m pytest 06_tests -q` pasa.

**Terminó cuando** el TCP dibuja la figura y aparece una carpeta nueva en `VS/sesiones/AAAA-MM-DD_HH-MM-SS_sim/`.

## Paso 2 · Definir cómo el ABB clasifica y retira (en simulación)

**Qué hacer.** Acordar por escrito, con Automatización y el docente, estos puntos y guardarlos en `integracion/` (archivo nuevo, p. ej. `integracion/robot_clasificacion.md`):

| Decisión | Qué definir |
| --- | --- |
| Sensor de color | Qué lee la caja frente a CW (sensor de color, cámara cenital, etc.). Hoy **no confirmado**: preguntar al docente/INDAEN. |
| Regla de clasificación | Umbrales: negro, blanco, y **no seguro** = fuera de ambos umbrales, lectura inestable o dos resultados a la vez. |
| Pose de lectura | Posición frente a CW (medir en la mesa respecto de la base; ver [modelo y geometría de la mesa](../../integracion/contexto_robotica.md)). |
| Útil y destino | Pinza/ventosa, TCP de la herramienta, pose de recogida y pose de depósito de la caja negra. |
| Zona | Volumen de CW y cinta 2: mientras el brazo esté dentro, `RB_FueraDeZona = 0`. |

**Cómo ensayarlo en VEVAS (sim).** Guardar con la interfaz las poses `Reposo`, `Lectura_CW`, `Recoger_negra`, `Deposito_negra` (se guardan en `VS/datos/poses_guardadas.json`, formato en `VS/07_vevas/poses_guardadas.py`). Los presets y la secuencia de ejemplo están en `VS/07_vevas/secuencias.py`; empezar con la herramienta hacia abajo (`ry = 180`) y evitar `q = 0` (q5 singular).

- [ ] Documento de decisiones firmado por el equipo.
- [ ] Las 4 poses se alcanzan en SIM sin que el revisor (colisión/singularidad) las rechace.
- [ ] Ensayo simulado de **retiro negro**: Reposo → Lectura_CW → Recoger_negra → Deposito_negra → Reposo, guardado como sesión.
- [ ] Ensayo simulado de **blanco** y **no seguro**: el brazo vuelve a Reposo sin recoger.

**Terminó cuando** hay 3 sesiones en `VS/sesiones/` (negro, blanco, no seguro) y el documento de decisiones. La simulación **no** valida color ni agarre real.

## Paso 3 · Comportamiento según las señales PLC_/RB_ (Actualizado 4-dic: por Ethernet, no PROFINET)

Direcciones de bits **aún sin asignar** (acordar con Automatización; ver [guía de requisitos](../../automatizacion/proyecto_final/guia_01_requisitos.md) y [enunciado, p. 8](../../automatizacion/enunciados/Proyecto_Final_Clasificacion_Cajas.pdf#page=8)). **Actualizado 4-dic:** el robot lo controla una PC Ubuntu (192.168.125.1) con ROS; un nodo Python habla por Ethernet con el PLC (192.168.125.30) con el protocolo que elija el grupo (p. ej. TSEND_C/TCP, Modbus TCP). Las señales y su comportamiento siguen igual; ya no hay IO-Controller/IO-Device ni opción 888-2/888-3.

| Señal | Qué hace Robótica |
| --- | --- |
| `RB_Listo` (salida) | 1 solo si el robot está en automático y sin fallas; 0 al caer cualquier condición. |
| `PLC_CajaEnLectura` (entrada) | Flanco de subida: leer la caja y clasificar. |
| `RB_ResNegro` / `RB_ResBlanco` / `RB_ResNoSeguro` (salidas) | Activar **un solo** bit y mantenerlo hasta el acuse. Dos bits = el PLC lo toma como no seguro, así que evitarlo. |
| `PLC_ResultadoRecibido` (entrada) | Al verlo en 1, borrar los tres bits de resultado. Para la siguiente lectura el PLC lo baja. |
| `PLC_ModoCiclico` (entrada) | En 1: **no retirar** la caja, aunque sea negra (caso negro+cíclico: confirmar con el docente). |
| `RB_RetiroCompleto` (salida) | Pulso/nivel solo si el color fue negro, modo normal y la caja fue depositada. Bajarlo al reiniciar. |
| `RB_FueraDeZona` (salida) | 1 cuando el brazo está en Reposo (fuera de CW y cinta 2); 0 durante lectura y retiro. |
| `PLC_Emergencia` (entrada) | Detener el movimiento, limpiar resultados y quedar a la espera; reanudar solo tras nueva marcha. La parada real la hace el cableado de seguridad, no esta señal. |

**Qué hacer.** (a) Escribir la tabla señal a bit/E-S del IRC5 en `integracion/`; (b) escribir la lógica en RAPID como módulo nuevo junto a `VS/05_rapid/VEVAS_RWS.mod` (ese módulo es el protocolo interno de trayectorias de VEVAS, **no** contiene las 10 señales); (c) probar primero con un simulador de señales, sin PLC (RobotStudio, o variables simuladas), cubriendo: negro normal, blanco, no seguro, doble bit, acuse tardío, `PLC_Emergencia`.

- [ ] Tabla de señales y bits acordada con Automatización.
- [ ] Máquina de estados RAPID escrita y revisada en papel.
- [ ] Los 6 casos anteriores pasan en simulación.
- [ ] `RB_Listo` cae si el robot sale de automático.

**Terminó cuando** cada fila de la tabla tiene una prueba registrada en `pruebas/` (carpeta a crear) con resultado.

## Paso 4 · Pruebas con el IRC5 real vía RWS

> Seguridad primero: ABB solo se mueve con zona despejada, selector en Auto solo cuando lo indique el responsable, paro de emergencia a mano, tope 5 %. Detalle en [01_COMO_EJECUTAR.md, sección 3](../../../../02_robotica/01_proyecto_vevas/04_hito3_4_control_real/01_COMO_EJECUTAR.md) y [conexión 23/11](../../../../02_robotica/01_proyecto_vevas/04_hito3_4_control_real/01_docs/06_operacion/02_CONEXION_23NOV.md).

Conectar la PC al puerto **SERVICE** del IRC5 (`192.168.125.1`). Desde `VS/` (los comandos documentados usan `python3`; en Windows usar `python`):

```powershell
python herramientas.py conectar_robot --host 192.168.125.1      # Gate 1: solo lectura
python herramientas.py crear_go                                  # autorización GO del día
python herramientas.py verificar_c02 --host 192.168.125.1        # AUTO + VEVAS_RWS.mod, <= 5 %
python consola_vevas.py --modo rws --ip 192.168.125.1 --real --go GO_VEVAS.json --puerto 9012 --abrir
python herramientas.py analizar_sesion --ultima
```

(Para solo mirar sin mover: `python consola_vevas.py --modo rws --solo-lectura`. Plantilla del GO: `VS/GO_VEVAS_plantilla.json`.)

Orden de pruebas reales:
- [ ] A. Solo lectura: seis juntas coinciden con el FlexPendant (diferencia ~0).
- [ ] B. Cargar el módulo de señales en el IRC5 y comprobar que las 10 señales existen y se leen/escriben desde el pendant.
- [ ] C. Con el PLC: intercambio petición/respuesta/acuse **sin mover** el brazo (actuadores en reposo).
- [ ] D. Mover a `Lectura_CW` y `Reposo` a 5 % con la mesa detenida y sin cajas.
- [ ] E. Con una caja: lectura real, los tres colores, retiro negro, `RB_FueraDeZona` y nuevo ciclo.
- [ ] F. Fallos: `PLC_Emergencia`, `T_Robot` (15 s) vencido, pérdida del enlace.

**Terminó cuando** A a F están registrados. Si falta el enlace Ethernet con el PLC o el sensor/pinza, parar en el último paso válido y documentarlo (costo y alcance con el docente).

## Paso 5 · Evidencia que guardar

| Evidencia | Dónde | Etiqueta |
| --- | --- | --- |
| Carpeta de sesión (plan, muestras 50 Hz, resumen) | copiar `VS/sesiones/<sesión>` a `pruebas/robotica/` | SIM o REAL |
| Reporte de `analizar_sesion --ultima` | junto a la sesión | REAL |
| Salida de `conectar_robot` y `verificar_c02` (JSON) | `pruebas/robotica/` | REAL |
| Tabla de señales y pantallazo de la vista de red TIA / IO del IRC5 | `integracion/` | REAL |
| Video por caso (negro, blanco, no seguro, emergencia) | `pruebas/robotica/videos/` o enlace | SIM o REAL |
| Fotos del útil, pose de lectura y destino de la caja negra | `pruebas/robotica/` | REAL |
| Registro por caja en el [protocolo de pruebas](../../automatizacion/proyecto_final/protocolo_pruebas.csv) | donde corresponda | SIM o REAL |

- [ ] Cada archivo indica fecha, quién lo hizo y si es **simulado** o **de la mesa**.
- [ ] Nada de claves ni IP privadas fuera de lo ya documentado (`192.168.125.1`).

**Terminó cuando** un compañero puede reproducir la demostración y distinguir qué fue simulado y qué fue medido.
