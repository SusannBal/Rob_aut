# Guía en Windows (TIA Portal): cargar el enlace TCP con la laptop Ubuntu

Estado: el lado Ubuntu está probado con un PLC simulado. El bloque de TIA de esta guía es un BORRADOR SIN COMPILAR ni PROBAR en un PLC real. Si el compilador marca errores, anótalos y pásalos para corregirlos.
Con el docente presente. La descarga puede arrancar la mesa: cajas y manos fuera, aire controlado, cintas libres.

Red (medida el 2026-12-09): PLC 192.168.125.30 · robot 192.168.125.1 · laptop Ubuntu 192.168.125.50 · este PC Windows 192.168.125.60 (máscara 255.255.255.0, sin puerta de enlace). No uses .1, .30 ni .50.

## 0. Antes de empezar
- [ ] Permiso del docente para descargar al PLC.
- [ ] TIA Portal V20 y el proyecto Clasificacion_Cajas (el de Susann) en este PC.
- [ ] Lo que hay en el PLC hoy NO tiene respaldo: haz el paso 3 antes de descargar.

## 1. IP de este PC Windows
PowerShell como administrador (cambia "Ethernet" por el nombre real de tu adaptador, mira con `netsh interface show interface`):
```powershell
netsh interface ip set address name="Ethernet" static 192.168.125.60 255.255.255.0
ping 192.168.125.30
ping 192.168.125.50
```
Los dos deben responder. Si no, revisa el cable, que el Wi-Fi no compita y que la IP quedó puesta.

## 2. Dejar listo Ubuntu (en la laptop)
El cortafuegos de la laptop (ufw) está ACTIVO y bloquearía la conexión del PLC. Abre solo ese puerto, solo para el PLC (pide la contraseña de sudo):
```bash
sudo ufw allow from 192.168.125.30 to any port 2000 proto tcp
```
Luego arranca el servidor (carpeta 10_puente_tcp):
```bash
python3 servidor_pc.py --host 192.168.125.50 --puerto 2000 --resultado blanco
```
Debe decir "Escuchando en 192.168.125.50:2000". Déjalo corriendo.

## 3. En TIA: conectar y RESPALDAR el programa actual
1. Abre TIA Portal y el proyecto.
2. Menú Online > Upload device as new station (hardware and software).
3. PG/PC interface: tu adaptador Ethernet; Start search; elige el PLC 192.168.125.30; Upload.
4. Guarda el proyecto y haz Project > Archive con nombre fechado (por ejemplo PLC_respaldo_2026-12-09). Esto solo LEE el PLC.

