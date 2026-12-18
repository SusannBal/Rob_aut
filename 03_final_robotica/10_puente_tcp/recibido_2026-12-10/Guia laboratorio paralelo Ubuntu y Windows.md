# Guía de laboratorio en paralelo: Ubuntu + Windows (enlace TCP PLC - laptop)

Dos computadoras trabajando a la vez:
- **WIN** = la compu con Windows y TIA Portal (programa del PLC).
- **UBU** = la laptop Ubuntu (puente, `servidor_pc.py`).

Datos de red del proyecto: PLC `192.168.125.30`, robot IRC5 `192.168.125.1`, laptop Ubuntu `192.168.125.50`, compu Windows `192.168.125.60`, máscara `255.255.255.0`, sin puerta de enlace, puerto TCP `2000`. No usar `.1`, `.30` ni `.50` en otra compu.

**Regla de oro:** descargar al PLC real solo con el docente presente y la mesa despejada (sin cajas ni manos, aire controlado, cintas libres). Antes de descargar, backup. Si algo no cuadra, parar y avisar.

---

## Fase 0 · Antes de tocar nada (los dos, 5 min)

| WIN | UBU |
|---|---|
| Cable de red de la compu al switch o al PLC (mismo switch que la laptop). | Cable de red al mismo switch. |
| Poner IP fija en la tarjeta de red: `192.168.125.60`, máscara `255.255.255.0`, sin puerta de enlace. En cmd como administrador: `netsh interface ip set address name="Ethernet" static 192.168.125.60 255.255.255.0` (cambia "Ethernet" por el nombre de tu adaptador). | Comprobar IP: `ip -4 addr` (debe salir `192.168.125.50/24`). Si no, ponerla. |
| `ping 192.168.125.30` (el PLC debe responder). | `ping -c 3 192.168.125.30` (PLC) y `ping -c 3 192.168.125.60` (la compu Windows). |

Si algún ping falla, **no seguir**: revisar cables, switch y IP/máscara.

## Fase 1 · Preparar mientras la mesa se despeja (en paralelo)

| WIN | UBU |
|---|---|
| Abrir `Clasificacion_Cajas_TCP` en TIA. Verificar que compile (0 errores). | Abrir la carpeta con `servidor_pc.py`. |
| **Cablear y revisar entradas:** ver qué pulsador entra en `%I0.6` (I7_Marcha) y cuál en `%I0.7` (I8_Emergencia). Los comentarios están cruzados: corregir el comentario o avisar si el cableado está al revés. | Abrir el puerto para el PLC: `sudo ufw allow from 192.168.125.30 to any port 2000 proto tcp` y `sudo ufw status`. |
| Revisar `FC_Enlace_PC`: IP del servidor = `192.168.125.50`, puerto `2000`, y que se llama en OB1. | Arrancar el servidor en un terminal visible: `python3 servidor_pc.py --host 192.168.125.50 --puerto 2000 --resultado blanco` (debe decir "Escuchando en 192.168.125.50:2000"). Debe quedar escuchando sin error. |
| Preparar una tabla de observación (Watch table) con el estado de la conexión TCP y las variables del enlace. | Confirmar que escucha: en otro terminal, `ss -ltnp | grep 2000` (debe salir `LISTEN` en 2000). |

## Fase 2 · Pausa de seguridad y backup (WIN, con el docente)

1. Mesa despejada: sin cajas, sin manos, aire controlado, cintas libres.
2. Avisar al docente y esperar su visto bueno.
3. En TIA: **Go online** con el PLC real (`192.168.125.30`).
4. **Backup:** *Upload device as new station (hardware and software)* y luego *Project > Archive* del proyecto actual.
5. Comprobar que el archivo del backup existe y copiarlo a un lugar seguro (USB o nube).

UBU: mientras tanto, dejar el servidor corriendo y no hacer nada más.

## Fase 3 · Descarga al PLC (WIN, con el docente presente)

1. Con el PLC en **STOP** (o confirmando que la mesa está libre antes de pasar a RUN).
2. Descargar *Hardware and software (only changes)*. Revisar que el cuadro de descarga no avise nada raro.
3. **No pulsar "Start all" todavía.** Con "Start all" después de la descarga la mesa puede arrancar sola.
4. Confirmar de nuevo con el docente que la mesa sigue despejada.
5. Pasar el PLC a RUN.

## Fase 4 · Probar el enlace TCP (los dos a la vez)

| WIN | UBU |
|---|---|
| Online con el PLC: abrir la watch table (estado de conexión, estado del bloque `FC_Enlace_PC`). | Mirar el terminal del servidor: debe aparecer la conexión entrante desde `192.168.125.30`. |
| Anotar si la conexión pasa a "establecida" y si los datos llegan. | Anotar lo que imprime el servidor (mensajes recibidos, errores). |
| Si falla: leer el código de error (ID/STATUS) del bloque de comunicación y mandármelo. | Si falla: `sudo ufw status`, `ss -ltnp | grep 2000`, y `sudo tcpdump -i any port 2000` para ver si llegan paquetes del PLC. |

Pruebas en orden, **con las cintas paradas**:
1. Solo conexión (sin enviar órdenes).
2. Un mensaje de prueba del PLC al servidor.
3. Un mensaje del servidor al PLC.
4. Recién después, la lógica de la HMI (Marcha, Pausa, Emergencia, Reconocer).

Si no conecta, pasos de diagnóstico rápido:
- ¿El ping al PLC y a la laptop responde desde ambos lados?
- ¿El servidor está escuchando en `192.168.125.50:2000` (no en otra IP)?
- ¿El firewall deja pasar el puerto 2000 desde `192.168.125.30`?
- ¿La IP y el puerto en `FC_Enlace_PC` coinciden con las del servidor?

## Fase 5 · Probar la lógica con el PLC real (WIN, con el docente)

Solo si el enlace ya quedó estable:
1. Dejar cajas fuera de la mesa. Probar **Marcha** y **Pausa** con las cintas libres.
2. Probar **Emergencia**: debe detener todo. Para salir de la emergencia, **Reconocer** y luego **Marcha**. Anotar si se queda enclavada (en PLCSIM se quedó en la etapa 98).
3. Probar sensores P1 a P6 pasando la mano o una caja por delante, uno por uno, con las cintas paradas.
4. Probar cilindros CW, CX y CZ de a uno, con aire controlado y sin manos cerca.
5. Último: una caja blanca y una negra a baja velocidad, con alguien listo para pulsar la emergencia.

## Fase 6 · Cierre

- WIN: guardar el proyecto y anotar qué descargaste (fecha y hora).
- UBU: guardar el log del servidor (`servidor_pc.py ... | tee log_prueba.txt` la próxima vez, o copiar lo que salió).
- Sacar fotos y capturas de lo que funcionó y de los errores: sirven para el informe.
- Pendiente con el docente: confirmar que el enlace TCP es válido, porque el IRC5 no tiene PROFINET (verificar en el FlexPendant).

## Qué mandarme si algo falla

- Captura de la watch table con el estado de la conexión.
- El código de error del bloque de comunicación.
- Lo que imprimió el servidor en Ubuntu.
- Resultado de `ip -4 addr`, `ss -ltnp | grep 2000` y `sudo ufw status`.
