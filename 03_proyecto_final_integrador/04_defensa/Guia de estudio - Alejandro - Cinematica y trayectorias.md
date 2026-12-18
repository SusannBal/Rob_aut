# Guía de estudio · Robótica: cinemática, singularidades, trayectorias y herramienta

**PFI IMT-342 Robótica · UCB Tarija · Alejandro Bejarano Romero · diapositivas 7 a 12**

La guía va de lo más básico a lo más específico. Cada capítulo explica el concepto, el teorema o resultado que lo sostiene y, en **En nuestro proyecto**, cómo lo usamos, con los números reales del 16 de diciembre. Al final hay un guion, preguntas probables del docente y una tabla de cifras.

| Diapositiva | Capítulos que la sostienen |
|---|---|
| 7 · Denavit–Hartenberg | 1, 2, 3 |
| 8 · Cinemática inversa | 4, 5 |
| 9 · Jacobiano y singularidades | 6 |
| 10 · Espacio articular y tiempo | 7 |
| 11 · Rutas de dejado | 8 |
| 12 · Pinza neumática | 9 |

---

## Parte I · Fundamentos

### 1. Rotaciones y transformaciones homogéneas

Una **matriz de rotación** $R\in\mathbb R^{3\times3}$ describe la orientación de un sistema de coordenadas respecto de otro. Sus columnas son los ejes del sistema girado.

> **Propiedades del grupo SO(3)**
> - $R^\top R = I$, es decir, $R^{-1}=R^\top$ (invertirla no cuesta nada).
> - $\det R = +1$.
> - La composición de rotaciones es un producto, que **no es conmutativo**: girar en x y luego en z no es lo mismo que en el orden inverso.

Rotaciones elementales:
$$R_z(\theta)=\begin{bmatrix}\cos\theta&-\sin\theta&0\\\sin\theta&\cos\theta&0\\0&0&1\end{bmatrix},\qquad
R_x(\alpha)=\begin{bmatrix}1&0&0\\0&\cos\alpha&-\sin\alpha\\0&\sin\alpha&\cos\alpha\end{bmatrix}.$$

Una **transformación homogénea** junta rotación y traslación en una matriz de 4×4:
$$T=\begin{bmatrix}R&\mathbf p\\\mathbf 0^\top&1\end{bmatrix},\qquad T^{-1}=\begin{bmatrix}R^\top&-R^\top\mathbf p\\\mathbf 0^\top&1\end{bmatrix}.$$
Encadenar sistemas es multiplicar: ${}^0T_2={}^0T_1\,{}^1T_2$.

### 2. Convención de Denavit–Hartenberg

D-H describe cada eslabón con **cuatro parámetros**, en vez de seis, eligiendo los ejes de forma que dos grados de libertad desaparecen:

| Parámetro | Qué mide |
|---|---|
| $\theta_i$ | giro alrededor de $z_{i-1}$ (la variable articular, si la junta es rotativa) |
| $d_i$ | desplazamiento a lo largo de $z_{i-1}$ |
| $a_i$ | longitud a lo largo de $x_i$ (distancia entre ejes $z$) |
| $\alpha_i$ | giro alrededor de $x_i$ (torsión entre ejes $z$) |

$$A_i=R_z(\theta_i)\,T_z(d_i)\,T_x(a_i)\,R_x(\alpha_i)=
\begin{bmatrix}
\cos\theta_i&-\sin\theta_i\cos\alpha_i&\sin\theta_i\sin\alpha_i&a_i\cos\theta_i\\
\sin\theta_i&\cos\theta_i\cos\alpha_i&-\cos\theta_i\sin\alpha_i&a_i\sin\theta_i\\
0&\sin\alpha_i&\cos\alpha_i&d_i\\
0&0&0&1
\end{bmatrix}$$

> **En nuestro proyecto: ABB IRB 120-3/0.6, IRC5 Compact, RobotWare 6.12**
>
> | i | aᵢ [m] | αᵢ | dᵢ [m] | θᵢ |
> |---|---|---|---|---|
> | 1 | 0 | −π/2 | 0,290 | q₁ |
> | 2 | 0,270 | 0 | 0 | q₂ − π/2 |
> | 3 | 0,070 | −π/2 | 0 | q₃ |
> | 4 | 0 | +π/2 | 0,302 | q₄ |
> | 5 | 0 | −π/2 | 0 | q₅ |
> | 6 | 0 | 0 | 0,072 | q₆ |
>
> El −π/2 en la junta 2 hace que el cero del modelo coincida con el cero del robot (brazo vertical).