## 4. Crear el bloque FB_Comm_PC
En el proyecto, PLC_1 > Program blocks > Add new block > Function block, nombre FB_Comm_PC, lenguaje SCL.
Interfaz (tabla de variables del bloque):
- Input: HW_ID (HW_ANY); CajaEnLectura, ModoCiclico, ResultadoRecibido, Emergencia (Bool).
- Output: EnlaceOK, RB_Listo, RB_ResNegro, RB_ResBlanco, RB_ResNoSeguro, RB_RetiroCompleto, RB_FueraDeZona (Bool).
- Static: Con (TCON_IP_v4); iTCON (TCON); iTDISCON (TDISCON); iTSEND (TSEND); iTRCV (TRCV); tRetry, tTx, tRx (TON_TIME); txBuf, rxBuf (Array[0..3] of Byte); seq, bits (Byte); fallosChk (USInt); conectado, reqCon, reqDis, reqTx, rxValida (Bool); primerCiclo (Bool, valor inicial TRUE).
Código del bloque (pegar en el cuerpo):
```
IF #primerCiclo THEN
    #Con.InterfaceId := #HW_ID;
    #Con.ID := W#16#1;
    #Con.ConnectionType := B#16#0B;      // TCP
    #Con.ActiveEstablished := TRUE;      // el PLC abre la conexión (cliente)
    #Con.RemoteAddress.ADDR[1] := 192;
    #Con.RemoteAddress.ADDR[2] := 168;
    #Con.RemoteAddress.ADDR[3] := 125;
    #Con.RemoteAddress.ADDR[4] := 50;    // IP de la laptop Ubuntu
    #Con.RemotePort := 2000;
    #Con.LocalPort := 0;
END_IF;

// Conectar (reintenta cada 2 s mientras no esté conectado)
#tRetry(IN := (NOT #conectado) AND (NOT #tRetry.Q) AND (NOT #iTCON.BUSY) AND (NOT #iTDISCON.BUSY),
        PT := T#2s);
#reqCon := #tRetry.Q OR #primerCiclo;
#iTCON(REQ := #reqCon, ID := #Con.ID, CONNECT := #Con);
IF #iTCON.DONE THEN #conectado := TRUE; END_IF;
IF #iTCON.ERROR THEN #conectado := FALSE; END_IF;

// Enviar el latido cada 100 ms
#tTx(IN := #conectado AND (NOT #tTx.Q), PT := T#100ms);
#reqTx := #tTx.Q;
IF #tTx.Q THEN
    #bits := 0;
    IF #CajaEnLectura THEN #bits := #bits OR B#16#01; END_IF;
    IF #ModoCiclico THEN #bits := #bits OR B#16#02; END_IF;
    IF #ResultadoRecibido THEN #bits := #bits OR B#16#04; END_IF;
    IF #Emergencia THEN #bits := #bits OR B#16#08; END_IF;
    #seq := #seq + 1;
    #txBuf[0] := B#16#5A;
    #txBuf[1] := #seq;
    #txBuf[2] := #bits;
    #txBuf[3] := #txBuf[0] XOR #txBuf[1] XOR #txBuf[2];
END_IF;
#iTSEND(REQ := #reqTx, ID := #Con.ID, LEN := 4, DATA := #txBuf);

// Recibir trama de 4 bytes
#rxValida := FALSE;
#iTRCV(EN_R := #conectado, ID := #Con.ID, LEN := 4, ADHOC := FALSE, DATA := #rxBuf);
IF #iTRCV.NDR THEN
    IF (#rxBuf[0] = B#16#5A) AND (#rxBuf[3] = (#rxBuf[0] XOR #rxBuf[1] XOR #rxBuf[2])) THEN
        #RB_Listo := (#rxBuf[2] AND B#16#01) <> 0;
        #RB_ResNegro := (#rxBuf[2] AND B#16#02) <> 0;
        #RB_ResBlanco := (#rxBuf[2] AND B#16#04) <> 0;
        #RB_ResNoSeguro := (#rxBuf[2] AND B#16#08) <> 0;
        #RB_RetiroCompleto := (#rxBuf[2] AND B#16#10) <> 0;
        #RB_FueraDeZona := (#rxBuf[2] AND B#16#20) <> 0;
        #rxValida := TRUE;
        #fallosChk := 0;
    ELSE
        #fallosChk := #fallosChk + 1;
    END_IF;
END_IF;

// Vigilante: sin trama válida en 500 ms, o errores, o 3 tramas malas = soltar y reconectar
#tRx(IN := #conectado AND (NOT #rxValida), PT := T#500ms);
IF #conectado AND (#tRx.Q OR #iTRCV.ERROR OR #iTSEND.ERROR OR (#fallosChk >= 3)) THEN
    #reqDis := TRUE;
END_IF;
#iTDISCON(REQ := #reqDis, ID := #Con.ID);
IF #iTDISCON.DONE OR #iTDISCON.ERROR THEN
    #reqDis := FALSE;
    #conectado := FALSE;
    #fallosChk := 0;
END_IF;

// Estado del enlace; sin enlace, todas las señales del robot a FALSE
#EnlaceOK := #conectado AND (NOT #tRx.Q);
IF NOT #EnlaceOK THEN
    #RB_Listo := FALSE;  #RB_ResNegro := FALSE;  #RB_ResBlanco := FALSE;
    #RB_ResNoSeguro := FALSE;  #RB_RetiroCompleto := FALSE;  #RB_FueraDeZona := FALSE;
END_IF;
#primerCiclo := FALSE;
```
Si el DB de instancia con acceso optimizado da error con TCON_IP_v4, desmarca "Optimized block access" en las propiedades del bloque.

