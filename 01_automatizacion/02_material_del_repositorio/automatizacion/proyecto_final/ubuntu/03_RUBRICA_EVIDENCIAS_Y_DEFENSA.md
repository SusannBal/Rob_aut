# Ubuntu 3/3 – Rúbrica, evidencias y defensa (parte de Ubuntu/Robótica)

Para quien trabaja en la laptop Ubuntu. Aquí está **qué se le va a pedir a la parte de comunicación y robot** en la rúbrica de IMT-343, **qué evidencias debe producir** y **cómo prepararse para la defensa**. Ver antes `01_SERVIDOR_TCP_Y_PROTOCOLO.md` y `02_ROBOT_ABB_Y_PRUEBAS_B0_B9.md`.

## 1. Qué puntos de la rúbrica dependen de Ubuntu

| Criterio | Qué piden | Qué debe mostrar Ubuntu |
|---|---|---|
| **C1** Enlace Ethernet / nodo ROS (2 pts aprox.) | Enlace PLC ↔ PC funcionando; nodo ROS/Python que corresponde con el enunciado | Nodo/servidor **comentado**, con IP y puerto documentados, corriendo en la mesa |
| **C2** Handshake y pérdida de comunicación | Las señales `PLC_*` / `RB_*` con el orden correcto y detección de pérdida de enlace | Traza con las 4 etapas del handshake; prueba de corte B8 con el PLC reconectando |
| **D** Informe | Tablas, diagrama de red, protocolo de pruebas con esperado / observado / conformidad | Aportar su parte (sección 3 de este documento) |
| **Defensa** (60 pts) | Mesa: 5 casos E1–E5 de 4 pasos en 20 min (20 pts, grupal) + preguntas individuales (40 pts). El **área 4 (comunicación PLC–robot, protocolo, señales, handshake, pérdida de comunicación, nodo ROS en Python)** la puede sortear cualquiera | Que **todos** sepan explicar la trama, el handshake y qué hace el brazo. Detalle de los casos en `guias_laboratorio/04_CASOS_E1_A_E5_Y_PRUEBAS_EXTRA.md` |

Nota sobre el enunciado: habla de PROFINET, pero el 4-dic se cambió a **Ethernet TCP con una PC Ubuntu/ROS**. En el informe hay que explicarlo: el PLC es cliente TCP y la PC es servidor en el puerto 2000.

## 2. Casos de la defensa (E1–E5) y el papel de Ubuntu

| Caso | Qué se demuestra | Qué debe hacer Ubuntu |
|---|---|---|
| E1 | Caja negra, modo normal | Enviar `ResNegro`; retirar la caja; `RetiroCompleto` |
| E2 | Caja blanca | Enviar `ResBlanco`; borrar el resultado tras el acuse |
| E3 | No seguro → recirculación | Enviar `ResNoSeguro`; luego un resultado válido en la 2.ª lectura |
| E4 | Modo cíclico | Responder cada lectura; no retirar; dos vueltas |
| **E5** | **Emergencia** | **El brazo se detiene y no rearranca solo.** El aviso debe verse en el HMI y llegar al robot (`Emergencia = 1`). La detención y el no rearranque **no admiten "con ayuda"** |

Además: pérdida de comunicación (parar el servidor y volver a arrancarlo) y robot que no responde (15 s → falla).

## 3. Evidencias que Ubuntu debe producir (para el informe)

1. **Diagrama de red** con IP: PLC `.30`, Ubuntu `.50` (puerto 2000), TIA `.60`, panel `.67`, ABB (IP del controlador).
2. **Tabla de la trama**: copiar las tablas de `01_SERVIDOR_TCP_Y_PROTOCOLO.md`.
3. **Traza del handshake** de una caja: `CajaEnLectura` → resultado → `ResultadoRecibido` → borrado → siguiente lectura (con horas).
4. **Tabla de casos de prueba** (negro, blanco, no seguro, cíclico, emergencia, falla de comunicación) con columnas: caso, esperado, observado, conforme sí/no.
5. **Logs** de 15 minutos sin caídas y de una caída provocada.
6. **Fotos/video** del brazo leyendo y retirando una caja (el video de demostración es un entregable).
7. **Código** del nodo/servidor, **comentado**, con una cabecera que diga: qué hace, IP, puerto, formato de trama, cómo se arranca.
8. **Problemas encontrados y conclusiones**: qué falló (caídas, lecturas perdidas, tiempos) y cómo se resolvió. Redactarlas con sus propias palabras.

## 4. Lista de comprobación antes de la defensa

- [ ] El servidor arranca con un solo comando y con parámetros de IP/puerto.
- [ ] Se explica sin mirar: los 4 bytes de la trama y el checksum (XOR de los 3 primeros).
- [ ] Se explica el handshake de memoria (los 6 pasos de `01_...` sección 4).
- [ ] Se demuestra la pérdida de enlace y la reconexión del PLC.
- [ ] El brazo se detiene con `Emergencia = 1` y no se mueve hasta que baje.
- [ ] `Listo` baja si el robot no está en automático.
- [ ] El log de la sesión está guardado y con fecha.
- [ ] Los 4 integrantes saben qué hace cada parte: la nota individual depende de eso.

## 5. Preguntas que suelen hacer (practicar la respuesta)

1. ¿Por qué el PLC es cliente y Ubuntu servidor? (la PC deja el puerto abierto, como pidió el docente)
2. ¿Qué pasa si se corta el cable en medio de una lectura? (PLC pone `RB_*` en 0, alarma, reintenta; Ubuntu no mueve el brazo)
3. ¿Qué pasa si el robot manda dos resultados a la vez? (el PLC lo toma como no seguro)
4. ¿Cómo se evita contar dos veces la misma caja? (`ResultadoRecibido` y borrado del resultado)
5. ¿Qué pasa con la seta? (es cableada; además el PLC avisa con `Emergencia = 1`)
6. ¿Por qué un contador de vida? (detectar que el otro lado sigue vivo aunque no cambie ningún bit)

## 5b. Dónde está cada cosa en el repo

- Protocolo y diseño del enlace: `automatizacion/proyecto_final/tia/DISENO_COMUNICACION.md`
- Plan de pruebas del brazo: `automatizacion/proyecto_final/documentacion/11_PLAN_PRUEBAS_BRAZO_UBUNTU.md`
- Contexto de robótica: `integracion/contexto_robotica.md` y carpeta `robotica/`
- Estas tres guías: `automatizacion/proyecto_final/ubuntu/`
