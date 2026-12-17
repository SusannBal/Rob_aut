# 09 · Banco de preguntas para la defensa (con respuesta)

Basado en lo verificado en TIA (archivos 01–08) y en la rúbrica IMT-343 (A PLC 16, B HMI 10, C Comunicación 4, D Informe 10; defensa E1–E5 + preguntas individuales).
Etiquetas: **[TIA]** visto en el proyecto · **[INFORME]** lo dice el informe · **[MESA]** depende de lo que viste en la mesa · **[NO COMPROBADO]** no lo sé con certeza: dilo así.
Regla de oro: si no sabes, di "eso lo comprobamos en mesa / no lo verifiqué en el programa" en vez de inventar. Nunca afirmes seguridad certificada ni que "la cámara clasificó sola" por el código.

Índice: Nivel 1 fáciles (1–15) · Nivel 2 medias (16–32) · Nivel 3 difíciles (33–50) · Nivel 4 recontra difíciles (51–68) · Preguntas trampa · Cómo responder · Reparto sugerido

---
## NIVEL 1 · FÁCILES (qué es y para qué sirve)

**1. ¿Qué hace su proyecto?**
Una mesa con cintas y cilindros que recibe cajas, el robot ABB (con cámara) dice si son negras, blancas o "no seguras", y el PLC decide la ruta: la negra la retira el robot (modo normal), la blanca sigue a la salida y la no segura se recircula. El PLC manda la secuencia y habla con el PC Ubuntu del robot por TCP.

**2. ¿Qué PLC y qué software usaron?**
S7-1200 CPU 1212C AC/DC/Rly, IP 192.168.125.30, TIA Portal V20, panel KTP400 Basic PN (HMI_1, .67). Simulación con S7-PLCSIM V20.

**3. ¿Qué lenguaje usaron?**
Principalmente SCL (texto estructurado) en los bloques grandes (FB_Secuencia_SCL, FB_Principal_SCL, FC_Cintas_SCL, FC_Cilindros_SCL, FB_Comm_PC) y la estructura en bloques organizados en 8 carpetas. [TIA]

**4. ¿Cuántas entradas y salidas usan?**
Entradas: I1–I6 sensores P1–P6 (%I0.0–0.5), I7 marcha (%I0.6), I8 emergencia (%I0.7). Salidas: Q1 MA, Q3 MC, Q2 MB, Q4 CX, Q5 CZ, Q6 CW (%Q0.0–0.5). [TIA]

**5. ¿Qué son MA, MB, MC y CW, CZ, CX?**
MA, MB, MC son los motores de las cintas (cada una según su tramo); CW, CZ, CX son cilindros que empujan las cajas entre cintas (CW pasa de cinta 2 a 3, CZ devuelve a la cinta 2 para recircular, CX cierra el ciclo en modo cíclico). Mira el esquema del informe para el tramo exacto de cada motor.

**6. ¿Para qué sirve el sensor P6?**
Es el sensor de la zona de lectura (cinta 2). Cuando la caja llega a P6, se pasa a "posicionando" y tras T_Lectura se pide la lectura al robot.

**7. ¿Qué son los modos NORM y CICLO?**
NORM: una vuelta; la caja negra la retira el robot y la máquina se detiene (pide marcha de nuevo). CICLO: continuo; la caja vuelve a empezar por CX y el ciclo se repite hasta desactivar el modo.

**8. ¿Qué hace el botón MARCHA?**
Arranca desde reposo si hay robot listo, emergencia sana y no hay falla pendiente. Puede ser el pulsador físico I7 o el botón del HMI (se unen con OR en M_Marcha).

**9. ¿Qué hace RECONOCER?**
Borra las fallas (vigilancia, robot, enlace) y rearma, pero solo si el robot está listo y la emergencia está sana.

**10. ¿Cuántas pantallas tiene el HMI y cuáles?**
Inicio, Proceso, Ajustes, Alarmas, Curvas, Recetas, Usuario, Pruebas y Ayuda. [TIA]

**11. ¿Qué mide la emergencia y cómo está cableada?**
Contacto NC en I8: 1 = sana, 0 = emergencia (sin invertir en el programa). Si el cable se corta o la seta se pulsa, entra 0 y se detiene todo. [TIA]

**12. ¿Qué protocolo usa la comunicación con el robot?**
TCP/IP: el PLC es cliente, el PC Ubuntu es servidor (192.168.125.50, puerto 2000). Trama de 4 bytes.

