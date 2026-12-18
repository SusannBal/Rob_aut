# Subir la velocidad del brazo (preparado, NADA instalado)

Hoy el brazo va al **5 %** de la ficha ABB porque el módulo `VEVAS_RWS.mod` (corre dentro del IRC5) calcula el tiempo mínimo de cada
tramo como `t = max(0.5, kPico·|Δq|/vLim)` con `vLim = [12.5,12.5,12.5,16,16,21] °/s` y `kPico = 2.5`. La PC no puede pedir más.

## Carpetas
- `originales_5pct/`  copia de seguridad: `VEVAS_RWS.mod`, `rws_cliente.py`, `evidencia_c02.json` (C02 del 2026-12-14, vale para el 5 %).
- `modificados_50pct/`  los mismos archivos con vLim al 50 % (`[125,125,125,160,160,210]`) y `cambio.diff` con lo que cambia.
- `preparar_velocidad.py <pct>`  genera otra carpeta `modificados_<pct>pct/` (entre 5 y 50). Ej.: `python3 preparar_velocidad.py 35`.

## Archivos del repo que corresponden (repo SusannBal/Rob_aut, `04_hito3_4_control_real/02_vevas_studio`)
- `05_rapid/VEVAS_RWS.mod`      <- el que manda (corre en el controlador)
- `07_vevas/rws_cliente.py`     <- valor por defecto en la PC (la PC lee el .mod, esto es respaldo)
Los comentarios en `07_vevas/c02.py` y `velocidad.py` dicen "5 %"; no hace falta tocarlos. Los tests en `06_tests/` comprueban 12.5…, fallarán con otro valor.

## Cuándo y cómo (con el docente, brazo en AUTO, zona libre, seta a mano)
1. Avisar al otro grupo / a Susann: el módulo VEVAS_RWS lo comparte el repo.
2. Copiar `modificados_50pct/VEVAS_RWS.mod` y `rws_cliente.py` al repo (en sus rutas de arriba).
3. `python3 levantar_vevas.py` (apaga motores unos segundos, instala el módulo, motores ON, Start; el FlexPendant pregunta «Aceptar objetivos…»: Iniciar).
   Hace falta GO de hoy (ya tiene tope 50 %) y que `evidencia_c02.json` NO impida: al cambiar el módulo cambia su huella, así que primero:
4. `python3 02_herramientas/verificar_c02.py` (mueve cada junta y mide la velocidad real; escribe un `evidencia_c02.json` nuevo). Sin ese ok los scripts reales se niegan a mover.
5. Probar primero con `prueba_transporte.py --giro … --centro … --real` (un solo permiso) y mirar si la caja resbala en la pinza.

## Para volver al 5 %
Copiar de vuelta los tres archivos de `originales_5pct/` y repetir el paso 3 (la evidencia vieja vuelve a coincidir con el módulo).

## Ojo
- El tiempo real NO baja 10 veces: `kPico = 2.5` y las esperas fijas (2 s al sostener, 2 s al soltar, 5 s retirar caja) siguen igual. Con 50 % el ciclo del brazo baja de ~96 s a unos 20–30 s.
- A más velocidad la caja agarrada con la pinza (sin sensor de agarre) puede deslizarse en los giros de J1 (76°): subir por pasos (p. ej. 20 %, 35 %, 50 %) y revisar.
- Estos archivos NO están instalados: el brazo sigue a 5 % hasta que se haga el paso 3.


## Para el 35 % (decidido 2026-12-15)
- Archivos listos en `modificados_35pct/` (vLim = [87.5, 87.5, 87.5, 112, 112, 147] °/s). El repo sigue al 5 % hasta aplicar.
- `python3 aplicar_en_repo.py 35` copia al repo (respaldo en `respaldo_repo/`); `--revertir` vuelve al 5 %; `--estado` muestra el vLim del repo.
- Orden en la sesión con el docente: aplicar → `levantar_vevas.py` → `verificar_c02.py` → probar con `inicio --real` y un ciclo lento antes del automático.
- El GO de hoy (tope 50 %) vence a medianoche; si hace falta otro día, `crear_go.py --reemplazar` con el docente.
