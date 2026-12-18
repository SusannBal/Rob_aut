@echo off
REM Red de la mesa para el PC con Windows (TIA Portal). SIN PROBAR: es el equivalente
REM del script de Ubuntu. Ejecutar como Administrador y ajustar el nombre de la interfaz.
REM Ver nombres con:  netsh interface show interface
REM
REM  PLC S7-1200: 192.168.1.33     PC: 192.168.1.50   (subred 255.255.255.0)
REM  Robot IRC5 (SERVICE): 192.168.125.1   PC: 192.168.125.10 en otra tarjeta

set IF_PLC=Ethernet
set IF_ROBOT=Ethernet 2

netsh interface ip set address name="%IF_PLC%" static 192.168.1.50 255.255.255.0
netsh interface ip set address name="%IF_ROBOT%" static 192.168.125.10 255.255.255.0

echo Probando PLC...
ping -n 3 192.168.1.33
echo Probando robot...
ping -n 3 192.168.125.1
pause