**13. ¿Qué es un temporizador TON?**
Cuenta mientras su entrada IN está en 1; cuando llega al tiempo PT, la salida Q pasa a 1. Si IN baja, se reinicia. Aquí hay un TON por etapa de tiempo.

**14. ¿Qué es un DB y cuáles usan?**
Bloque de datos. Usamos DB_Ajustes, HMI (DB2), DB_Robot, DB_Secuencia, DB_Alarmas, DB_Diagnostico, DB_Comm_PC y el DB de instancia FB_Principal_SCL_DB. [TIA]

**15. ¿Qué es la recirculación?**
Cuando la caja es "no segura", el cilindro CZ la devuelve a la cinta 2 y se vuelve a leer; se cuenta en CntRecirc.

---
## NIVEL 2 · MEDIAS (cómo funciona)

**16. Explique la máquina de estados.**
Una variable Etapa (Int) y un CASE. 0 reposo → 10 MB lleva a P6 → 11 posicionando (T_Lectura) → 20 solicitud → 21 acuse → según resultado: negra normal = 30 (retiro robot), blanca o negra cíclica = 31/32 (CW) → 60 MC+MA a P2 → 61 MA a P1 → 62 T_Fin → 70 decide; no seguro = 40 MC a P3 → 41 posicionando → 50/51 CZ y vuelve a 10. 98 emergencia, 99 falla. [TIA]

**17. ¿Por qué usaron máquina de estados y no escalera?**
Porque es secuencial y con varias ramas; el estado único evita señales superpuestas, facilita las prioridades (emergencia primero) y se depura mirando solo `Etapa`. Para entradas/salidas simples se usan funciones sencillas.

**18. ¿Cuál es la prioridad de las transiciones globales?**
Emergencia > tVig (vigilancia) > tRobot > robot no listo (Falla_Enlace). Se evalúan antes del CASE en cada scan. [TIA]

**19. ¿Qué es la vigilancia (tVig)?**
Un temporizador (T_Vigilancia, 25 s por defecto) que corre mientras una cinta espera su sensor (etapas 10, 40, 60, 61) o el CW espera al brazo. Si vence: Falla_Vigilancia → etapa 99. Protege de cajas atascadas o sensores que no responden.

**20. ¿Y tRobot?**
Plazo total del robot desde la solicitud hasta el retiro (etapas 20, 21 y 30). Valor del informe: 60 s (la consola de la celda pide ≥45 s). Si vence: Falla_Robot → 99.

**21. ¿Cómo evitan que dos resultados a la vez confundan al PLC?**
nRes suma los bits de resultado activos. Si nRes=1 se guarda ese; si nRes>1, el Resultado es 3 (lectura no segura). Solo se acepta si la solicitud ya estaba publicada (PLC_CajaEnLectura) en el scan anterior. [TIA]

**22. ¿Qué es el handshake con el robot?**
1) PLC publica CajaEnLectura; 2) robot responde un resultado (negro/blanco/no seguro); 3) PLC guarda y activa ResultadoRecibido; 4) robot borra su resultado; 5) PLC sigue. Si es negra en modo normal, el robot además retira la caja y manda RetiroCompleto + FueraDeZona.

**23. ¿Qué pasa en modo cíclico con una caja negra?**
Se cuenta (CntNegras) y sigue la ruta blanca (Ruta=2): CW la pasa. Es una asunción marcada en el código ("ASUNCION: negro en cíclico sigue la ruta blanca"). Si el docente pregunta por qué, es porque en modo cíclico el robot no retira la caja.

**24. ¿Qué diferencia hay entre pérdida de comunicación y T_Robot?**
Pérdida de comunicación: el enlace TCP cae (500 ms sin tramas válidas) → RB_* = 0 → `NOT RB_Listo` en marcha → Falla_Enlace. T_Robot: el enlace está bien (servidor conectado) pero el robot no devolvió resultado a tiempo → Falla_Robot.

**25. ¿Qué contienen los 4 bytes de la trama?**
Byte 0 = 0x5A (cabecera), byte 1 = contador SEQ (0–255), byte 2 = bits de señales, byte 3 = XOR de los tres anteriores. PLC→Ubuntu: bits 0x01 CajaEnLectura, 0x02 ModoCiclico, 0x04 ResultadoRecibido, 0x08 Emergencia. Ubuntu→PLC: 0x01 Listo, 0x02 Negro, 0x04 Blanco, 0x08 NoSeguro, 0x10 RetiroCompleto, 0x20 FueraDeZona.

