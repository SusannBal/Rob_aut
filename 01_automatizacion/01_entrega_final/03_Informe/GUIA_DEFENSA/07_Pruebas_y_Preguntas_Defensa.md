# 07 · Pruebas, fallas, comparaciones y preguntas de defensa

## Índice
1. Estado · 2. Pruebas E1–E5 y adicionales · 3. Caso E: emergencia (resumen) · 4. Análisis de fallas · 5. Ejercicios resueltos · 6. Comparaciones · 7. Preguntas (fáciles/intermedias/difíciles) · 8. Repaso: glosario, etapas, mapa de bloques, señales, pruebas · 9. Diferencias entre fuentes · 10. Sin comprobar

## 1. Estado
Todo el contenido técnico proviene de los otros archivos (cada dato con su etiqueta). Las pruebas físicas **[MESA]** son lo que reportó la usuaria y/o el informe (15-dic); no tengo fotos, video ni trazas. El rubro de video del informe sigue vacío (`\videoenlace`, main.tex línea 14) [PENDIENTE]. La rúbrica y su relación con la nota: el docente evalúa evidencia y respuesta; esto no garantiza ninguna nota.

## 2. Pruebas
> **Ojo:** E3, E4 y E5 están como **reportadas**; falta reunir fichas, contadores, etapas y video de cada una. En el ensayo blanco inicial, Ubuntu enviaba **blanco fijo** (color no obtenido de la cámara); un ensayo posterior con cámara debe anotarse por separado. La columna "Observado" no es evidencia medida.

| Caso | Esperado | Observado / fuente | Simulado | Pendiente |
|---|---|---|---|---|
| **E1** marcha + negra | MB hasta P6, lectura, retiro por ABB, listo | recorrido hasta lectura y retorno con caja `10→11→20→21→30→0` [MESA, reportado] | color negro y retiro simulados; simulador Python 32 casos [SIMULADO] | retiro físico por ABB; clasificación por cámara |
| **E2** blanca | CW con brazo fuera, MC+MA, P2, parada en MA, CntBlancas | correcto [MESA, reportado] | color posiblemente simulado (confirmar) | relacionar con cámara real |
| **E3** no segura | CZ recircula, nueva lectura sin MARCHA | correcto, dos recirculaciones [MESA, reportado] | idem | — |
| **E4** cíclico | CX reinyecta; una lectura por vuelta; desactivar | correcto [MESA, reportado]; contadores por vuelta | idem | negro cíclico con robot real |
| **E5** emergencia | detiene, aviso, sin rearranque, reanuda | seta física, 6 salidas en 0, EMERGENCIA, RECONOCER y marcha nueva [MESA, reportado] | PARO del HMI [MESA] | cable cortado de la seta |
| Vigilancia | 99 hasta RECONOCER | caja ausente → 99 → RECONOCER → 0 [MESA, reportado] | | |
| Falla de comunicación | detener/no arrancar; alarma 2 | solo simulador [SIMULADO] | corte a 500 ms | físico: [PENDIENTE] |
| T_Robot | 99, alarma 4 | solo simulado (15 s en el ensayo del informe) | [SIMULADO] | físico |
| Extras (E4-X etc.) | — | no los tengo documentados aquí | | [PENDIENTE] |

## 3. Caso E (emergencia)
`I8_Emergencia=0` → `M_Emergencia_OK=0` (FC_Entradas red 7) → `EmergenciaOK=0` (FC_Seguridad red 1) → `Etapa:=98` (secuencia sección 3) → mandos 0 → `Orden AND EmergenciaOK`=0 en las 6 salidas → `AlarmaEmergencia` → `HMI.Alarms` bit 8 → EMERGENCIA en el panel; `PLC_Emergencia`=1 hacia Ubuntu. Salida: soltar seta + RECONOCER (→0, o 99 si hay falla pendiente) + MARCHA nueva. Sin corte de potencia cableado ni certificación documentados. Ver tabla de scans en `02`.