### 3. Cinemática directa y espacio de trabajo

La **cinemática directa** responde a la pregunta: dadas las juntas $\mathbf q$, ¿dónde está la brida?
$${}^0T_6(\mathbf q)=A_1A_2A_3A_4A_5A_6.$$
Siempre tiene **una sola solución** y se calcula directamente.

El **espacio de trabajo** es el conjunto de posiciones alcanzables. En el borde del espacio de trabajo el brazo está estirado, y ahí aparecen singularidades (capítulo 6).

> **Ficha del IRB 120**
> - Alcance de 580 mm, carga de 3 kg, repetibilidad de 0,01 mm.
> - Rangos: J1 ±165°, J2 ±110°, J3 +70°/−110°, J4 ±160°, J5 ±120°, J6 ±400°.
> - Velocidades máximas: 250, 250, 250, 320, 320, 420 °/s.

### 4. Cinemática inversa y el teorema de Pieper

La **cinemática inversa** responde a la pregunta inversa: dada una pose deseada $T_d$, ¿qué juntas la producen? Es mucho más difícil que la directa: puede no tener solución (fuera de alcance), tener varias o infinitas (en una singularidad).

> **Teorema (Pieper, 1968).** Un manipulador de 6 grados de libertad con juntas rotativas tiene **solución analítica cerrada** si tres ejes consecutivos se cortan en un punto, o son paralelos.

En el IRB 120, $a_4=a_5=a_6=0$: los ejes 4, 5 y 6 se cortan en el **centro de la muñeca**. Es una **muñeca esférica**, y eso permite **desacoplar** el problema:

1. **Posición (q₁, q₂, q₃).** El centro de muñeca no depende de q₄–q₆:
   $$\mathbf p_w=\mathbf p-d_6\,R\,\hat{\mathbf z}.$$
   - $q_1=\operatorname{atan2}(y_w,x_w)$, o esa misma más 180°: rama de hombro.
   - En el plano del brazo, el codo forma un triángulo con lados $a_2=0{,}270$ m y $\ell_3=\sqrt{a_3^2+d_4^2}=\sqrt{0{,}07^2+0{,}302^2}=0{,}310$ m. Por el **teorema del coseno**:
   $$\cos\phi=\frac{r^2-a_2^2-\ell_3^2}{2a_2\ell_3},$$
   con $r$ la distancia del hombro al centro de muñeca. Codo arriba o abajo da 2 ramas más. El desfase fijo del codo es $\operatorname{atan2}(0{,}07;\,0{,}302)\approx13{,}05°$.
2. **Orientación (q₄, q₅, q₆).** Con q₁–q₃ conocidas:
   $$R_{36}=R_{03}^\top R_d,$$
   que se resuelve como ángulos de Euler. La muñeca "girada" (q₅ y −q₅) da 2 ramas.

**Total: 2 × 2 × 2 = 8 soluciones.** Se elige la rama más cercana a la configuración actual y dentro de los límites.

> **En nuestro proyecto**
> - El solucionador de Pieper es el del Hito 2.
> - Las poses reales del ciclo de las 16:28 (aproximación y fondo de la bajada) se pasaron por Pieper. La rama más cercana coincide con lo que ejecutó el robot con una diferencia de **9,9·10⁻¹⁴°** y un error de posición de **1,2·10⁻¹³ mm**. La bajada real **es** una rama de Pieper.

### 5. Métodos numéricos: Newton y Levenberg–Marquardt

Para la bajada vertical se quiso resolver directamente "bajar 50 mm sin cambiar la orientación" como un problema de minimización:
$$\mathbf q^*=\arg\min_{\mathbf q}\left\|\begin{bmatrix}\mathbf p_d-\mathbf p(\mathbf q)\\ \log(R_dR(\mathbf q)^\top)^\vee\end{bmatrix}\right\|.$$
El segundo término es el **error de orientación**: el vector de giro (eje por ángulo) que lleva de la orientación actual a la deseada.

