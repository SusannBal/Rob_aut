# Guía de laboratorio · velocidad del brazo y prueba de la interfaz
Preparada el 2026-12-16. **Antes de salir de casa**, o ya en el laboratorio sin conectar nada: `python3 preparar_laboratorio.py` (solo lectura).

## Estado actual (verificado)
- El **repo** tiene el módulo parcheado: techo 50 % de la ficha (`vLim = [125,125,125,160,160,210]`) y velocidad programable `vvPcVel` (defecto 0.1 = 5 %). Pesa 4777 bytes (límite RWS 4800).
- El **controlador** sigue con el módulo anterior (5 %). Hasta instalarlo, el cliente se niega a mover (la huella no coincide): es normal.
- El **GO** es del 2026-12-15 (hay que crear el de hoy) y la **evidencia C02** es del módulo viejo (hay que regenerarla).
- Tests propios: actuador 30, velocidad 6, recuperación 11, interfaz 14, lanzador 14: todo OK. Suite VEVAS: 1 test depende de la huella vieja (se corrige con el paso 2).
- La sintaxis RAPID **no se puede compilar aquí**: la primera carga real es la prueba. Si el controlador la rechaza, ver «Si algo falla».

## Pasos (en este orden; el docente presente, brazo en AUTO, zona despejada, una mano en la seta)
**0. Conectar.** Cable al PC con IP `192.168.125.50/24`. El selector del IRC5 en AUTO. Servidor/lanzador **detenidos** (una sola sesión RWS).

**1. GO de hoy (lo hace el docente).**
```bash
cd /home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio && python3 02_herramientas/crear_go.py --reemplazar
```
Tope de velocidad: **50**.

**2. Instalar el módulo y verificar C02** (mueve cada junta ±5° y mide; el FlexPendant pide «Iniciar»).
```bash
cd /home/huesero/proyecto_cajas_repos/Rob_aut/robotica/04_hito3_4_control_real/02_vevas_studio && python3 02_herramientas/verificar_c02.py
```
Instala el módulo parcheado si cambió y escribe una `evidencia_c02.json` nueva. Debe terminar en **ok**.

**3. Levantar el servidor VEVAS** (solo si quedó detenido; no mueve nada; pide `s` y «Iniciar» en el FlexPendant).
```bash
cd /home/huesero/Descargas/brazo-ubu/proyecto_cajas/11_robot_integracion && python3 levantar_vevas.py
```

**4. Subir la velocidad por pasos** (el robot debe estar quieto y el servidor del PC detenido). Entre un paso y otro, `inicio` y mira que la caja no resbale.
```bash
cd /home/huesero/Descargas/brazo-ubu/proyecto_cajas/11_robot_integracion && python3 fijar_velocidad.py 10 && python3 fijar_velocidad.py --leer
```
Sube 10 → 20 → 35 → 50 solo si todo va bien. No pasa del tope del GO ni de 50 %. `fijar_velocidad.py 5` vuelve al ritmo de antes.

Tiempos mínimos del modelo (el robot real tarda algo más por aceleración):

| Velocidad | Recojo | Dejado enseñada | Dejado directa |
|---|---|---|---|
| 5 % | 10 s | 71 s | 45 s |
| 10 % | 5 s | 36 s | 22 s |
| 20 % | 2.6 s | 18 s | 11 s |
| 35 % | 1.5 s | 10 s | 6.4 s |
| 50 % | 1.0 s | 7.5 s | 4.5 s |

**5. Probar la interfaz** (lanzador → `http://127.0.0.1:9090`):
1. **Prueba en seco** con PLC real y las cámaras reales. Vista de la cámara 1: ArUco 3/3 en su sitio, o «Recalibrar». Ciclo completo con cajas negra, blanca y no segura (esta debe recircular).
2. **Brazo real**, velocidad **20 %**, rutas por defecto (recojo *actual*, dejado *enseñada*). Una caja negra, mirando solo los dos pasos de espera (3 s sobre la caja, 2 s al soltar) y que el movimiento sea continuo.
3. Subir a 35 % y probar la ruta **directa** de dejado (la que no estira J3), siempre a baja velocidad primero y viendo la pose de `cero_alto`.
4. Probar PARAR (también con Esc) en el hover y a mitad del traslado, y «Volver a cero».
5. Con la cámara 2 activa: quitar la caja negra con el brazo yendo a recogerla (debe volver a la pose inicial) y comprobar que el paro de emergencia continúa si la ve.

## Qué mirar
- Que el movimiento no se detenga entre puntos (zonas). Si hay paradas, el módulo del controlador es el viejo o no tomó las zonas.
- Que la caja negra **no resbale** en los giros de J1 (76°) a más velocidad: no hay sensor de agarre.
- Que el PLC no declare falla por tiempo (`T_Robot` debe ser ≥ el recorrido): con el ciclo más corto sobra, pero confirma.
- Los ángulos del visor contra el brazo físico: si algún eje se ve invertido, anota cuál.

## Si algo falla
- **El controlador rechaza el módulo** (error de sintaxis RAPID): volver al 5 %:
```bash
cd /home/huesero/Descargas/brazo-ubu/velocidad_mas_alta/velocidad_programable && python3 aplicar_parche.py --revertir
```
 y repetir los pasos 2 y 3 con el módulo original (la evidencia vieja vuelve a coincidir). Los archivos originales están en `respaldo_repo_original/`.
- **«módulo difiere del archivo revisado»**: el controlador y el repo no coinciden; repite el paso 2.
- **PARAR no responde**: la seta manda siempre.
- **Puerto ocupado**: en el lanzador, botón «Liberar».
- **`fijar_velocidad.py` da error**: casi seguro el controlador aún tiene el módulo viejo (sin `vvPcVel`); repite el paso 2. Si no, pásame el mensaje.
