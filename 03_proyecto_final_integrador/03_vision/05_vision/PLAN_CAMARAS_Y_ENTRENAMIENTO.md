# Plan de 3 cámaras y entrenamiento (propuesta, 2026-12-07)

Posiciones sin confirmar: CW (la posición exacta de lectura) aún no está identificada. Todo se ajusta cuando se confirme.

## Las 3 cámaras
| Cámara | Dónde | Para qué |
|---|---|---|
| A, cenital | Sobre la posición de lectura (extremo de la cinta 2, frente a CW), mirando hacia abajo, a 30-40 cm de la banda, centrada, en un brazo de soporte lateral | Color de la caja, presencia y posición (centro y giro) |
| B, frontal | A la altura de la caja, a un lado de la cinta (el lado contrario al robot y a la ventana), a 25-35 cm, inclinada 10-20° hacia abajo | Segunda opinión del color, caja de pie o inclinada, altura |
| C, seguridad | En la herramienta del brazo, mirando en el eje de la pinza | Detectar una mano cerca de la pinza |

Reglas de montaje: ninguna cámara entre el robot y la caja ni en la trayectoria de CW; todo en soportes fijos que no se muevan entre sesiones; cada cámara en un puerto USB distinto, 640x480 MJPG; luz estable y difusa, sin reflejos de la ventana sobre la caja metálica.

## Entrenamiento por tarea
1. Color (A y B): primero método simple (umbral de brillo + comparación con la banda vacía). Si no alcanza la meta, un clasificador pequeño (por ejemplo MobileNetV2 o ResNet18 afinado) con clases negra, blanca, vacía, dudosa. 100 fotos por clase, por cámara y por sesión; variar luz, posición ±2 cm, giro ±15°, cajas distintas. Dividir entrenamiento/validación/prueba POR SESIÓN. Etiquetar con el nombre de la carpeta o del archivo.
2. Posición (A): sin entrenar. Resta contra la banda vacía + contornos (centro, giro, tamaño) y comprobar que la caja está en la zona esperada.
3. Seguridad (C): NO entrenar desde cero. Usar un detector ya entrenado (manos de MediaPipe o YOLO pequeño) y, si falla, afinarlo con fotos propias: mano desnuda y con guante, manga, brazo, la pinza abierta/cerrada, cajas en la escena, distintas luces, mano parcialmente visible. Medir cuántas manos NO detecta (esos son los errores peligrosos): meta de aciertos >= 99 % en el conjunto de prueba y cualquier fallo de la cámara (sin imagen, tapada, oscura) = parada.

## Regla de errores
- Color: el error caro es negro leído como blanco; ante la duda, NO_SEGURO (recircula).
- Seguridad: el error caro es no ver una mano; una falsa alarma solo detiene.

## Sobre la cámara de seguridad en la herramienta
A favor: ve justo la zona de pinza y de agarre, donde puede haber una mano cerca de las garras.
En contra:
- Se mueve con el brazo y el fondo cambia: no sirve la resta de fondo, hay que usar un detector aprendido.
- La pinza o la caja pueden taparle la vista; hay desenfoque por movimiento; el cable USB sufre en el brazo.
- Ve hacia donde apunta: no ve a una persona que se acerca por un costado o por detrás.
- La cámara puede tardar 100-300 ms en detectar y la parada por RWS no es instantánea y no es de seguridad certificada.
- El brazo hoy no está sincronizado ni se mueve: se puede probar con el brazo quieto.
Conclusión: sirve como capa EXTRA de aviso ("mano cerca de la pinza": detener cintas y cilindros, avisar al robot que se detenga). NO sustituye la parada de emergencia ni un sistema de seguridad certificado.
Alternativa si hay que elegir una sola cámara para seguridad: una fija con vista abierta sobre toda la zona del robot detecta a la persona antes de que llegue. Valorar cambiar C o usar B (frontal, ángulo abierto) para eso, y dejar la del brazo como complemento.
Pruebas de seguridad: con maniquí, espuma o mano en foto, nunca con una extremidad real cerca de un brazo en movimiento; con motores apagados.