**Newton–Raphson:**
$$\Delta\mathbf q=J^{-1}\mathbf e\quad(\text{o } J^+\mathbf e).$$
Converge muy rápido cerca de la solución, pero si $J$ está casi singular, $J^{-1}$ es enorme y los pasos explotan.

**Levenberg–Marquardt (mínimos cuadrados amortiguados):**
$$\Delta\mathbf q=(J^\top J+\lambda I)^{-1}J^\top\mathbf e.$$
- $\lambda$ pequeño: se comporta como Gauss–Newton (rápido).
- $\lambda$ grande: se comporta como descenso por gradiente con pasos cortos (seguro).
- El término $\lambda I$ mantiene la matriz invertible **aunque $J$ sea singular**.

> **En nuestro proyecto**
> - **16-dic, 15:27, al 20 %:** caja en $u=(300,238)$, a 21 mm de la referencia. El Newton sin amortiguar divergió hasta **q₂ = 15 404°**.
> - El plan se **rechazó por límites antes de enviarse**: el robot no se movió.
> - Se cambió a LM con paso máximo por iteración y verificación final $\|\mathbf e_p\|<10^{-5}$ m.
> - Se agregó la prueba de viabilidad: si no hay solución, la respuesta es NO SEGURO.

### 6. Jacobiano y singularidades

El **Jacobiano** relaciona las velocidades articulares con la velocidad de la herramienta:
$$\begin{bmatrix}\mathbf v\\\boldsymbol\omega\end{bmatrix}=J(\mathbf q)\,\dot{\mathbf q},\qquad J\in\mathbb R^{6\times6}.$$

Para una junta rotativa $i$, la columna del **Jacobiano geométrico** es
$$J_i=\begin{bmatrix}\mathbf z_{i-1}\times(\mathbf p_e-\mathbf p_{i-1})\\ \mathbf z_{i-1}\end{bmatrix},$$
con $\mathbf z_{i-1}$ el eje de la junta y $\mathbf p_{i-1}$ un punto sobre él.

**Verificación por diferencias finitas.** Se mueve cada junta un $\varepsilon$ pequeño, se mide cuánto se mueve la herramienta con la cinemática directa y se compara con la columna analítica.

**Singularidad.** Es una configuración donde $J$ **pierde rango**: hay direcciones en las que la herramienta no puede moverse, y para moverse cerca de ellas hacen falta velocidades articulares enormes, porque
$$\dot{\mathbf q}=J^{-1}\mathbf v.$$

> **Teorema (SVD y valores singulares).** $J=U\Sigma V^\top$, con $\sigma_1\ge\dots\ge\sigma_6\ge0$.
> - $J$ es singular si y solo si $\sigma_{\min}=0$.
> - El mayor factor de amplificación de velocidad es $\|J^{-1}\|_2=1/\sigma_{\min}$: **las velocidades articulares crecen como $1/\sigma_{\min}$**.
> - El **número de condición** $\kappa=\sigma_{\max}/\sigma_{\min}$ mide qué tan desigual es la respuesta según la dirección.

**Jacobiano escalado.** Las filas lineales (m/s) y angulares (rad/s) tienen unidades distintas, así que $\sigma_{\min}$ depende de las unidades. Se escala con una longitud característica $L$:
$$J_s=\operatorname{diag}(I_3/L,\;I_3)\,J,\qquad L=0{,}3\ \text{m}.$$

**Tipos de singularidad en un brazo como el IRB 120:**

| Tipo | Cuándo ocurre | Indicador |
|---|---|---|
| De muñeca | q₅ = 0: ejes 4 y 6 alineados | $\lvert\sin q_5\rvert$ → 0 |
| De codo | brazo totalmente estirado o plegado | $\lvert\sin\delta\rvert$ → 0 |
| De hombro | centro de muñeca sobre el eje 1 | — |

