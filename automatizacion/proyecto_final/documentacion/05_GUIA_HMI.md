# 05 · Guía para una HMI bonita, funcional y llamativa (KTP400 Basic)

Objetivo: que se lea de un vistazo, se vea moderna y no falle. Panel: **KTP400 Basic, 480×272 px, táctil, 4 teclas de función**. Base de trabajo: `hmi/sinoptico_maqueta.svg` y `hmi/README.md`.

> Un Basic Panel tiene **menos funciones y colores** que un Comfort. Antes de diseñar algo especial, confirma en TIA qué objetos ofrece la caja de herramientas para ese dispositivo.

## 1. Pantallas

| N.º | Pantalla | Qué lleva |
| --- | --- | --- |
| 0 | **Plantilla** (barra fija) | Cabecera con título y reloj; barra inferior con 4 iconos de navegación y una luz de alarma |
| 1 | **Inicio / Sinóptico** | La mesa vista desde arriba: cintas, sensores, cilindros, caja, robot, etapa y modo |
| 2 | **Control** | Marcha, Modo cíclico, Reconocer; contadores (negras, blancas, recirculaciones); última lectura |
| 3 | **Alarmas** | Emergencia, comunicación, vigilancia, con botón Reconocer |
| 4 | **Ajustes** | Los 9 tiempos de `DB_Ajustes` en campos de entrada |

Navega con la barra inferior (iconos, no texto) para ahorrar espacio, como recomienda la plantilla de Siemens.

## 2. Estilo visual

- **Tema oscuro** (fondo gris azulado muy oscuro `#1E2530`): resalta los colores de estado, cansa menos y se ve «industrial moderno».
- **Paleta corta** (el panel convierte los colores al RGB más cercano, así que evita degradados finos):
  - Fondo `#1E2530`, paneles `#2B3544`, texto `#F2F5F9`.
  - Estado: marcha/OK verde `#2ECC71`, detenido gris `#7A8594`, advertencia ámbar `#F5A623`, falla/emergencia rojo `#E74C3C`, información azul `#3FA9F5`.
  - Cajas: negra `#111`, blanca `#FFF` con borde claro.
- **Tipografía**: una sola familia (Tahoma o Segoe UI según lo que ofrezca TIA), títulos 14 a 16 px, texto 10 a 12 px, valores importantes 16 px en negrita.
- **Botones táctiles**: mínimo 60×40 px, bordes redondeados, separación mínima de 8 px. Marcha en verde, Reconocer en ámbar, Cíclico como interruptor con luz.
- **Un solo mensaje fuerte a la vez**: el rojo parpadeante se reserva para emergencia/falla.

## 3. Animaciones (lo que hace que «llame la atención»)

| Elemento | Variable | Efecto |
| --- | --- | --- |
| Cintas MA, MB, MC | `Q0.0`, `Q0.1`, `Q0.2` | Verde con flechas en marcha, gris detenido (dos imágenes alternadas) |
| Sensores P1 a P6 | `I0.0` a `I0.5` | Círculo gris, se ilumina en verde al detectar |
| Cilindros CW, CZ, CX | `Q0.3`, `Q0.4`, `Q0.5` | Vástago extendido o recogido según la **orden** (no hay finales de carrera: no lo presentes como posición medida) |
| Caja | `Etapa` | Posiciones fijas por etapa (10/11 en MB, 31 en CW, 60 en cinta 3, etc.) |
| Robot ABB | `RB_Listo`, `RB_FueraDeZona` | Verde si está listo, ámbar si está en zona |
| Etapa actual | `DB_Secuencia.Etapa` | Campo de texto con lista de textos («Reposo», «Leyendo color», «Ruta blanca»…) |
| Alarma activa | `AlarmaActiva` | Barra roja intermitente en la cabecera |
| Modo | `HMI_Ciclico` | Insignia «NORMAL» / «CÍCLICO» |

Reglas de tus guías: la HMI **solo escribe** en sus propios bits (`HMI_Marcha`, `HMI_Ciclico`, `HMI_Reconocer`, `HMI_ParoSim`). Marcha y Reconocer: *Press → SetBit*, *Release → ResetBit*, para que el PLC vea un flanco limpio.

## 4. Paso a paso en TIA Portal