## 4. Análisis de fallas
| Caso | Observaría | Hipótesis (sin asegurar) | Revisar primero | Valor esperado | No concluir | Coordinar |
|---|---|---|---|---|---|---|
| Panel cambia un tiempo, el PLC no | campo cambia, comportamiento igual | tag mal ligado, PUT/GET, valor limitado por LIMIT | campo → General → PLC tag; `HMI.T_*_ms` online | PLC tag = `HMI.T_*_ms` | que el PLC no lee: tal vez LIMIT lo acotó | docente |
| La caja no llega a P6 | PASO 10; luego FALLA/99 a T_Vigilancia | sensor, alineación, cinta | `M_P6`, DB_Diagnostico.Conteo_S6 | M_P6 pasa a 1 al cruzar | que el sensor está dañado | — |
| P2 ya activo al entrar a 60 | etapa 60 sin avanzar | no hay flanco 0→1 | `M_P2` online | 1 constante → vence tVig | que P2 falla | retirar la caja y reiniciar con reconocimiento |
| Robot listo, sin color | etapa 20/21/30 hasta T_Robot, alarma 4 | cámara, clasificador, Ubuntu | `RB_Listo`, `RB_Res*`, etapa | RB_Listo=1; ningún RB_Res* | que sea pérdida de comunicación | compañero de Ubuntu |
| Ubuntu deja de enviar | 500 ms → desconecta; alarma 2 | red, servidor caído | `EnlaceOK`, `RB_*` en 0 | RB_Listo=0 | cuál lado falló | compañero de Ubuntu |
| Salida activa, cilindro quieto | `Q*` en 1 sin movimiento | aire, válvula, cableado | salida online, observar la mesa | — | que el PLC falló | docente |
| Alarma antigua | aviso viejo en visor | histórico no acusado | estado y hora; bits de Alarms | bit=0 | que sigue activa | — |
| Seta liberada y se intenta arrancar | no arranca | etapa 98 sin reconocer | `Etapa`=98; RECONOCER | 98→0 con reconocer | — | — |
| `Prueba_*` activa | color "fantasma" | botón de Pruebas mantenido | `Prueba_*` online | 0 | que la cámara decidió | — |
| Salida forzada | salida no obedece | tabla de forzado | Watch/force table | — | — | docente (no forzar) |
No forzar salidas, cambiar cableado ni descargar durante una prueba sin coordinación y supervisión.

## 5. Ejercicios resueltos
1. **Señal de P6 al HMI:** `I6_P6 %I0.5 → FC_Entradas red 6 → M_P6 → #Sec.P6 → rP6 → Etapa 10→11 → DB_Secuencia.Etapa → tag Etapa → PASO` (ruta: Main→FC_Entradas; FB_Principal_SCL; FB_Secuencia_SCL; tag HMI).
2. **Quién controla CW:** orden en FB_Secuencia_SCL etapa 31 → FC_Cilindros_SCL `Mando_CW` → `M_CW` → FC_Salidas red 4 → `Q6_CW %Q0.5`.
3. **Red en serie/paralelo:** FC_Entradas red 8 es paralelo (OR); FC_Habilitar_Salida es serie (AND).
4. **DB de instancia de un FB:** FB_Principal_SCL → `FB_Principal_SCL_DB [DB16]`; FB_Comm_PC → `DB_Comm_PC [DB17]`; FB_Secuencia_SCL → multiinstancia dentro de DB16.
5. **LIMIT:** `T_Fin_ms` (200–30000): 150→200; 4600→4600; 35000→30000.
6. **Etapa 60 no termina:** revisar `M_P2` (¿flanco?), MC/MA girando (`M_MC`, `M_MA`, `Q3_MC`, `Q1_MA`), tVig; hay emergencia/cilindro pedido que bloquee cintas (Permiso); espera final: 99.
7. **Pérdida vs. falta de resultado:** archivo 05, sección 6.
8. **Tipo de variable:** `nRes` → Temp (FB_Secuencia_SCL); `EtapaAnt` → Static; `EmergenciaOK` (de FB_Principal_SCL) → Input; `Falla_Robot` → Output.

## 6. Comparaciones
| Tema | A | B | Ejemplo |
|---|---|---|---|
| FC vs FB | sin memoria | con memoria + DB instancia | FC_Entradas / FB_Comm_PC |
| DB global vs instancia | datos de todos | memoria de un FB | DB_Robot / DB_Comm_PC |
| Input / Output / InOut | solo lee / entrega / lee y modifica | | EmergenciaOK / Falla_Robot / AlarmaVigilancia |
| Temp vs Static | se pierde cada llamada | se conserva | Mando_MA / EtapaAnt |
| TON vs R_TRIG | tiempo | evento de un scan | tLect / rP6 |
| Orden/mando/salida | pide | tras enclavar | MB_Orden / M_MB / Q2_MB |
| T_CZ vs T_CZ_empuje | posicionar frente a CZ | vástago extendido | etapa 41 / 50 |
| Comunicación vs robot sin respuesta | sin tramas 500 ms | conectado sin color, T_Robot | alarma 2 / 4 |
| Acusar vs reconocer | aviso del visor | falla en el PLC | |
| Start vs Monitor value | tabla offline | CPU online | 1850 (Start) |
| Simulado vs real | Prueba_*/color fijo | cámara | |
| Salida activa vs movimiento | `%Q` en 1 | cilindro movido | sin finales de carrera |
| Dirección mostrada vs escrita | TIA la muestra | lógica la escribe | `%DB2.DBX0.0` sobre `"HMI".HMI_Marcha` |

