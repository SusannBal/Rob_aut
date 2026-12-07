# 04 · Qué probar en el laboratorio (mesa real)

Complementa `PLAN_LABORATORIO.md` y `tia/MAPA_ES_VERIFICADO.md`. Nada del mapa de E/S fue medido: todo es hipótesis hasta esta visita. **Con el docente presente y sin energizar los actuadores hasta cerrar los puntos 1 y 2.**

## Fase A · Seguridad y mapa de E/S (solo lectura)
1. **Emergencia y marcha (`I0.6` / `I0.7`)**: sin pulsar nada, la entrada que lee 1 es la seta NC; la que lee 0 es el pulsador verde NA. Accionar cada uno y confirmar 1→0 y 0→1. Si están al revés, intercambiar solo las direcciones de `I7_Emergencia_NC` e `I8_Marcha` en la tabla de variables.
2. Confirmar con el docente si la seta corta físicamente la potencia.
3. **Sensores P1 a P6 (`I0.0` a `I0.5`)**: pasar una caja por cada sensor y anotar cuál bit cambia. Comprobar la polaridad de P5 y P6 (fotoeléctricos, reflectivo con placa).

## Fase B · Salidas (con cajas retiradas y manos fuera)
4. Forzar una a una `Q0.0` a `Q0.5` desde la tabla de observación (modo manual): anotar qué elemento mueve cada una (MA, MB, MC, CW, CZ, CX) y el sentido de giro. Verificar el orden Q0.3/Q0.5 y Q0.0/Q0.2 señalados como dudosos.
5. Medir cuánto tarda cada cilindro en extender y retraer (no hay finales de carrera).
6. Tiempos de cinta: de MB a P6, de P6 a CW, de CW a P2, de P2 a P1.

## Fase C · Calibración de tiempos (`DB_Ajustes`)
7. Ajustar `T_Lectura`, `T_CZ`, `T_Fin`, `T_CW`, `T_CZ_empuje`, `T_CX`, `T_Retorno`, `T_Vigilancia` y `T_Robot` según lo medido, con margen razonable. Anotar los valores definitivos.

## Fase D · Protocolo de pruebas (`protocolo_pruebas.csv`, columnas MESA)
Orden recomendado: P01 marcha y lectura → P02 negra → P03 blanca → P04 no segura repetida → P05 cíclico → P06 desactivar cíclico → P08 robot no listo → P07 robot no responde → P13 caja ausente → P14 CW inhibido → P15 enclavamientos → P11 resultados simultáneos → P10 pérdida de `RB_Listo` → P09 pérdida de Ethernet → **P12 emergencia y rearme (al final)**.
Registrar para cada caso: resultado observado, conformidad, fecha, responsable y evidencia (foto o video).

## Fase E · Robot y HMI
- Con el robot ABB y el PC Ubuntu con ROS: verificar `RB_Listo`, `RB_ResNegro`, `RB_ResBlanco`, `RB_RetiroCompleto` y `RB_FueraDeZona` con el enlace real.
- Con el KTP400 Basic: cargar la HMI y probar botones (Marcha, Cíclico, Reconocer), alarmas y ajustes.

## Preguntas abiertas para el docente
- ¿La negra en modo cíclico sigue la ruta blanca y se cuenta al acusar?
- ¿Qué funciones admite el KTP400 Basic (alarmas, gráficos, scripts)?
- ¿Qué bloque de comunicación y qué puertos se usan con el robot?
