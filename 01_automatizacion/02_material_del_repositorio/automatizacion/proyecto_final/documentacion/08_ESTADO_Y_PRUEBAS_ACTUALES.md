# 08 · Estado del proyecto y pruebas actuales (10-dic-2026)

Entrega al LMS: **15-dic 23:59**. Rúbrica en `guia_01_requisitos.md` §4 (A programa 16 · B HMI 10 · C comunicación 4 · D informe 10 · E mesa 20 · F preguntas 40).

## 0. Actualización del 11-dic-2026 (laboratorio, PLC real)

| Tema | Estado |
| --- | --- |
| Mapa E/S | Verificado con el docente: MA Q0.0, MC Q0.1, MB Q0.2, **CX Q0.3**, CZ Q0.4, **CW Q0.5**; P1–P6 = I0.0–I0.5; Marcha I0.6; Seta I0.7 (NC). |
| `FC_Salidas` | Corregido el cruce CW↔CX (Net 4 → `Q6_CW`, Net 6 → `Q4_CX`). |
| Ciclo real | Vuelta completa en marcha normal y cíclico (etapas 10→60→61→62→70→71/72); fallos intermitentes en etapa 60 (P2) y etapa 10 de la vuelta 2 siguen sin explicar. |
| Tiempos fijados (Start value en `HMI [DB2]`) | `T_Lectura` 2000 · `T_CZ` 1000 · `T_Fin` **4600** · `T_Vigilancia` 25000 · `T_Robot` 15000. Comprobados tras la descarga de hardware. |
| Diagnóstico | `FC_Diagnostico_Sensores`: `Conteo_S4` = P4, `Conteo_S5` = **P2**, `Conteo_S6` = P6. |
| HMI (KTP400, IP **192.168.125.67**) | Descarga correcta y comunicación resuelta: el panel mostraba `###` hasta activar **PUT/GET** en `PLC_1` y descargar el hardware (CPU en STOP ~35 s). Ver `12`. |
| Pendiente HMI | Pantalla Inicio + botón 🏠, ayuda "?", estado grande con indicador del robot, paro visible solo en marcha, pantalla Pruebas (solo mesa), tema día/noche por verificar. En la tabla de HMI tags, `Q4_CW` apunta al tag `Q4_CX` (cruce CW/CX): corregir. |
| Pendiente Ubuntu | Prueba del "no seguro", plan del brazo `11`, fallos de hardware (cinta 3 vibra, cinta 2 da saltos). |

Procedimientos: `09` (vuelta simple), `10` (cíclico), `11` (brazo con Ubuntu), `12` (HMI).


## 1. Qué hicimos

| Área | Hecho |
| --- | --- |
| PLC | Secuencia en SCL: `FB_Secuencia_SCL`, `FC_Cintas_SCL`, `FC_Cilindros_SCL`. Envoltorio `FB_Principal_SCL [FB4]` (DB16) **conectado en OB1** (red 3). Compila con 0 errores y 0 advertencias en TIA. |
| OB1 ahora | Entradas → Seguridad → `FB_Principal_SCL` → Alarmas → Salidas → HMI_Alarmas → HMI_Animaciones (verificar si queda `FC_HMI_Tiempos`, ver §4). Se quitaron las redes Ladder viejas de Comunicación, Tiempos, Fallas, Fases, Órdenes, Secuencia, Cintas y Cilindros. |
| HMI (KTP400 Basic) | Pantallas con la misma estética, sinóptico, contadores, paso, resultado, chip de estado, válvulas, alarmas, ajustes con unidades y límites, receta `Recetas_Tiempos` (Normal/Rápido/Prueba), curvas. Compila con 0 errores. |
| Mesa | Entradas y salidas ya identificadas en una visita anterior (ver `04`). |

## 2. Qué falta (según la guía y la rúbrica)

