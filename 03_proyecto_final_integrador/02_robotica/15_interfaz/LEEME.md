# Interfaz v2 · fase 1

Panel web ligero que **observa** el servidor del PLC (`10_puente_tcp/servidor_pc.py --interfaz PUERTO`). No cambia la lógica de la última prueba por terminal:
**sin AUTORIZO ni permisos** (siguen C02, el GO de hoy, el docente y la seta); se abre sola en el navegador (`--no-abrir` lo evita).

- Arriba, siempre: contadores, estado (PLC, modo, robot, pinza, cámara 2), **Volver a cero** (detiene lo que haya en curso y lleva el brazo a la pose inicial) y **PARAR** (tecla Esc).
- Planta: visor del zip del usuario (`web/visor`, orig. en `_insumos/Visor_Planta_HMI`). Caja gris = aún sin leer, negra/blanca = lectura de la cámara 1, ámbar con «?» = **no segura** (visor `Visor_Planta_HMI_Recirculacion`). Cintas, pistones y recorrido de la caja blanca son **animación estimada** (el PLC solo manda 4 bits); el brazo sigue los objetivos reales que envía el actuador.
- Cámaras: 1 sola, 2 sola o las dos. La cámara 2 solo actúa como antes (paros / caja negra que desaparece).
- Brazo: ángulos, velocidades, punta, tiempo del movimiento y del ciclo. PLC: **solo lectura** (Windows no expondrá comandos): secuencia del enlace (Espera caja → Lectura → Resultado enviado → PLC recibió → Brazo retira → Listo), los 10 bits y cada cambio de bit en Eventos. El modo forzado (Lectura: Cámara / Forzar negra / blanca / no segura) está en la tarjeta del Brazo.

Prueba sin hardware: `python3 interfaz.py --demo 9200` y abrir http://127.0.0.1:9200 · Tests: `python3 -m unittest test_interfaz`.

Recirculación (no segura): CW → MC → P3 → CZ → MB y vuelve a leerse con el **mismo id**; en cada vuelta se sigue el resultado que llegue. Modo cíclico: retorno por CX (estimado). Emergencia o pérdida de enlace congelan la animación. Sensores P1–P6 salen de la posición de la caja (estimados).

## Brazo: pestañas (Velocidades · Gráficas · Cálculos · Rutas)
- **Gráficas:** ángulos o velocidades de J1–J6 en los últimos 30 s.
- **Cálculos:** matriz T₀₆, punta, inclinación, valores singulares σ, condición, det J y Jacobiano (modelo VEVAS, el mismo del robot).
- **Rutas:** 3 opciones de **recojo** (actual / giro primero / suave) y 3 de **dejado** (enseñada / directa / alta segura) con tiempo del modelo, recorrido, pico por orden y holgura. Se elige para el PRÓXIMO ciclo (no con el brazo en ciclo). Defecto = las dos probadas en el robot real. «Directa» omite `cero_alto` (no estira J3 y luego la recoge): ~45 s vs ~71 s. Las marcadas «sin probar» no se han movido en el robot real: probar a baja velocidad.
- Código: `11_robot_integracion/rutas.py` (`RECOJOS`, `generar_recojos`, `tramo_recojo`), `control_ciclo.ruta_recojo`, `actuador_sobre_caja._puntos`.
