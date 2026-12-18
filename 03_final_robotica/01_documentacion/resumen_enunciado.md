# Resumen del enunciado (IMT-343, UCB Tarija, 20/11/2026)

Proyecto: clasificación de cajas metálicas por color (negra/blanca) con recirculación y robot ABB.

## Hardware
- PLC Siemens S7-1200 CPU 1212C AC/DC/Relé (8 DI, 6 DO relé). Módulos de ampliación NO se usan.
- 3 cintas (MA=cinta1, MB=cinta2, MC=cinta3), 3 cilindros (CW, CZ, CX) con electroválvula monoestable, sin finales de carrera.
- 6 sensores PNP 24 VDC (P1..P6), pulsador verde (NA), paro de emergencia (NC).
- Switch Allen-Bradley: PLC + robot ABB + PC (TIA Portal) + HMI.
- Robot ABB = IO-Device PROFINET; S7-1200 = IO-Controller.

## Flujo
1. Cinta 2 lleva caja hasta P6 + T_Lectura -> frente a CW (posición de lectura).
2. PLC avisa al robot; robot responde: NEGRO / BLANCO / NO SEGURO.
3. Negro: robot retira la caja. No seguro: CW -> cinta 3 -> CZ -> cinta 2 -> relee. Blanco: cintas 3+1 juntas hasta P1, operador retira (modo cíclico: CX la devuelve).
4. Una caja a la vez. Modo cíclico desde HMI (robot NO retira).

## Señales PROFINET
PLC->Robot: PLC_CajaEnLectura, PLC_ModoCiclico, PLC_ResultadoRecibido, PLC_Emergencia
Robot->PLC: RB_Listo, RB_ResNegro, RB_ResBlanco, RB_ResNoSeguro, RB_RetiroCompleto, RB_FueraDeZona

Handshake: PLC activa CajaEnLectura -> robot activa SOLO un resultado -> PLC guarda, activa ResultadoRecibido, baja CajaEnLectura -> robot borra resultado -> PLC baja ResultadoRecibido -> (A) espera RetiroCompleto; (B/C) CW solo si FueraDeZona.
Fallas: RB_Listo caído/comunicación perdida -> paro; T_Robot 15 s; dos resultados a la vez = no seguro.

## Temporizadores
T_Lectura, T_CZ, T_Fin (ajustar en mesa), T_CW/T_CZ_empuje/T_CX 1,5 s, T_Retorno 1 s, T_Vigilancia 10 s, T_Robot 15 s.

## E/S (NO confirmada, verificar en tablero)
I0.0-I0.5 = sensores P1..P6 (orden por confirmar), I0.6 = paro NC, I0.7 = marcha. Q0.0-Q0.5 = CW, CZ, CX, MA, MB, MC (orden por confirmar).

## Seguridad
Paro NC con prioridad; enclavamientos (cilindro no empuja con cinta en movimiento, cinta no arranca con cilindro extendido, CW solo con FueraDeZona). Pruebas con tensión/robot SOLO con docente presente.

## Entregables
Tabla componentes, E/S verificadas, GRAFCET, programa TIA comentado, config PROFINET, HMI, protocolo de pruebas, video, conclusiones. Rúbrica: E/S 10, GRAFCET 15, PLC 25, PROFINET 15, HMI 15, Seguridad 10, Informe 10.