> **En nuestro proyecto**
> - Jacobiano analítico contra diferencias finitas: errores de **6,0·10⁻¹¹** en $J_v$ y **1,7·10⁻¹⁰** en $J_\omega$.
> - Poses enseñadas:
>
> | Pose | x, y, z [mm] | σ_min | κ |
> |---|---|---|---|
> | inicio_retraido | 321, 0, 561 | 0,450 | 5,0 |
> | sobre_lectura | 478, 134, 525 | 0,196 | 13,2 |
> | agarre | 475, 143, 503 | 0,223 | 11,4 |
> | **alto (calculada)** | caja +25 mm | **0,030** | **86,7** |
> | sobre_destino | 78, −273, 598 | 0,450 | 5,0 |
> | soltar_caja | 144, −502, 356 | 0,262 | 9,6 |
>
> - **Diagnóstico de `alto`:** no es la muñeca ($\lvert\sin q_5\rvert=1{,}0$), sino el **codo casi estirado** ($\lvert\sin\delta\rvert=0{,}078$). La caja está al borde del alcance en esa mesa, y cuanto más se la levanta, más se estira el codo.
> - **Decisiones que salen de ahí:**
>   - la bajada se limita a 50 mm;
>   - la primera orden después de agarrar se aleja de la zona (σ_min sube a **0,26**);
>   - si la caja cae donde no hay solución, NO SEGURO.

### 7. Planificación de trayectorias: espacio articular frente a cartesiano

| | Espacio articular (MoveAbsJ) | Espacio cartesiano (MoveL) |
|---|---|---|
| Qué interpola | cada junta de su valor inicial al final | la herramienta en línea recta |
| Camino de la herramienta | curvo | recto |
| Cerca de singularidades | velocidades acotadas | velocidades articulares ∝ 1/σ_min |
| Se puede verificar antes | sí, exactamente | depende del interpolador |

**Perfiles de velocidad.** Una junta que va de $q_0$ a $q_f$ en un tiempo $T$ tiene velocidad media $\bar v=\Delta q/T$. Con un perfil **trapezoidal** (LSPB: acelera, crucero, frena), con tiempo de aceleración $t_a$,
$$v_{\text{pico}}=\frac{\Delta q}{T-t_a}.$$
El peor caso es el **perfil triangular** ($t_a=T/2$), donde el pico es $2\bar v$.

**Sincronización.** Si se impone el mismo $T$ a todas las juntas, todas arrancan y llegan juntas. La junta que más tiene que recorrer en relación con su velocidad límite es la que fija $T$.

> **En nuestro proyecto: tiempo impuesto con `MoveAbsJ \T`**
> $$t=\max\Big(t_{\min},\ \max_i\frac{k\,|\Delta q_i|}{v_{\lim,i}\,f}\Big),\qquad k=2{,}5.$$
> - $v_{\lim}$ es el 50 % de la ficha: 125, 125, 125, 160, 160 y 210 °/s.
> - $f\in[0{,}1;\,1]$ es la escala de velocidad.
> - $t_{\min}$ vale 0,5 s si el punto tiene parada (`fine`) y 0,2 s si es de paso (`z1`).
>
> **Por qué k = 2,5 garantiza el límite.** La velocidad media de cada junta es como máximo $v_{\lim}f/2{,}5$. Aun con el peor perfil (triangular), el pico es $2\bar v\le0{,}8\,v_{\lim}f$: **ninguna junta supera su límite**.
>
> **Ejemplo:** J1 tiene que girar 30° al 25 %: $t=2{,}5\cdot30/(125\cdot0{,}25)=2{,}4$ s.
>
> **Prueba C02 (16-dic):**
> - cada junta se movió ±5° y su posición se leyó por RWS cada 39 ms;
> - con $t_{\min}=0{,}5$ s se esperaban 10 °/s y se midieron **10,18–10,49 °/s**: relación pico/media **1,04**;
> - ninguna lectura perdida en 12 movimientos.
>
> **Movimiento continuo:** los puntos intermedios van en `z1` y solo el último en `fine`. 8 puntos tomaron **1,98 s** frente a 1,90 s teóricos.
>
> **Modelo frente a realidad** (ciclo al 25 %):
>
> | Tramo | Modelo | Registrado |
> |---|---|---|
> | Aproximación | 2,7 s | 4 s |
> | Bajada | 1,0 s | 2 s |
> | Traslado | 9,5 s | 10 s |
> | Vuelta | 5,7 s | 6 s |
>
> El resto es pinza, acuses por RWS y el redondeo del registro a segundos enteros.

