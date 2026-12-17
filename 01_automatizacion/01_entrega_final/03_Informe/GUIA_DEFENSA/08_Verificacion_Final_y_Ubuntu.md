# 08 · Verificación final: bloques comparados en pantalla, HMI restante, DB16 y lado Ubuntu

Fecha: 16-dic-2026. TIA **offline**, solo lectura. Este archivo **sustituye** las notas de estado de los archivos 00–07 cuando difieran.

## Índice
1. Qué se comparó y cómo · 2. Resultado de la comparación bloque por bloque · 3. Diferencias encontradas (solo comentarios) · 4. DB16 · 5. HMI: pantallas restantes y alarmas · 6. Lado Ubuntu (archivos leídos) · 7. Lo que sigue sin poderse comprobar · 8. Qué hacer para cerrar lo pendiente

## 1. Método
Abrí cada bloque en TIA y leí **todas las líneas visibles en pantalla** (paginando el editor con RePág/AvPág) y las comparé con el `.scl` exportado (`03_Informe\LaTeX\fig\`). Comparé lógica y comentarios. **No exporté nada desde TIA** (generar fuentes añadiría archivos al proyecto). La comparación fue visual, no una herramienta de diferencias: puede haber diferencias de espacios o de tildes que no apreció la lectura.

## 2. Resultado

| Bloque | Visto en pantalla | Lógica vs. export | Comentarios vs. export |
|---|---|---|---|
| FB_Secuencia_SCL [FB3] | **líneas 1–269 completas** + tabla de interfaz completa (Input, Output, Static, Temp, Constant, filas 1–88) | **idéntica** (flancos, temporizadores, transiciones globales, CASE 0–99, señales al robot) | difieren algunos comentarios (ver 3) |
| FC_Cintas_SCL [FC17] | las 14 líneas de código; primeras 11 filas de interfaz | idéntica | el cuerpo en pantalla no tiene la cabecera de comentarios del export (en el export está en la cabecera del bloque) |
| FC_Cilindros_SCL [FC16] | las 11 líneas de código; primeras 12 filas de interfaz | idéntica | idem |
| FC_Enlace_PC [FC18] | las 13 líneas de código e interfaz (vacía, Return `Void`) | idéntica | idem |
| FB_Comm_PC [FB5] | **líneas 1–149 de 152** (+ interfaz vista antes); las últimas 3 líneas (`#RB_RetiroCompleto := FALSE; #RB_FueraDeZona := FALSE; #primerCiclo := FALSE`) las vi en la pasada anterior | idéntica | tildes dañadas en comentarios ("conexiÃ³n", "guardiÃ¡n") en pantalla; no es lógica |
| FB_Principal_SCL [FB4] | interfaz y código (pasada anterior) | idéntica | — |

Los números de línea de TIA (1–269 en FB_Secuencia_SCL) **no coinciden** con los del export (el export suma la cabecera y la interfaz); busca por frase.
Limitación: de FC_Cintas/FC_Cilindros no desplacé la tabla de interfaz hasta el final (Output/Temp); el código usa `Mando_*`, `Rechazo` y `Permiso` y compila sin errores, lo que es coherente, pero no lo vi línea a línea.

## 3. Diferencias de comentarios en FB_Secuencia_SCL (importante para no citar mal)
- Línea ~30: en pantalla dice "**CORRECCION v0.3:** EtapaAnt se guarda AQUI…" (el export no tiene "CORRECCION v0.3:" en esa línea).
- Etapa 0: en pantalla añade "// v0.3: con una falla pendiente no se arranca…" (el export dice "con una falla pendiente no se arranca…" sin "v0.3:").
- Etapa 11: en pantalla "// v0.3: en el scan en que vence tLect NO se da la orden de MB…"; la línea `#CicloGuardado := #Ciclico;  // el modo se fija al pedir la lectura` está **dentro del IF tLect.Q**, es decir, se asigna al **vencer T_Lectura**, justo antes de pasar a 20 (el comentario "al pedir la lectura" se refiere a ese instante).
- Etapa 20: en pantalla "// v0.3: solo se acepta un resultado si la solicitud YA estaba publicada…".
- Etapa 98: en pantalla "// v0.3: salir de 98 NO borra las fallas…".
- Sección 6: en pantalla "// v0.3: la solicitud se publica cuando (a)…".
Conclusión: el **código es el mismo**, el proyecto abierto tiene comentarios marcados "v0.3" que el export no tiene. Cuando cites el código en la defensa, usa lo que ves en TIA.

## 4. FB_Principal_SCL_DB [DB16] [VISTO EN TIA]
Ruta: PLC_1 → Program blocks → 08_Datos → FB_Principal_SCL_DB [DB16]. Contenido: Input `EmergenciaOK`, `Marcha_Cmd`, `Reconocer_Cmd` (Bool, start false); Output `Falla_Vigilancia`, `Falla_Robot`, `Falla_Enlace`; InOut vacío; Static **`Sec : "FB_Secuencia_SCL"`** (expandible, comentario "Ejecuta la máquina de estados de clasificaci…"). **Confirmado:** la secuencia es una **multiinstancia** dentro de DB16; no tiene DB propio. Los Temp (Mando_*) no aparecen porque no se guardan. Retain sin marcar en esta vista.

## 5. HMI: lo que faltaba [VISTO EN TIA, editor offline]
- **Inicio:** 6 botones de navegación (Proceso, Ajustes, Alarmas, Curvas, Recetas, Usuario) y dos campos de texto: "DETENIDO" y "Robot ABB · no listo" (estado de la mesa y del robot). Evento de pantalla "Loaded" sin funciones. Qué tag/lista de texto los alimenta: [no abierto].
- **Curvas:** visor de curvas (Trend view, eje 0–100 y 0–1) con botones de parar, retroceder, avanzar, zoom. Alimentado por `Trend_MA`, `Trend_MB`, `Trend_P6` (DB HMI) según los comentarios de Main red 7 [DEDUCIDO]; qué curvas están configuradas: [no abierto].
- **Usuario:** User view (User, Password, Group, Logoff time) con INICIAR SESION y CERRAR SESION. Qué usuarios existen y qué objetos protegen: [no abierto: *User administration*].
- **Ayuda:** texto "AYUDA RAPIDA: INICIO elige la pantalla. MARCHA arranca la mesa. PARO detiene (solo en marcha). RECONOCER borra fallas y rearma. NORM: una vuelta. CICLO: continuo." y botón VOLVER. *Nota para la defensa:* "PARO detiene (solo en marcha)" es lo que dice el texto; en la lógica, `HMI_ParoSim=1` baja `EmergenciaOK` en cualquier etapa (FC_Seguridad red 1). Si el docente pregunta, di que la **lógica** acepta `HMI_ParoSim` en cualquier etapa. Aún **no comprobé** si el botón PARO está visible y habilitado en cada estado (eso se ve en sus *Animations*, [PENDIENTE]): un botón oculto o inactivo impediría al operador usarlo aunque la lógica acepte la señal.
- **HMI alarms → Discrete alarms:** 4 alarmas, clase **Errors**, tag disparador `Alarms` (Word de `HMI [DB2]`), bits 8, 9, 10, 11 (`HMI.Alarms.x8…x11`), HMI acknowledge tag: **<No tag>**:
  1. `Alarma_Emergencia` — "Seta: parada de emergencia"
  2. `Alarma_Comunicacion` — "ABB: falla de comunicación con el…"
  3. `Alarma_Vigilancia` — "Mesa: tiempo de vigilancia excedido…"
  4. `Alarma_RobotSinRespuesta` — "ABB: sin respuesta a la lectura de…"
  (Alcance: solo estas 4 alarmas; no inspeccioné otros objetos ni eventos del HMI.) Esto es coherente con la cadena `DB_Alarmas → FC_HMI_Alarmas → HMI.Alarms bit 8–11 → alarma del visor`. **Acusar** el aviso en el visor (botón del control de alarmas) : no encontré un *acknowledge tag* ni funciones en los eventos Incoming/Outgoing/Acknowledge de esas cuatro alarmas [VISTO EN TIA]; falta revisar el control del visor de alarmas (pantalla Alarmas) y sus eventos para descartar otras acciones [PENDIENTE]. **Reconocer** la falla en el PLC lo hace el botón RECONOCER (`HMI_Reconocer`).
- **Animaciones:** no abrí la pestaña *Animations* de los objetos del dibujo de Proceso: [PENDIENTE].

## 6. Lado Ubuntu [leí las copias locales de `03_Informe\LaTeX\fig\`, modificadas el 15-dic 22:48; **no sé si son las que corren en la PC Ubuntu**]

**protocolo.py** (57 líneas): trama de 4 bytes: `0x5A`, secuencia, bits, XOR (igual que FB_Comm_PC). Bits PLC→robot: CajaEnLectura 0x01, ModoCiclico 0x02, ResultadoRecibido 0x04, Emergencia 0x08. Robot→PLC: Listo 0x01, ResNegro 0x02, ResBlanco 0x04, ResNoSeguro 0x08, RetiroCompleto 0x10, FueraDeZona 0x20. **Coincide con el PLC.** `extraer_tramas` re-sincroniza byte a byte si llega basura (TCP no respeta límites de mensaje).

**puente.py** (179 líneas): `Handshake` y `ServidorPLC` (servidor TCP de un cliente, puerto 2000, escucha en `0.0.0.0`; puede restringir la IP del PLC). Reglas relevantes:
- Envía una trama cada **0,1 s** (`periodo`); si pasan **1,5 s** sin trama válida del PLC cierra el enlace (el PLC corta a 500 ms: el comentario explica que el PLC puede tardar hasta 1 s en soltar un TSEND bloqueado).
- `RB_Listo` y `RB_FueraDeZona` **caducan en 1 s** si el nodo del robot no los renueva ("si el nodo del robot se cae, el PLC recibe FALSE y la mesa se detiene"). Por eso los topics `/robot/listo` y `/robot/fuera_de_zona` deben publicarse al menos 2 veces por segundo.
- `fijar_resultado`: acepta **un solo** resultado (`negro`, `blanco`, `no_seguro`) y **solo si** el PLC tiene `PLC_CajaEnLectura` activa y no se había atendido ya esa solicitud; si no, lo ignora.
- Al recibir `PLC_ResultadoRecibido` borra su resultado (paso 4 del handshake) y, si fue negro y **no** modo cíclico, queda a la espera del retiro (`_espera_retiro`).
- `fijar_retiro(True)` solo vale si se espera retiro (negra en modo normal).
- Con `PLC_Emergencia=1` limpia resultado y retiro. Al desconectarse el PLC, limpia todo.

**nodo_plc.py** (85 líneas): nodo ROS 2 que **solo transporta señales** (según su docstring "NO mueve el robot"). Publica `/plc/caja_en_lectura`, `/plc/modo_ciclico`, `/plc/resultado_recibido`, `/plc/emergencia`, `/plc/enlace_ok` (Bool) y escucha `/robot/listo`, `/robot/fuera_de_zona`, `/robot/resultado` (String), `/robot/retiro_completo`. Parámetros `puerto` (2000) e `ip_plc`.

**Qué demuestra y qué no:**
- El protocolo del PLC y el de estos archivos **coinciden** bit a bit [VISTO EN TIA + leído en archivos locales].
- **Estos archivos no clasifican color**: el color llega por el topic `/robot/resultado` desde otro nodo (la cámara/clasificador). Si ese nodo publica un color fijo, el PLC recibe un color "simulado". Cuál nodo publica en cada ensayo: [PENDIENTE: confirmar con el compañero de Ubuntu].
- Quién publica `/robot/retiro_completo` (el ABB real, un script o una prueba manual): [PENDIENTE]. Un retiro "simulado" es solo ese Bool en true.
- Cómo se comporta la parte de la cámara y del ABB: **no leída** (no están en esta carpeta).

## 7. Lo que sigue sin comprobarse
| Pendiente | Por qué no se pudo | Dónde/cómo cerrarlo |
|---|---|---|
| Valores online (Monitor values) | requiere `Go online`, que cambia el estado de la sesión con el PLC; no lo hice | online con el docente: Watch table de `HMI` (T_*_ms), `DB_Ajustes`, `DB_Robot`, `DB_Secuencia.Etapa` |
| Igualdad proyecto abierto = programa cargado en la CPU | necesita comparación online/offline | TIA → Online → *Compare offline/online* (solo comparar, con supervisión) |
| Animaciones del HMI | no abrí la pestaña Animations de cada objeto | HMI_1 → Screens → Proceso → objeto → Properties → Animations |
| Segundo campo de cada fila de Ajustes, Press de MARCHA/RECONOCER | no abiertos | misma ruta, eventos |
| *User administration*, series de Curvas, listas de texto | no abiertas | HMI_1 → User administration / Text and graphic lists |
| Cableado real de salidas/entradas | fuera de TIA | planos del informe + prueba en mesa |
| Video de demostración | no existe aún (`\videoenlace` vacío, main.tex línea 14) | grabarlo y pegarlo en el informe |
| Datos de pruebas E3/E4/E5 (fichas, contadores, etapas, video) | solo reportadas | reunir y anotar por ensayo; si hubo ensayo con cámara, registrarlo aparte del blanco fijo inicial |
| Cámara↔resultado↔PLC en un mismo ensayo | sin traza | registro simultáneo de la consola de la celda y de `DB_Robot` |
| Qué nodo publica color y retiro en cada ensayo | sin registro | preguntar a Ubuntu; anotar en el informe |

Los scans y recorridos de los archivos 02–03 siguen siendo **lógicos** (deducidos de código ya verificado línea por línea), no trazas medidas. Las pruebas de mesa siguen siendo lo que reportaste y lo que dice el informe.

## 8. Estado final de lectura línea por línea
Verificado **en pantalla** línea por línea: FB_Secuencia_SCL (1–269 e interfaz), FB_Comm_PC (1–149 de 152, más interfaz y final antes), FB_Principal_SCL, FC_Cintas_SCL, FC_Cilindros_SCL, FC_Enlace_PC, FC_Diagnostico_Sensores, FC_Seguridad, FC_Entradas, Main, FC_Alarmas, FC_HMI_Alarmas, FC_Habilitar_Salida, FC_Salidas (red 1 no reabierta), DB: HMI, Ajustes, Robot, Secuencia, Alarmas, Diagnostico, Comm_PC (primeras ~48 filas), FB_Principal_SCL_DB. Sin revisar: FC_HMI_Animaciones, FB_Secuencia [FB1] (solo título y referencias cruzadas), animaciones del HMI, resto de DB_Comm_PC (filas Static finales), online.