## 7. Preguntas (resumen; respuestas más largas en cada archivo)
**Fáciles.** (1) ¿Qué es OB1? Ejecuta los bloques cada scan [Main]. (2) ¿Qué hace FC_Entradas? Copia entradas a marcas [FC1]. (3) ¿Qué es una etapa? Valor de `Etapa` [CASE]. (4) ¿Qué significa NC? 1 = sana [FC_Entradas red 7]. (5) ¿Qué es un flanco? 0→1, un scan [R_TRIG].
**Intermedias.** (6) ¿Por qué el HMI usa tags y el PLC DB `HMI`? porque el KTP400 accede por símbolos a un DB no optimizado. (7) ¿Cómo evita el rearranque? 98 exige reconocer y marcha nueva. (8) ¿Qué es la multiinstancia `Sec`? FB dentro de FB, memoria en DB16. (9) ¿Por qué LIMIT? protege contra valores absurdos del panel. (10) ¿Cómo se evita que el robot lea la caja antes de tiempo? la solicitud espera `EtapaAnt=20` y `nRes=0`.
**Difíciles.** (11) Dos colores a la vez → no seguro. (12) Desactivar cíclico en 62 → en 70 se lee en vivo → 0. (13) ¿Es seguridad certificada? No. (14) ¿Cómo sabes que el cilindro llegó? No hay finales de carrera. (15) ¿Qué demuestra que la cámara clasificó? Nada del PLC: falta relacionar imagen–clasificación–resultado.
Para cada pregunta: mostrar el bloque indicado; repregunta típica "¿y si falla…?" → ver tabla de fallas; error común: afirmar físicamente lo que solo es lógica.

## 8. Repaso

**Glosario:** *Acuse*: `PLC_ResultadoRecibido`. *CASE*: selector de etapa en SCL. *DInt*: entero de 32 bits. *Enclavamiento*: condición que bloquea. *ET*: tiempo transcurrido del TON. *FB/FC/OB/DB*: ver 01. *HMI*: panel. *IN/PT/Q*: entradas y salida de un TON. *Multiinstancia*: FB dentro de FB. *nRes*: número de colores activos. *Orden/mando/salida*: ver 04. *P1–P6*: sensores. *PLC_/RB_*: señales hacia/desde el robot. *R_TRIG*: flanco de subida. *Reconocer*: borrar falla en el PLC. *Scan*: ciclo del PLC. *Start value*: valor inicial offline. *TCP*: protocolo de transporte. *Trama*: paquete de 4 bytes. *TON*: temporizador con retardo.

**Hoja rápida de recorridos:**
- Blanca: 0→10→11→20→21→31→32→60→61→62→70→0.
- Negra normal: 0→10→11→20→21→30→0.
- No segura: …21→31→32→40→41→50→51→10→11→20…
- Cíclico: …70→71→72→10.
- Emergencia: cualquiera→98→(reconocer)→0 ó 99. Falla: cualquiera→99→(reconocer)→0.

**Mapa de bloques:** Main → FC_Entradas; FC_Seguridad; FC_Enlace_PC → DB_Comm_PC(FB_Comm_PC); FB_Principal_SCL_DB → [Sec(FB_Secuencia_SCL), FC_Cintas_SCL, FC_Cilindros_SCL]; FC_Alarmas; FC_Salidas → FC_Habilitar_Salida ×6; FC_HMI_Alarmas; FC_HMI_Animaciones; FC_Diagnostico_Sensores.

**Señales PLC_/RB_:** ver 05 (4 + 6). **Sensores y salidas con direcciones:** ver 01.

**Pruebas:** realizadas [MESA, reportado]: E2, E3, E4, E5 (sin cable cortado), vigilancia, sensores, motores y válvulas; simuladas: color, retiro negro, falla de comunicación, T_Robot, 32 casos Python; pendientes: retiro por ABB, cable cortado de la seta, comunicación real perdida, cámara↔resultado, video del informe.

## 9. Diferencias entre fuentes
1. T_Robot: DB HMI (Start) 60 000 = informe actual 60 000; guías antiguas 15 000 (el 15 000 aparece solo como ensayo).
2. T_Lectura/T_CZ: DB y Restaurar 1850/2400 = informe; guías antiguas 2000/1000.
3. Informe dice compilación PLC con 1 advertencia; hoy 0.
4. Informe numera FC_Diagnostico como segmento 8; Main real: red 9 (8 y 10 vacías).
5. FB_Secuencia [FB1] existe sin llamadas; no está en el informe.
6. Comentarios de FC_Entradas redes 2–6 ("Red 1"), tildes dañadas en FB_Comm_PC.
7. Comentario de `HMI_ParoSim` dice "solo PLCSIM" pero actúa como PARO también en mesa.

## 10. Sin comprobar
(Actualizado; ver `00` y `08`.) Ya revisados: Inicio, Curvas, Usuario, Ayuda, HMI alarms, DB16, archivos Ubuntu (copias locales). **Sigue sin comprobar:**
- Animaciones del HMI y si cada botón (p. ej. PARO) está visible/habilitado en cada estado: la lógica acepta `HMI_ParoSim` en cualquier etapa, pero un botón oculto o inactivo impediría usarlo.
- Valores online.
- Igualdad proyecto abierto = programa cargado en la CPU (hasta comparar online/offline, solo se puede decir "el proyecto abierto offline").
- Cámara↔resultado↔PLC en un mismo ensayo.
- Datos de las pruebas E3, E4, E5: fichas usadas, contadores finales, etapas observadas y video. Hoy son solo lo reportado.
- Origen del color en cada ensayo: el ensayo blanco inicial usó blanco fijo desde Ubuntu; si después hubo un ensayo con cámara, debe registrarse aparte.
- Tiempo real de entrega de tramas PLC→Ubuntu (no medido).
- Video del informe.