**Las cuatro razones para elegir el espacio articular, en orden:**
1. no atraviesa singularidades sin aviso;
2. la velocidad queda verificada (C02);
3. lo que se valida es exactamente lo que se envía;
4. el PLC conoce la duración.

### 8. Rutas: regla subir–viajar–bajar y comparación

Desde el 11-dic, la regla del grupo es: **subir recto, viajar a altura constante y bajar recto al final**, tanto al agarrar como al soltar.

**Bajada de 50 mm.** Se resuelve en el espacio cartesiano (LM) y se ejecuta como **un solo tramo articular**. Al interpolar en juntas, la brida se aparta de la recta como máximo **3,9 mm** a mitad de camino; el desplazamiento vertical neto es de 50,4 mm y el horizontal de 0,04 mm. Con una tapa de 52 mm y los dedos abiertos, es aceptable. Si no lo fuera, bastaría trocear la bajada en dos o tres puntos.

**Criterios para comparar rutas:**
- límites articulares con 5° de margen;
- como máximo 35° por junta y por orden;
- inclinación de la herramienta con la caja de hasta 25°;
- fondo de la caja a 122 mm o más;
- holgura de 25 mm o más a los aros de la mesa.

> **En nuestro proyecto**
>
> | Ruta | Órdenes | t al 5 % | t al 50 % | Σ\|Δq\| | Holgura con caja | Holgura de vuelta |
> |---|---|---|---|---|---|---|
> | **Enseñada (en uso)** | 15 | 69,8 s | 7,0 s | 518° | 44,5 mm | 62,6 mm |
> | Directa | 9 | 44,8 s | 4,5 s | 501° | 44,5 mm | 29,0 mm |
> | Alta segura | 16 | 83,7 s | 8,4 s | 652° | 44,5 mm | 62,6 mm |
> | Suave (≤ 12°) | 35 | 69,8 s | 7,3 s | 518° | 43,7 mm | 62,5 mm |
>
> - **Directa:** omite `cero_alto`, ahorra un **36 %** de tiempo, pero la holgura de vuelta baja a 29 mm (todavía sobre el mínimo).
> - **Alta segura:** sube 100 mm más; gana holgura en el tránsito (257 mm) a cambio de un 20 % más de tiempo.
> - **Suave:** reduce el pico por orden de 30,2° a 10,6°, pero sus 35 órdenes chocan con el piso $t_{\min}$.
> - Todas parten de `alto` (σ_min = 0,030) y se alejan de ahí en la primera orden.
> - Se usa la **enseñada** porque es la única con ciclos completos en el robot. La directa es la candidata para bajar el tiempo de ciclo.
> - **Recojo:** la interpolación directa reposo → aproximación (2 órdenes, **10,2 s** al 5 %) le gana a "girar primero" (13,4 s), con la misma holgura de 156 mm.

### 9. El efector final: neumática y mando eléctrico

**Neumática básica**
- **Presión:** fuerza por unidad de área; 1 bar = 100 kPa ≈ 1 kgf/cm².
- **Fuerza de un cilindro** (principio de Pascal): $F=P\cdot A=P\cdot\pi D^2/4$. Por ejemplo, un émbolo *hipotético* de 16 mm a 4 bar daría unos 80 N. No conocemos el diámetro de nuestra pinza, así que no damos su fuerza.
- **Simple efecto:** el aire empuja hacia un lado y un resorte devuelve. **Doble efecto:** el aire empuja en ambos sentidos (dos puertos).
- **Válvula 5/2:** 5 vías (1 entrada de presión, 2 salidas de trabajo: 2 y 4, y 2 escapes: 3 y 5) y 2 posiciones.
  - **Monoestable:** una bobina y un resorte; sin señal vuelve a su posición de reposo.
  - **Biestable:** dos bobinas; conserva la última posición aunque se corte la señal.

**Manual del IRB 120 (conexiones de cliente)**
- 4 líneas de aire integradas desde la base hasta la muñeca, de **máximo 5 bar** y **4 mm** de diámetro interior.
- Entradas R1/8″ en la base y salidas M5 en el antebrazo.
- Además, 10 señales de cliente de 49 V y 500 mA.
- El robot **no** trae válvula ni compresor: la válvula es externa.