## 5. Llamarlo desde OB1 (en lugar del robot simulado)
Constante del HW_ID: PLC_1 > PLC tags > pestaña System constants > busca algo como "Local~PROFINET_interface_1" y úsalo tal cual.
En la red de OB1 donde está "DB_ABB_Sim" (la simulación del robot), NO la borres: coméntala o ponla en otra red deshabilitada, y añade:
```
"DB_Comm_PC"(HW_ID := "Local~PROFINET_interface_1",
    CajaEnLectura := "PLC_CajaEnLectura",
    ModoCiclico := "PLC_ModoCiclico",
    ResultadoRecibido := "PLC_ResultadoRecibido",
    Emergencia := "PLC_Emergencia");
"RB_Listo" := "DB_Comm_PC".RB_Listo;
"RB_ResNegro" := "DB_Comm_PC".RB_ResNegro;
"RB_ResBlanco" := "DB_Comm_PC".RB_ResBlanco;
"RB_ResNoSeguro" := "DB_Comm_PC".RB_ResNoSeguro;
"RB_RetiroCompleto" := "DB_Comm_PC".RB_RetiroCompleto;
"RB_FueraDeZona" := "DB_Comm_PC".RB_FueraDeZona;
```
(Los nombres PLC_* y RB_* son los de tabla_variables.csv del repo de Susann: %M30.0 a %M30.3 y %M31.0 a %M31.5.) Si tu proyecto usa otros nombres, cámbialos.

## 6. Compilar
Menú Edit > Compile (o clic derecho en PLC_1 > Compile > Hardware and software). Cero errores antes de descargar. Anota cada error y lo que cambiaste.

## 7. Descargar (con el docente, mesa despejada)
1. Cajas y manos fuera. Aire controlado. Cintas libres.
2. PLC_1 > Download to device. Revisa la vista previa: debe reemplazar solo lo que esperas. Si dice que sobrescribe bloques ajenos, para y pregunta.
3. Si el PLC estaba en RUN, la descarga puede pedir pararlo. Al terminar, TIA ofrece "Start all": solo acepta con la mesa despejada.

## 8. Probar el enlace
1. En la laptop, el servidor debe imprimir "PLC conectado desde 192.168.125.30" a los pocos segundos.
2. En TIA, Go online y una tabla de observación con: "DB_Comm_PC".EnlaceOK, RB_Listo, RB_FueraDeZona. Esperado: EnlaceOK = TRUE, RB_Listo = TRUE, RB_FueraDeZona = TRUE.
3. Con el programa en RUN y la mesa despejada, una caja de prueba: marcha, P6, lectura. El servidor (resultado blanco) debe devolver RB_ResBlanco y la secuencia debe seguir por la rama blanca.
4. Corta el servidor (Ctrl+C): en menos de 1 s EnlaceOK debe caer a FALSE y RB_Listo a FALSE; al volver a arrancarlo, reconecta solo en unos segundos.
5. Prueba cada resultado cambiando --resultado (negro, nosafe, sec, dos) y --no-responde (T_Robot).

## 9. Si falla
| Síntoma | Qué mirar |
|---|---|
| EnlaceOK siempre FALSE, el servidor no ve conexión | ufw (paso 2), IP/puerto, ping .50 desde el PLC no se puede: ping desde Windows y revisa el servidor escuchando |
| TCON da ERROR | mira "iTCON".STATUS en la tabla de observación y búscalo en la ayuda de TCON; revisa HW_ID, ID y que ConnectionType sea 16#0B |
| Conecta y se cae cada pocos segundos | el servidor debe enviar cada 100 ms; revisa la hora de latido y que nadie más use el puerto 2000 |
| No compila | pasa el mensaje exacto del compilador (nombres de tipo como TON_TIME o TCON_IP_v4, acceso optimizado) |
| La mesa arranca al descargar | era el "Start all": para el PLC, forzados fuera, revisa el programa |

## 10. Volver atrás
Reabre el proyecto de respaldo del paso 3, Download to device. O vuelve a poner la red de simulación en OB1 (la que dejaste comentada) y descarga.

## 11. Qué pasarme para seguir
Errores del compilador, el valor de "iTCON".STATUS si falla, si el servidor imprime la conexión, y fotos de la tabla de observación.