**26. ¿Cada cuánto se envían?**
Se envía al recibir una trama (NDR) o, de respaldo, cada 100 ms. Ubuntu envía cada 0,1 s.

**27. ¿Qué hace cada bloque de comunicación (TCON, TSEND, TRCV, TDISCON)?**
TCON abre la conexión (el PLC la inicia, ActiveEstablished=TRUE), TSEND envía los 4 bytes, TRCV recibe 4 bytes, TDISCON la cierra. Si falla se reintenta a los 2 s.

**28. ¿Cómo cambia el operador un tiempo?**
En Ajustes, el campo de E/S (p. ej. "P6 a lectura") escribe `T_LecturaN_ms` → `HMI.T_Lectura_ms` (DInt) → FB_Principal_SCL lo limita con LIMIT y lo convierte con DINT_TO_TIME → DB_Ajustes.T_Lectura → PT de tLect. [TIA]

**29. ¿Qué valores de fábrica tienen los tiempos?**
T_Lectura 1850 ms, T_CZ 2400, T_Fin 4600, T_Vigilancia 25 000, T_Robot 60 000; T_CW/T_CZe/T_CX 1500, T_Ret 1000. (Start values de HMI DB2; el botón Restaurar los vuelve a escribir.) [TIA]

**30. ¿Qué alarmas muestra el HMI?**
Cuatro alarmas discretas, clase Errors: Emergencia (bit 8), Comunicación (bit 9), Vigilancia (bit 10), Robot sin respuesta (bit 11), sobre `HMI.Alarms`. [TIA]

**31. ¿Cómo sabe el operador por qué se detuvo la máquina?**
Aviso en el visor de alarmas + la lista de textos de etapa (Etapa_Texto) en el panel. FC_HMI_Alarmas empaqueta las fallas en los bits de `HMI.Alarms`.

**32. ¿Qué es FC_Diagnostico_Sensores?**
Revisa la coherencia de los sensores (por ejemplo, un sensor activo cuando no debería) y alimenta DB_Diagnostico para mostrar en el HMI. Detalle en el archivo 06.

---
## NIVEL 3 · DIFÍCILES (por qué está hecho así)

**33. ¿Por qué EtapaAnt se guarda al inicio y no al final del scan?**
Corrección v0.3. Con el cambio de etapa, tVig debe reiniciarse (IN = FALSE) justo en el scan en que Etapa ≠ EtapaAnt. Si EtapaAnt se guardara al final, el primer scan de la etapa nueva seguiría contando con tiempo de la anterior (ej. 60→61: P1 recibiría solo lo que quedaba de T_Vigilancia y vencería normal → falsa Falla 99). Guardándola justo después de usarla, tVig se reinicia y P1 recibe todo T_Vigilancia.

**34. ¿Por qué la solicitud PLC_CajaEnLectura exige EtapaAnt=20?**
Para que MB_Orden ya esté en FALSE en el scan anterior (la cinta se detuvo) antes de pedir la lectura, y para no aceptar resultados viejos. La fórmula: (Etapa=20) AND (EtapaAnt=20) AND (PLC_CajaEnLectura OR nRes=0). Una vez publicada se auto-retiene hasta salir de 20. [TIA]

**35. ¿Por qué la etapa 51 pasa a 10 y no a 0?**
Porque la recirculación debe volver a leer la caja sin pedir una nueva MARCHA. Pasar por 0 exigiría marcha. Por eso la etapa 51 incrementa CntRecirc y va directo a 10.

**36. ¿Por qué en la etapa 11 la cinta sigue hasta vencer tLect pero en el scan del vencimiento no se da la orden de MB?**
Para retirar el mando antes de pasar a 20; la solicitud se publica un scan después. Así la caja está quieta cuando el robot la lee.

**37. ¿Cuándo se asigna CicloGuardado?**
Dentro de `IF tLect.Q`, al vencer T_Lectura, justo antes de ir a la etapa 20. Se "fija el modo" al pedir la lectura. En etapa 70 en cambio se lee `Ciclico` en vivo: si el operador desactiva el modo a mitad, la caja termina el ciclo y la máquina se detiene en el retiro (requisito 4.7 del enunciado).