> **En nuestro proyecto: cómo se armó**
> 1. **La pinza.** Paralela de dos dedos, con dos puertos marcados S y O. El O lleva un tornillo, así que es de **simple efecto**: aire en S cierra y el resorte abre.
> 2. **La válvula.** Se usó una válvula libre de la isla del tablero, que el PLC no controla. Su etiqueta dice MICRO (referencia leída 0 262 002 511), **5/2 monoestable** (una bobina con resorte), de 2,5 a 8 bar.
> 3. **El circuito de aire:** salida 4 → manguera → entrada Air 1 de la base → manguera interna → racor del antebrazo → puerto S de la pinza. La salida 2 queda tapada y los escapes 3 y 5 libres.
> 4. **Prueba manual** con el accionamiento manual de la válvula a **4 bar**: la pinza agarró la caja y no la soltó. 4 bar está bajo el límite de 5 del brazo y sobre el mínimo de 2,5 de la válvula.
> 5. **El mando.** La bobina se manda con la salida **DO7** de la placa **DSQC 652** del IRC5 (DeviceNet, dirección 10; tiene DI0–15 y DO0–15 a 24 V DC).
>    - DO7 = 1: bobina energizada, la pinza **cierra**.
>    - DO7 = 0: la pinza **abre**.
>    - La PC la escribe por RWS (`/rw/iosystem/signals/DeviceNet/d652/DO7?action=set`).
>    - Antes de escribir, comprueba que la señal exista, sea DO y no esté simulada. Después **la lee de vuelta**.
>
> **Límite, dicho claro.** Al ser monoestable, si se pierde la señal o el aire, la pinza **abre** y la caja cae. No hay sensor de agarre ni de presión. En las notas se recomendaba un relé de interfaz entre DO7 y la bobina; confirmen si quedó instalado antes de mencionarlo.

---

## Parte II · Tu exposición

### Guion por diapositiva

- **7 · D-H.**
  - Tabla, longitudes (290, 270, 70, 302, 72 mm) y el desfase de −90° en J2.
  - Directa = producto de las seis $A_i$.
  - Clave: $a_4=a_5=a_6=0$ es una muñeca esférica, y eso habilita Pieper.
- **8 · Cinemática inversa.**
  - Centro de muñeca, 2 × 2 × 2 = 8 soluciones.
  - La bajada vertical con LM; comprobamos que coincide con una rama de Pieper a 10⁻¹³°.
  - El Newton divergió a 15 404° y fue rechazado antes de enviar.
- **9 · Jacobiano.**
  - Verificado por diferencias finitas.
  - σ_min del Jacobiano escalado con L = 0,3 m.
  - `alto` tiene σ_min = 0,030 y κ = 86,7 por el codo estirado (|sin δ| = 0,078).
  - Tres decisiones que salen de ahí.
- **10 · Tiempo.**
  - Fórmula de t con k = 2,5: por qué garantiza el límite (peor caso triangular, pico ≤ 0,8 v_lim f).
  - Por qué no MoveL: velocidades ∝ 1/σ_min.
  - C02: 10,18–10,49 °/s, pico/media 1,04.
- **11 · Rutas.**
  - Regla subir–viajar–bajar y los criterios.
  - Tabla de rutas; la directa ahorra 36 % pero deja 29 mm de holgura; nos quedamos con la enseñada por tener ciclos reales.
  - La bajada se desvía 3,9 mm; recojo 10,2 frente a 13,4 s.
- **12 · Pinza.**
  - Manual: 4 líneas, 5 bar, 4 mm.
  - Los cinco pasos de cómo lo armamos, 4 bar y DO7.
  - Lógica monoestable y su límite.
  - Pasas a Florencia.

### Preguntas probables del docente

**¿Por qué el IRB 120 tiene solución analítica?**
Por Pieper: sus tres últimos ejes se cortan en un punto (muñeca esférica, $a_4=a_5=a_6=0$). Eso desacopla posición y orientación.

**¿Por qué 8 soluciones?**
Dos ramas de hombro (q₁ y q₁ + 180°), dos de codo (arriba y abajo) y dos de muñeca (q₅ y −q₅): 2 × 2 × 2.