1. **Probar todo en PLCSIM otra vez** (§3). Las pruebas de `02` y `03` se hicieron con el programa Ladder anterior: ya no valen para el SCL.
2. **Comunicación PLC–robot (C, 4 pts):** no existe aún `TCON/TSEND/TRCV` (o el protocolo elegido). Hoy solo hay señales `RB_*`/`PLC_*` en `DB_Robot`. Hay que decidir protocolo (TCP con TSEND_C recomendado), IP/puerto y probarlo con el nodo Python/ROS (PLC 192.168.125.30, PC robot 192.168.125.1).
3. **GRAFCET completo (informe):** con arranque, tres resultados, recirculación, cíclico, emergencia y recuperación.
4. **Informe PDF (D, 10 pts):** portada, tablas de componentes y E/S verificadas, programa exportado y comentado, diagrama de red, capturas HMI, protocolo de pruebas, video, problemas y conclusiones (diferido por ti hasta terminar pruebas).
5. **Protocolo de pruebas** (`protocolo_pruebas.csv`): llenar observado, conformidad, fecha, responsable y evidencia.
6. **Video corto** de la demostración.
7. **Pendientes de HMI:** color rojo del chip FALLA/EMERGENCIA, verificar animación de vástagos CW/CZ/CX, Recetas se solapa con la barra de navegación, RESET CONTADORES, tema claro/oscuro, contraseñas de usuarios (las pones tú), prueba en Runtime Simulation y en el panel.
8. **Mapa de mesa por confirmar:** `Q0.3`/`Q0.5` (CW/CX posiblemente cruzados) y `Q0.1`/`Q0.2` (MB/MC); fallas de hardware (cinta 3 vibra, cinta 2 a saltos).

## 3. Qué mejorar / riesgos

- **RIESGO ALTO – Ladder vs SCL:** la guía (§2 y rúbrica A) dice textualmente que el programa debe ser **en Ladder**, con bloques separados. Tu decisión previa fue usar SCL; confírmalo por escrito con el docente. Si no lo acepta, hay que reescribir los FC/FB en LAD (las redes viejas se quitaron de OB1 pero los bloques Ladder `FC_Fase*`, `FC_Ordenes`, `FB_Secuencia [FB1]`, `FC_Cintas`, `FC_Cilindros` siguen en el proyecto como respaldo).
- **Rúbrica A:** OB1 solo debe llamar bloques (cumple), señales PLC_/RB_ en DB propio (cumple), sin direcciones absolutas (revisar `FB_Principal_SCL`), FC sin memoria (cumple), comentar por segmentos.
- `FB_Secuencia_SCL` tiene 37 advertencias; revisar antes de exportar.
- Caso **negro con modo cíclico**: el enunciado no lo define; acordar con el docente y documentarlo.
- Marcha sin `RB_Listo` no avisa (prueba 1 de `03`): decidir.
- Bloques viejos sin uso (`FC_Comunicacion`, `FC_Fallas`, etc.): borrar o marcarlos como respaldo para no confundir al calificador.
- Guardar copia del proyecto TIA (zip) en cada hito.

## 4. Pruebas ACTUALES en PLCSIM (hoy, sin laboratorio)

**Preparación:** PLC_1 en RUN, entradas por nombre (`I7_Marcha`, `I8_Emergencia`: seta sana = TRUE), `RB_Listo` = TRUE, tiempos largos en el DB `HMI` (`T_Vigilancia_ms` = `T_Robot_ms` = 60000). Watch table: `Etapa`, `Resultado`, `CntNegras/Blancas/Recirc`, las 6 `Q`, `RB_*`, `PLC_*`, `AlarmaActiva`, `HMI.Alarms`.

| # | Prueba | Cómo | Esperado |
| --- | --- | --- | --- |
| S0 | **¿Se llama `FC_HMI_Tiempos`?** | En OB1 buscar la red; en `HMI` cambiar `T_Lectura_ms` y ver si `DB_Ajustes.T_Lectura` cambia | Si no cambia, insertar la llamada en OB1 |
| S1 | Reposo | RUN sin marcha | Etapa 0, 6 salidas apagadas, sin alarma |
| S2 | P01 marcha | Pulso de marcha; activar P4, P5, P6 | MB gira; tras P6 y `T_Lectura` MB para y `PLC_CajaEnLectura` = TRUE |
| S3 | P02 negra | `RB_ResNegro`; luego `RB_RetiroCompleto` y `RB_FueraDeZona` | `PLC_ResultadoRecibido` sube y baja con el handshake, `CntNegras` +1, vuelve a etapa 0, CW no actúa |
| S4 | P03 blanca | `RB_ResBlanco` con `RB_FueraDeZona` | CW empuja y retorna, MC y MA arrancan juntas, P3 sin CZ, P2 para MC, P1 → `T_Fin` → para MA, `CntBlancas` +1 |
| S5 | P04 no segura ×2 + blanca | `RB_ResNoSeguro` dos veces, luego blanco | `CntRecirc` = 2; CZ devuelve entre P4 y P5; tercera por ruta blanca |
| S6 | Dos resultados a la vez | `RB_ResNegro` y `RB_ResBlanco` juntos | Se trata como no seguro |
| S7 | P05/P06 cíclico | `HMI_Ciclico` = TRUE; al final de MA activar P1; luego quitar cíclico a mitad de ruta | CX devuelve la caja y repite sin marcha; al quitar el modo termina el recorrido y se detiene |
| S8 | P14 CW inhibido | `RB_FueraDeZona` = FALSE al llegar a CW | Salida CW apagada; al volver TRUE, empuja |
| S9 | P15 enclavamientos | En etapas 31, 50, 71 y retorno mirar las `Q` | Ninguna cinta gira mientras un cilindro empuja o retorna |
| S10 | P12 emergencia | Bajar la seta en etapas 0, 31 y 60 | Etapa 98, 6 salidas en FALSE, `PLC_Emergencia` = TRUE, `AlarmaEmergencia` |
| S11 | Rearme | Seta sana + `HMI_Reconocer` + marcha nueva | Con seta pulsada no sale de 98; sana y reconocida vuelve a 0 y solo arranca con nueva marcha |
| S12 | P08 robot no listo | `RB_Listo` = FALSE en etapa 0 y a mitad de ciclo | No arranca; en ciclo detiene y `AlarmaComunicacion` |
| S13 | P07 robot sin respuesta | Pedir lectura y no responder; `T_Robot_ms` corto | Etapa 99 (falla) y alarma robot sin respuesta |
| S14 | Vigilancia | No activar el sensor esperado; `T_Vigilancia_ms` corto | Falla de vigilancia y alarma |
| S15 | P13 caja ausente | Marcha sin activar P4 | Vigilancia vence |
| S16 | Contadores | Un ciclo de cada tipo | Solo el contador que corresponde suma 1 |
| S17 | HMI en WinCC Runtime Simulation | Tabla 7.2 de `05D` (17 casos) con PLCSIM | Pantallas, estados, alarmas, ajustes, receta y curvas funcionan |