**38. ¿Qué pasa con la emergencia exactamente?**
Etapa ≠ 98 y EmergenciaOK = FALSE → Etapa := 98. Todas las órdenes están a cero al inicio de cada scan (sección 4) y en 98 no se activa ninguna; además FC_Cintas y FC_Cilindros exigen EmergenciaOK en el permiso. Para salir: desenclavar seta + RECONOCER → si había falla pendiente va a 99; si no, a 0 y requiere MARCHA nueva.

**39. ¿Qué es el "Permiso" en FC_Cintas y FC_Cilindros?**
Cintas: Permiso = EmergenciaOK AND no hay orden ni salida de cilindro activa. Cilindros: Permiso = EmergenciaOK AND no hay motor en marcha; además CW exige RB_FueraDeZona. Hay enclavamiento mutuo: motores y cilindros no actúan a la vez. `Rechazo` es una señal que indica que se pidió algo y se bloqueó. No usan set/reset: al caer el permiso la salida cae sola.

**40. ¿Por qué el CW exige RB_FueraDeZona?**
Porque el brazo del robot puede estar sobre la mesa; el cilindro no debe empujar si el brazo está en zona. tCW solo cuenta mientras empuja de verdad y la vigilancia espera al brazo si no está fuera.

**41. ¿Qué hace FC_Habilitar_Salida / FC_Salidas?**
Pasa las marcas M_MA… (órdenes calculadas) a las salidas físicas %Q0.x, con habilitación por emergencia y modo. [Detalle en el archivo 04.] No afirmes cableado real sin la mesa.