**Si el Pliego pide Pieper, ¿por qué usaron LM?**
LM resuelve "bajar 50 mm conservando la orientación" en un solo paso, con amortiguación que lo hace robusto cerca de `alto`. Verificamos que la solución coincide con una rama de Pieper a 10⁻¹³°. Cambiar a Pieper con selección de rama es un cambio de una línea y es el primer paso del trabajo futuro.

**¿Qué es una singularidad y cómo la miden?**
Es una configuración donde el Jacobiano pierde rango. La medimos con σ_min del Jacobiano escalado: las velocidades articulares crecen como 1/σ_min. En `alto`, σ_min = 0,030, por debajo del aviso de 0,05.

**¿Por qué escalar el Jacobiano?**
Porque mezcla m/s y rad/s. Sin escala, σ_min depende de si se usan metros o milímetros. Con L = 0,3 m, del orden del brazo, las filas se vuelven comparables.

**¿Por qué no MoveL, si la recta es más "limpia"?**
Cerca de `alto` una recta exigiría velocidades articulares enormes (∝ 1/σ_min) o pararía por singularidad. En juntas el camino es acotado y verificable. Para la bajada, el desvío por interpolar en juntas es de solo 3,9 mm.

**¿De dónde sale k = 2,5?**
La velocidad media queda en $v_{\lim}f/2{,}5$; aun con perfil triangular (pico = 2 × media) el pico es 0,8 $v_{\lim}f$. La C02 midió una relación pico/media de 1,04, muy por debajo.

**¿Por qué no usan la ruta directa, si es 36 % más rápida?**
Porque solo la enseñada tiene ciclos completos validados en el robot. La directa pasó la evaluación fuera de línea (29 mm de holgura, sobre los 25 mínimos), pero la sesión de las 15:21 con ruta directa terminó en `falla_robot` por enlace o emergencia, sin causa determinada. Es la candidata para el siguiente paso.

**¿Por qué una válvula monoestable, si suelta la caja al perder la señal?**
Es la válvula que había disponible en la isla. Frente al operador es la opción segura: un corte deja la pinza abierta, no atrapando nada. El precio es que la caja cae, y no hay sensor de agarre: está declarado como limitación.

**¿Por qué 4 bar?**
El manual del IRB 120 limita las líneas internas a 5 bar y la válvula necesita al menos 2,5 bar para conmutar. 4 bar está en medio y en la prueba manual sostuvo la caja.

### Cifras clave

| Dato | Valor |
|---|---|
| D-H | d₁ 0,290 · a₂ 0,270 · a₃ 0,070 · d₄ 0,302 · d₆ 0,072 m |
| Ficha | alcance 580 mm · 3 kg · velocidades 250/250/250/320/320/420 °/s |
| Pieper | 8 ramas; coincidencia 9,9·10⁻¹⁴° y 1,2·10⁻¹³ mm |
| Falla de IK | Newton → q₂ = 15 404° (15:27), rechazado antes de enviar |
| Jacobiano | errores 6,0·10⁻¹¹ (J_v) y 1,7·10⁻¹⁰ (J_ω) |
| `alto` | σ_min 0,030 · κ 86,7 · \|sin δ\| 0,078; tras agarrar 0,26 |
| Tiempo | k 2,5 · v_lim 125/125/125/160/160/210 °/s · t_min 0,5 / 0,2 s |
| C02 | 10,18–10,49 °/s; pico/media 1,04; 39 ms; 12 movimientos |
| Streaming | 8 puntos en 1,98 s frente a 1,90 s |
| Bajada | 50 mm; desvío máx. 3,9 mm; neto vertical 50,4 y horizontal 0,04 mm |
| Rutas al 50 % | enseñada 7,0 s · directa 4,5 s · alta 8,4 s · suave 7,3 s |
| Recojo | 10,2 s frente a 13,4 s (al 5 %); holgura 156 mm |
| Calibración | J1 +2,01°, J2 +0,80°; +2,3° extra en J1 sobre la caja |
| Pinza | simple efecto (S/O) · válvula MICRO 5/2 monoestable, 2,5–8 bar · 4 bar · DO7 de la DSQC 652 |
| Manual | 4 líneas de aire, máx. 5 bar, Ø 4 mm; 10 señales de 49 V y 500 mA |