Anota cada resultado en `protocolo_pruebas.csv` (columnas SIM) con fecha, responsable y captura.

## 5. Pruebas en el LABORATORIO (mesa ya conectada)

Seguir `04_PRUEBAS_PENDIENTES_LABORATORIO.md`. Resumen y orden:

1. **Antes de cargar:** PC en 192.168.125.x, `ping 192.168.125.30`, Go online, pregunta al docente si puedes sobrescribir. Respaldar el programa que haya en el PLC si el docente lo permite.
2. **Cargar el programa nuevo** (Software). Ponlo en STOP para la fase A.
3. **Fase A entradas (STOP):** reposo, P1–P6 uno por uno, marcha en `I0.6`, seta NC en `I0.7`; confirmar tras la carga. Preguntar si la seta corta potencia.
4. **Fase B salidas (forzando `:P`, una a una, 3 s):** confirmar qué cinta/cilindro mueve cada `Q0.0`–`Q0.5`; si CW/CX o MB/MC están cruzados, corregir direcciones en la tabla y recargar. Stop forcing al terminar.
5. **Fase C tiempos:** medir con cronómetro cilindros (extender/retraer) y cintas (MB→P6, P6→CW, CW→P2, P2→P1); cargar `T_Lectura`, `T_CZ`, `T_Fin`, `T_Vigilancia`, `T_Robot` desde la HMI/DB `HMI` y los de cilindro en `DB_Ajustes`, con +30 % de margen.
6. **Fase D protocolo en RUN (los 5 casos de la rúbrica E, 4 pasos cada uno):** negra → blanca → no segura (recirculación) → cíclico → emergencia y rearme (al final). Más fallo de comunicación (`RB_Listo` a FALSE) y enclavamientos (CW con brazo en zona). Foto/video de cada una.
7. **Fase E robot y HMI:** con el nodo ROS, probar solicitud/acuse real (`PLC_CajaEnLectura` → resultado → `PLC_ResultadoRecibido`), `RB_FueraDeZona` y `RB_RetiroCompleto`. Cargar la HMI en el KTP400 (192.168.125.67) y probar Marcha, Cíclico, Reconocer, alarmas y ajustes.
8. **Al irte:** Stop forcing, Force table vacía, guardar proyecto, fotos de tabla de variables y tiempos finales, avisar al docente de las fallas de cintas 2 y 3.

**Seguridad:** manos y cajas fuera de la mesa al dar RUN o forzar; el docente presente con el robot y la tensión.

## 6. Orden sugerido hasta el 15-dic

1. Hoy: S0 a S16 en PLCSIM, corregir lo que falle.
2. Confirmar con el docente Ladder/SCL y el protocolo de comunicación.
3. Programar el enlace Ethernet (C, 4 pts) y probarlo con Python.
4. Laboratorio: fases A–E, con fotos y video.
5. Informe PDF y exportes de TIA; subir al LMS antes del 15-dic 23:59.
