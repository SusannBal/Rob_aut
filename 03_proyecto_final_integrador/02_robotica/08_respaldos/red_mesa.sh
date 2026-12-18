#!/usr/bin/env bash
# Respaldo de la configuración de red de la mesa (Ubuntu, NetworkManager).
# Verificado a mano el 2026-12-03: ping a PLC y a robot OK con estos valores.
#
#   PLC    S7-1200 CPU 1212C  192.168.1.33     por eno2 (cable al switch/PLC)
#   Robot  IRC5 (SERVICE)     192.168.125.1    por adaptador USB (puerto SERVICE)
#   PC                         192.168.1.50  (eno2)   y   192.168.125.10 (USB)
#
# Uso:  ./red_mesa.sh setup    crea o actualiza los perfiles (pide sudo)
#       ./red_mesa.sh up       activa los dos perfiles (pide sudo)
#       ./red_mesa.sh test     ping al PLC y al robot (solo lectura)
#       ./red_mesa.sh status   muestra interfaces e IPs
#
# OJO: el adaptador USB tiene un nombre que depende de su MAC. Si usas otro
# adaptador, cambia IF_ROBOT (mira con: ip -br link).
set -euo pipefail

IF_PLC="eno2"
IF_ROBOT="enxec9a0c1aedb4"
PERFIL_PLC="plc-eno2"
PERFIL_ROBOT="robot-usb"
IP_PC_PLC="192.168.125.50/24"   # 2026-12-09: PLC y robot en 192.168.125.0/24 (antes PLC 192.168.1.33)
IP_PC_ROBOT="192.168.125.10/24"
IP_PLC="192.168.125.30"
IP_ROBOT="192.168.125.1"

crear_o_actualizar() {  # perfil interfaz ip
  local perfil="$1" iface="$2" ip="$3"
  if nmcli -t -f NAME con show | grep -qx "$perfil"; then
    sudo nmcli con mod "$perfil" connection.interface-name "$iface" \
      ipv4.method manual ipv4.addresses "$ip" connection.autoconnect no
    echo "perfil $perfil actualizado"
  else
    sudo nmcli con add type ethernet ifname "$iface" con-name "$perfil" \
      ipv4.method manual ipv4.addresses "$ip" connection.autoconnect no
    echo "perfil $perfil creado"
  fi
}

case "${1:-}" in
  setup)
    crear_o_actualizar "$PERFIL_PLC" "$IF_PLC" "$IP_PC_PLC"
    crear_o_actualizar "$PERFIL_ROBOT" "$IF_ROBOT" "$IP_PC_ROBOT"
    ;;
  up)
    sudo nmcli con up "$PERFIL_PLC"
    sudo nmcli con up "$PERFIL_ROBOT"
    ;;
  test)
    echo "== PLC";   ping -c 3 -W 1 -I "$IF_PLC"   "$IP_PLC"   || echo "PLC sin respuesta"
    echo "== Robot"; if [ -e "/sys/class/net/$IF_ROBOT" ]; then IFR="$IF_ROBOT"; else IFR="$IF_PLC"; fi; ping -c 3 -W 1 -I "$IFR" "$IP_ROBOT" || echo "Robot sin respuesta"
    ;;
  status)
    for i in "$IF_PLC" "$IF_ROBOT"; do ip -4 -br addr show "$i" || true; done
    nmcli -f DEVICE,STATE,CONNECTION dev status
    ;;
  *)
    sed -n '2,16p' "$0"
    exit 1
    ;;
esac