## Orden de trabajo
1. Confirmar CW y montar A (cenital) en un soporte fijo. Completar las fotos negra/blanca/vacía/dudosa.
2. Ajustar el método simple; medir aciertos con el conjunto de prueba.
3. Script de captura dual (A y B a la vez); montar B y repetir.
4. Fusión A+B (si discrepan: NO_SEGURO) y conexión al puente PC-PLC.
5. Cámara C: primero detector de manos con el brazo quieto; luego decidir si va en la herramienta o fija.

## Nuevo dato (2026-12-07): las cajas llevan aluminio para los sensores
Las cajas van forradas con aluminio para que los sensores las detecten. SIN CONFIRMAR: ¿cubre la caja entera o solo la cara/banda que mira a los sensores? ¿Qué parte queda visible con su color negro o blanco?
Consecuencias para la visión:
- Si el aluminio tapa toda la caja, el color NO se ve: no se puede clasificar por imagen. Hay que dejar una zona visible con el color (la tapa o una cara hacia la cámara) o poner una marca de color.
- El aluminio refleja como espejo: brillos fuertes, arrugas y reflejo de la cámara y de las lámparas. El brillo medio deja de servir.
- Las clases de entrenamiento deben incluir cajas CON su forro: fotos con el forro puesto, nunca sin él.
Cómo reducirlo:
- Forrar solo las caras laterales y la base hacia los sensores, dejando la tapa y la cara hacia las cámaras con su color real; usar cinta de aluminio mate en vez de papel arrugado, bien tensa y sin arrugas.
- Luz difusa y desde un lado, sin lámpara de frente; evitar que la cámara se vea reflejada. Si se puede, filtro polarizador en la cámara.
- Medir el color solo en la zona visible (ROI) y descartar los píxeles saturados (brillos).
Riesgo en sensores: un sensor fotoeléctrico con reflector puede confundir el aluminio con su reflector y no detectar la caja. Probar cada sensor (P1..P6) con la caja forrada y con las dos orientaciones, con el docente.

## Recomendación sobre el forro (2026-12-07): NO toda la caja
Forrar solo una FAJA de cinta de aluminio mate alrededor de las 4 caras laterales, a la altura de los sensores; la tapa y el resto de las caras quedan con su color (negro/blanco) para las cámaras.
- Por qué: los sensores solo necesitan la superficie reflectante/metálica a su altura y mirando hacia ellos; la visión necesita ver el color desde arriba (cámara A) y de frente (cámara B).
- La faja en las 4 caras evita depender de la orientación en que el operador coloca la caja.
- Medir la altura de cada sensor P1..P6 sobre la banda y dar a la faja ese alto + 1 cm de margen por lado. Si las alturas difieren mucho, ensanchar la faja.
- Probar primero con la faja y los 6 sensores (con el docente, con tensión). Si alguno no detecta, ensanchar la faja o cubrir esa cara completa; no empezar forrando toda la caja.
- Cinta de aluminio mate, tensa y sin arrugas; fotos de entrenamiento SIEMPRE con la faja puesta.

## 2026-12-14: cámara PS3 Eye (Sony PlayStation Eye, USB 1415:2000)
- Linux la soporta con el módulo del kernel gspca_ov534: no hay que instalar drivers. Aparece como /dev/video0.
- Entrega YUYV sin comprimir (sin MJPG): ancho de banda alto; dos cámaras en el mismo controlador USB pueden saturarlo (usar controladores distintos, 320x240 o menos fps). La lente se enfoca a mano.
- OpenCV NO controla bien su exposición (el brillo no cambia con CAP_PROP_EXPOSURE). Se usa camara_ctl.py (ioctl V4L2 directo, sin v4l-utils): `python3 camara_ctl.py --lista` y `python3 camara_ctl.py --fijar --exposicion 120 --ganancia 20` (apaga auto-ganancia, auto-blancos y deja exposición manual).
- Medido con controles fijos a 640x480: ~17,6 fps y brillo estable (variación ~1 sobre 255 en 60 cuadros). Con controles automáticos el brillo y los fps varían.
- Primera foto (capturas/ps3eye_prueba.jpg): ve la cinta, un bloque verde, una caja de cartón y dos marcadores ArUco pegados a la mesa.
- La webcam Microdia 0c45:636b anterior no estaba conectada en esta prueba.