**42. ¿Por qué usan DB_Ajustes y HMI (DB2) en vez de escribir directo?**
HMI DB2 (acceso no optimizado, PUT/GET habilitado para el panel) guarda lo que escribe el operador. FB_Principal_SCL copia a DB_Ajustes con LIMIT cada scan, así un valor absurdo escrito en el HMI no llega al secuenciador (límites 200–30 000 ms; vigilancia y robot 1000–120 000 ms). Los Start values de DB_Ajustes (T#1s…) se sobrescriben cada scan.

**43. ¿Qué pasa si se va la luz?**
Los DB no están marcados Retain, así que al reiniciar vuelven a los Start values (1850, 2400, …). Variables de proceso como Etapa también se inicializan; la máquina arranca en reposo. [TIA: Retain sin marcar; efecto exacto en CPU real: NO COMPROBADO online.]

**44. ¿Por qué 500 ms para el perro guardián de recepción y Ubuntu 1,5 s?**
PLC corta rápido (500 ms) porque no debe operar sin robot. Ubuntu espera 1,5 s porque el PLC puede tardar hasta 1 s en soltar un TSEND bloqueado (watchdog tWd=1 s). Es una asimetría intencionada.

**45. ¿Cómo se resincroniza un TCP con basura?**
`extraer_tramas` (Ubuntu) avanza byte a byte hasta encontrar 0x5A con XOR correcto. En el PLC, 3 tramas malas seguidas (fallosChk ≥ 3) desconectan y reconectan.

**46. ¿Por qué el XOR y no CRC?**
Es suficiente para detectar errores de bit simples en 4 bytes y es barato en SCL; no protege contra manipulación. (Si preguntan por seguridad informática: no hay autenticación ni cifrado, y la red es local aislada. Reconócelo.)

**47. ¿Qué es la multiinstancia?**
FB_Secuencia_SCL se llama como `Sec` dentro de FB_Principal_SCL; sus datos viven en FB_Principal_SCL_DB [DB16] y no tiene DB propio. [TIA]

**48. ¿Qué hace OB1 (Main)?**
Llama en orden: Entradas, Seguridad, secuencia (FB_Principal_SCL), Cintas/Cilindros, Salidas, Enlace PC (FB_Comm_PC), Alarmas y HMI, Diagnóstico. Orden importante: entradas primero, salidas al final del scan. [Archivo 02.]

**49. ¿Qué pasa si el operador cambia T_Lectura mientras corre?**
Cambia en el siguiente scan (LIMIT, DINT_TO_TIME); si la etapa 11 ya está contando, el PT nuevo se aplica en vivo (comportamiento de TON). No lo medimos en mesa: [MESA].

**50. ¿Cómo justifican que su programa cumple la rúbrica?**
A (PLC, 16): secuencia completa con prioridades, emergencia, enclavamientos, contadores, modo NORM/CICLO, vigilancia. B (HMI, 10): 9 pantallas, ajustes, alarmas, curvas, usuario. C (Comunicación, 4): TCP cliente/servidor con trama verificada y reconexión. D (Informe, 10): tablas, diagramas, pruebas. No garantizamos nota; mostramos evidencia.

---
## NIVEL 4 · RECONTRA DIFÍCILES (trampas y casos límite)

**51. "Pulso la seta en la etapa 20 justo cuando el robot manda blanco. ¿Qué pasa?"**
En ese scan, sección 3 (transiciones globales) se evalúa antes del CASE: Etapa := 98 y el CASE ejecuta la rama 98 (no la 20). El resultado se descarta; en 98 `#Resultado := 0` al reconocer. La emergencia siempre gana.

**51b. (continuación) "¿Y si el cilindro CW estaba extendido?"**
Todas las órdenes se ponen a 0 en sección 4 y 98 no activa ninguna; FC_Cilindros además exige EmergenciaOK. El vástago retorna cuando la salida cae según el tipo de cilindro (retorno por muelle o bobina): [MESA / no comprobado en TIA: no conocemos el cilindro físico].

**52. "¿Por qué no usar un set/reset para la falla y sí para el enclavamiento?"**
Las fallas sí se mantienen (Falla_* se quedan en TRUE hasta RECONOCER en la 99). Los permisos no usan set/reset porque queremos que caigan al desaparecer la condición (fail-safe a salida desactivada).

**53. "Si Ubuntu se desconecta en el reposo (etapa 0), ¿hay falla?"**
No: la regla es `Etapa <> 0 AND NOT RB_Listo`. En reposo solo no arranca (MARCHA exige RB_Listo). Una vez en marcha, cualquier pérdida → Falla_Enlace. Es intencional.

**54. "¿Qué pasa si P6 nunca se activa?"**
En la etapa 10, vigilando = TRUE; tras T_Vigilancia (25 s) → Falla_Vigilancia → 99 → alarma "Mesa: tiempo de vigilancia excedido". Se sale con RECONOCER si RB_Listo y emergencia sana.

**55. "¿Y si P6 se activa dos veces (rebote)?"**
Usamos R_TRIG (flanco) y en la etapa 10 solo se pasa a 11 con rP6.Q; rebotes posteriores en etapas donde no se usa rP6 se ignoran. Si hubiera rebote en el instante, el PLC no filtra: [no hay antirrebote por software; no comprobado en mesa].

**56. "¿Qué hace el PLC si Ubuntu manda Negro y Blanco a la vez?"**
nRes=2 → Resultado 3 (no seguro) → ruta recirculación. No se cae; se trata como lectura no segura.

**57. "¿Y si llega un resultado cuando nadie lo pidió?"**
PLC: solo se mira en la etapa 20 con PLC_CajaEnLectura ya publicada; fuera de ahí se ignora. Ubuntu: `fijar_resultado` rechaza si PLC_CajaEnLectura no está activa o ya se atendió.

**58. "¿Cómo garantizan que el resultado no es de la caja anterior?"**
Doble barrera: (a) PLC publica la solicitud un scan antes; (b) en la etapa 20 exige nRes=0 para republicar (robot sin resultado pendiente); (c) Ubuntu limpia todo al flanco de nueva solicitud y al recibir ResultadoRecibido. [Comprobado en código; en mesa: según lo reportado.]

**59. "¿Su sistema es seguro (SIL/PL)?"**
No lo afirmamos. La emergencia es una entrada estándar NC procesada por software; no hay certificación ni relé de seguridad dedicado en el programa. Para una máquina real habría que cortar potencia por hardware. Es una demostración académica.

**60. "¿Por qué el PLC es cliente y no servidor?"**
Decisión de diseño: el PLC (S7-1200) abre la conexión (ActiveEstablished=TRUE) y reintenta cada 2 s si cae; el PC Ubuntu escucha en 2000. Así el PLC se reconecta solo cuando el servidor reinicia, sin intervención.

**61. "¿Qué pasa si Ubuntu reinicia el servidor mientras la mesa trabaja?"**
Sin tramas por 500 ms → desconecta → RB_*=0 → en marcha: Falla_Enlace → 99. Al volver el servidor, el PLC reconecta (hasta 2 s de espera + TCON), pero la falla se mantiene hasta RECONOCER con robot listo.

**62. "¿Un TSEND bloqueado puede congelar todo?"**
Hay perros guardianes: tConWd 3 s en TCON, tWd 1 s en TSEND; sueltan REQ para forzar un flanco nuevo. Además, con enlace caído se pone txPend en FALSE.

**63. "¿Por qué con T_Robot=60 s si el robot tarda menos?"**
La consola de la celda pide ≥45 s; 15 s solo se usó como ensayo en simulación. Más holgura evita falsos Falla_Robot si el robot está lento; el costo es que una falla real tarda más en detectarse.

**64. "¿Cuántos scans dura la etapa 11→20?"**
No lo medimos. Lógicamente: al vencer tLect (scan N) Etapa pasa a 20; en el scan N+1 EtapaAnt=20 y se publica CajaEnLectura; el robot responde por TCP en ≥1 ciclo de envío (≤100 ms). [SIMULADO / deducido]

**65. "El HMI dice 'PARO detiene (solo en marcha)'. ¿Es así?"**
La ayuda es descriptiva. La lógica: `HMI_ParoSim=1` baja EmergenciaOK en cualquier etapa (FC_Seguridad red 1). Debemos aclarar que el texto es simplificado; es una inconsistencia menor que reconocemos.

**66. "¿Cómo demuestran que el programa cargado en el PLC es el de su informe?"**
Con la herramienta Online → Compare offline/online; no la hicimos hoy (TIA offline). Si no, decir: "el proyecto que mostramos es el entregado; la comparación online/offline la haremos aquí." [NO COMPROBADO]

**67. "Si el robot dice RetiroCompleto sin FueraDeZona…"**
Etapa 30 exige AMBOS: `RB_RetiroCompleto AND RB_FueraDeZona`. Si falta uno, no sale de 30; tRobot (60 s) vencerá → Falla_Robot.

**68. "¿Qué mejorarían?"**
(1) Autenticación/cifrado y secuencia validada también en el PLC; (2) relé de seguridad para la seta; (3) antirrebote; (4) Retain para contadores y tiempos; (5) tag de acuse HMI para alarmas; (6) guardado de la receta en memoria no volátil; (7) pruebas automáticas de la máquina de estados; (8) unificar el texto de Ayuda con la lógica.

---
## PREGUNTAS TRAMPA (cuidado con la respuesta)
- **"¿El PLC clasifica por color?"** No. El color lo da la cámara/nodo del robot; el PLC solo recibe un bit de resultado. Los archivos Ubuntu de `puente.py`/`nodo_plc.py` solo transportan señales.
- **"¿El robot se movió porque la salida estaba activa?"** Una salida activa en el PLC no prueba movimiento. Hay que verlo en la mesa/consola.
- **"¿Probaron todos los casos?"** Di qué probaron realmente [MESA] y qué fue simulación [SIMULADO]; el resto es lógico/deducido.
- **"¿El tiempo es 15 s o 60 s?"** 60 000 ms en el informe actual; 15 s solo en ensayo simulado.
- **"¿Por qué DB_Ajustes tiene T#1s si usan 1850?"** Esos Start values se sobrescriben cada scan con los valores del HMI.
- **"¿Start value o Monitor value?"** Start value es el inicial en el programa; Monitor value es el valor real online. No los mezcles.
- **"¿Por qué el informe y el programa dicen lo mismo?"** Las tablas de tiempos del informe se tomaron de los Start values del HMI DB2; el programa abierto es el que verificamos en pantalla. Comparación con la CPU: pendiente.
- **"¿Hay video?"** El enlace del video en el informe aún está vacío (`\videoenlace`). No digas que existe.

## Cómo responder (formato corto)
1. Una frase directa. 2. El bloque/pantalla donde se ve. 3. Un ejemplo con valores reales. 4. Qué pasa si falla. Si no sabes: "eso lo comprobamos en mesa" o "no lo verifiqué en el programa".

## Reparto sugerido para preguntas individuales
- Persona A: secuencia y prioridades (16–23, 33–38, 51–58).
- Persona B: comunicación y Ubuntu (24–27, 44–46, 60–62).
- Persona C: HMI, alarmas y ajustes (28–31, 42–43, 65).
- Persona D: seguridad, enclavamientos y mejoras (11, 38–41, 59, 68).
Todos: preguntas 1–15 y las trampas.

## Lo que NO sé con certeza (declaralo si preguntan)
Valores online; igualdad proyecto–CPU; animaciones HMI; cableado físico real; cuál nodo publica color/retiro en cada ensayo; tipo físico de cilindro (retorno por muelle o doble efecto); antirrebote en sensores; video.