1. Agregar dispositivo **HMI → SIMATIC Basic Panel → 4" Display → KTP400 Basic PN** y vincularlo al PLC_1 en *Dispositivos y redes* (conexión HMI).
2. En el asistente, quitar lo que no uses y poner un fondo oscuro.
3. En **Variables HMI**, crear las variables con conexión al PLC y ciclo de adquisición de 500 ms a 1 s para las que animan (no 100 ms para todo).
4. **Plantilla**: cabecera y barra de navegación (botones con icono → *Activate screen*).
5. Crear las pantallas de la tabla 1; en el sinóptico, importar las imágenes y dar **Animación de apariencia** (tipo rango) o *Visibilidad* a cada una.
6. **Lista de textos** para la etapa y **lista de gráficos** para estados de dos o más imágenes.
7. **Alarmas**: crear alarmas discretas con las variables de `DB_Alarmas` (`AlarmaEmergencia`, `AlarmaComunicacion`, `AlarmaVigilancia`), y una vista de alarmas en la pantalla 3.
8. **Ajustes**: campos E/S con límites para los tiempos (formato `T#`), protegidos si el docente lo permite.
9. Compilar, cargar al simulador (**WinCC Runtime Simulation** con PLCSIM) y probar todos los botones y animaciones antes del panel real.

## 5. Dónde conseguir imágenes y recursos

Guarda todo en `hmi/recursos/` con el nombre de la fuente y la licencia. Exporta a **PNG con fondo transparente** al tamaño final (ej.: sensor 24×24, cinta 120×30), porque en un Basic Panel conviene usar imágenes ya dimensionadas.

| Recurso | Para qué | Enlace |
| --- | --- | --- |
| Siemens HMI Template Suite (ID 91174767) | Plantillas y guía de estilo (botones, iconos, navegación) para WinCC Basic/Comfort | https://cache.industry.siemens.com/dl/files/767/91174767/att_1077830/v2/91174767_HMITemplateSuite_DOC_V4_en.pdf |
| Siemens Basic Panels, manual de operación | Funciones y límites del KTP400 Basic | https://cache.industry.siemens.com/dl/files/678/31032678/att_25338/v1/hmi_basic_panels_operating_instructions_en-US_en-US.pdf |
| Siemens SCE: «Visualización con WinCC Basic KTP700 y S7-1200» | Tutorial paso a paso con capturas, aplicable al KTP400 | https://www.automation.siemens.com/sce-static/learning-training-documents/tia-portal/visualization-s7-1200/sce-041-101-wincc-basic-ktp700-s7-1200-r1709-en.pdf |
| SVG Repo, colección Industry | Iconos SVG de cinta, robot industrial, válvula | https://www.svgrepo.com/collection/industry-icon-collection/ |
| Icons8, set Industrial | Iconos de sensores, robots (revisa licencia y formato) | https://icons8.com/icon/set/industrial/small |
| Open Automation Software: manufacturing symbols | Más de 600 imágenes de cintas y símbolos HMI (pide formulario) | https://openautomationsoftware.com/downloads/manufacturing-symbols/ |
| Freesvg.org, etiqueta industry | Vectores libres de cinta transportadora | https://freesvg.org/tag/industry |
| Flaticon | Iconos de botones y navegación (la versión gratuita pide atribución) | https://www.flaticon.com |

Antes de usar cualquier imagen en el informe o la entrega, **revisa su licencia** (atribución, uso académico). Los símbolos de Siemens (biblioteca de TIA, *Bibliotecas → Globales → Button and Switches / Graphics*) están dentro del propio TIA y no tienen ese problema.

## 6. Cómo dibujar tu propia versión (opcional, más personal)
- Edita `hmi/sinoptico_maqueta.svg` en **Inkscape** (gratis) o Figma; exporta cada pieza (cinta, sensor, caja, cilindro) como PNG.
- Haz dos versiones de cada pieza (activa e inactiva) para la animación por lista de gráficos.
- Mockup rápido antes de TIA: dibuja las 5 pantallas a 480×272 px en Figma/Canva y valida con el docente.

## 7. Lista de verificación antes de entregar
- [ ] Todo se lee a 40 cm de distancia.
- [ ] Ningún botón queda a menos de 8 px de otro.
- [ ] Rojo solo para emergencia y falla.
- [ ] Las animaciones cambian con las variables reales (probado en la simulación).
- [ ] Reconocer y Marcha generan flancos limpios.
- [ ] Los textos de alarma coinciden con el enunciado («Falla de comunicación con robot», «Tiempo de vigilancia excedido», «Emergencia»).
- [ ] Se probó en el KTP400 real.
