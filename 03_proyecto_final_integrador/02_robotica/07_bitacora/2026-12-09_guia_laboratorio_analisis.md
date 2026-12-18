# Análisis de la guía de laboratorio 04 (recibida 2026-12-09)

Copia de la guía: 07_bitacora/guia_laboratorio_04_recibida_2026-12-09.md (origen: Descargas/04_PRUEBAS_PENDIENTES_LABORATORIO.md).

## Qué aporta (hallazgos de una visita anterior, según la guía)
- Entradas: sensores P1..P6 = %I0.0..%I0.5 (ok); marcha = %I0.6 y seta = %I0.7 (al revés que el enunciado).
- Salidas: %Q0.3 hace la función de CX (cinta 1 -> 2) y %Q0.5 la de CW (cinta 2 -> 3): el programa los tiene al revés. Dudas en %Q0.1 / %Q0.2 (MB/MC).
- Fallas de hardware: cinta 3 vibra sin arrancar (parece faltar una fase) y cinta 2 avanza a saltos.
- Falta el bloque de comunicación TCP (TCON/TSEND/TRCV): sin él no se prueban P07 (robot no responde) ni P09 (pérdida de Ethernet).
- Plan del otro equipo: Windows + TIA V20, proyecto Clasificacion_Cajas, KTP400 Basic, PC Ubuntu con ROS para el robot.

## Conflictos con lo que verificamos nosotros (resolver antes del laboratorio)
1. IP del PLC: la guía dice 192.168.125.30; nosotros medimos 192.168.1.33 (LLDP + ping, 2026-12-03). Además 192.168.125.x es la subred del puerto SERVICE del robot (192.168.125.1): dos interfaces del mismo PC en la misma /24 dan conflictos de ruta.
2. Válvulas: la guía fuerza UNA salida por cilindro y mide "extender y retraer" (comportamiento monoestable). El grupo dijo "biestables". Prueba que lo resuelve: forzar %Q0.x y luego Stop forcing; si el cilindro retrocede solo, es monoestable (o la válvula tiene una bobina cableada con resorte); si se queda extendido, es biestable con una sola bobina conectada y no se puede retraer.
3. Descarga al PLC: la guía admite que no hay respaldo del programa anterior y que sobrescribe. Antes de cualquier Download: Upload del dispositivo a un proyecto nuevo (respaldo) y permiso del docente. Pasar a RUN con salidas puede mover la mesa.
4. Comunicación con el robot: la guía propone TCP (TCON/TSEND/TRCV) entre el PLC y el PC; nuestra idea era Snap7/PUT-GET. TCP no necesita PUT/GET y deja el handshake dentro del PLC. Pregunta abierta en la guía: qué bloque, puerto y rol (cliente/servidor).

## Efecto en visión y gemelo
- Cinta 2 a saltos: afecta el posicionamiento, el desenfoque por movimiento y las medidas de velocidad.
- Cinta 3 vibrando: puede no mover la caja en la rama B/C.
- CW/CX cruzados: actualizar en el gemelo y en el SCL de Rob_aut (cambiar direcciones, no nombres).

## Hecho el 2026-12-09
- 10_puente_tcp/: protocolo TCP de 4 bytes, lado PC (servidor_pc.py), PLC simulado y 10 pruebas automáticas (OK x3). Cubre P02, P03, P04, P05, P07, P09, P10, P11, P12 en simulación.
- FB_Comm_PC_borrador.scl: borrador del bloque del PLC, SIN COMPILAR (partes de TSEND/TRCV comentadas).
- 03_plc_tia/mapa_es_segun_guia.md: mapa E/S con los cambios propuestos.
- Pendiente de laboratorio (Fases A a E de la guía): requiere docente, Windows con TIA y la mesa.

## Red medida el 2026-12-09 (cambió respecto al 2026-12-03)
- eno2 con 192.168.1.50/24 NO veía al PLC (192.168.1.33 ya no responde). Se añadió una segunda dirección al perfil plc-eno2: 192.168.125.50/24. Resultado: PLC en 192.168.125.30 (IP de la guía) y robot IRC5 en 192.168.125.1, ambos por eno2 (misma red, mismo switch). El adaptador USB ya no hace falta para llegar al robot.
- Snap7 al PLC (192.168.125.30): conecta, CPU en RUN, lectura de E/S sigue fallando (PUT/GET desactivado probable).
- Robot (RWS, solo lectura): ahora en modo AUTO, controlador motoroff, RAPID stopped; Juntas sigue dando HTTP 400. Alguien cambió el selector desde el 2026-12-03. No se envió ninguna orden.
- Enlace TCP PC<->PLC simulado probado sobre 192.168.125.50:2000 (lectura blanca OK) y 10/10 pruebas.
- Recursos de la laptop: i7-10750H (12 hilos, virtualización OK), 15 GB RAM, 809 GB libres, qemu instalado; sin VirtualBox/VMware. TIA Portal solo corre en Windows (otra PC o una máquina virtual).
