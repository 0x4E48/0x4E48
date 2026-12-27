"""Reparador: plan de hardening y script para aplicarlo. Sale de un catálogo revisado, no de la IA ni de texto del objetivo."""

GENERAL = [
    "Actualizar primero: `sudo apt update && apt list --upgradable`, y después `sudo apt upgrade`. Es el parche oficial de casi todo.",
    "Si el sistema ya no recibe actualizaciones, migrar a una versión con soporte. Ninguna configuración reemplaza eso.",
    "Si no existe un parche: apagar el servicio si no se usa; si hace falta, limitar con el firewall quién puede llegar a él, y vigilar sus registros.",
    "Cerrar lo que no se usa: `sudo ss -tulpn` muestra qué programa abre cada puerto.",
]

PLAN = {
    "ftp": ["Reemplazarlo por SFTP, que viene con SSH y cifra la conexión.", "Desactivar el acceso anónimo."],
    "telnet": ["Desinstalarlo y usar SSH: envía las contraseñas sin cifrar.", "Antes, comprobar que el acceso por SSH funciona."],
    "ssh": ["Entrar con claves y, cuando funcionen, desactivar las contraseñas con `PasswordAuthentication no`.", "Limitar desde qué direcciones se accede."],
    "http": ["Actualizar el servidor y las aplicaciones.", "Usar HTTPS y no mostrar la versión.", "Borrar páginas de prueba y paneles que no se usan."],
    "netbios-ssn": ["En `smb.conf`, sección `[global]`: `server min protocol = SMB2`.", "Quitar recursos compartidos con acceso de invitado."],
    "microsoft-ds": ["En `smb.conf`, sección `[global]`: `server min protocol = SMB2`.", "Quitar recursos compartidos con acceso de invitado."],
    "mysql": ["Usar `bind-address = 127.0.0.1` si solo lo usa este equipo.", "Ejecutar `mysql_secure_installation` y revisar cuentas sin contraseña."],
    "postgresql": ["Usar `listen_addresses = 'localhost'` si solo lo usa este equipo.", "Revisar que `pg_hba.conf` no tenga reglas `trust`."],
    "vnc": ["No exponerlo: acceder por VPN o túnel SSH."],
    "nfs": ["Exportar solo a equipos concretos y mantener `root_squash`."],
    "distccd": ["Apagarlo si no se compila en red; si se usa, limitarlo con `--allow`."],
    "irc": ["Apagarlo si no se usa y reinstalarlo desde una fuente oficial."],
}

# (servicio, texto que debe estar en el producto, pasos del script)
AUTOMATICO = [
    ("ssh", "openssh", r'''echo "== SSH: sin claves vacías, root solo con llave, menos intentos"
bloque /etc/ssh/sshd_config inicio "PermitRootLogin without-password
PermitEmptyPasswords no
MaxAuthTries 4
X11Forwarding no" probar_ssh && recargar ssh sshd
'''),
    ("ftp", "vsftpd", r'''echo "== FTP: sin acceso anónimo"
bloque /etc/vsftpd.conf final "anonymous_enable=NO" true && reiniciar vsftpd
'''),
    ("http", "apache", r'''echo "== Apache: no mostrar la versión y desactivar TRACE"
for d in /etc/apache2/conf-enabled /etc/apache2/conf.d; do
  if [ -d "$d" ]; then
    archivo_nuevo "$d/zz-kuntur.conf" "ServerTokens Prod
ServerSignature Off
TraceEnable Off" apache2ctl configtest && recargar apache2
    break
  fi
done
'''),
]

BASE = r'''#!/usr/bin/env bash
# Hardening propuesto por Kuntur. Leelo antes de usarlo.
# Copialo al equipo del laboratorio y ejecutalo ahí:
#   bash ARCHIVO              muestra los cambios, sin aplicar nada
#   sudo bash ARCHIVO --aplicar
# Sacá antes una instantánea de la máquina virtual y no cierres tu sesión SSH hasta probar otra.
set -u
export PATH="$PATH:/usr/sbin:/sbin"
APLICAR=0; FALLOS=0
case "${1:-}" in "") ;; --aplicar) APLICAR=1 ;; *) echo "Uso: $0 [--aplicar]" >&2; exit 2 ;; esac
if [ "$APLICAR" = 1 ] && [ "$(id -u)" != 0 ]; then echo "Para aplicar hace falta sudo." >&2; exit 2; fi
COPIA="/var/backups/kuntur-$(date +%Y%m%d-%H%M%S)-$$"

mostrar() { printf '%s\n' "$1" | sed 's/^/    /'; }
fallo() { echo "  ERROR: $1" >&2; FALLOS=1; return 1; }

# bloque ARCHIVO inicio|final TEXTO PRUEBA...: agrega un bloque marcado; si la prueba falla, vuelve atrás.
bloque() {
  local archivo=$1 donde=$2 texto=$3 previo marcado; shift 3
  if [ ! -f "$archivo" ]; then echo "  No existe $archivo: se omite."; return 1; fi
  echo "  $archivo:"; mostrar "$texto"
  [ "$APLICAR" = 1 ] || return 1
  mkdir -p "$COPIA" && cp -a --parents "$archivo" "$COPIA" || { fallo "no se pudo guardar la copia"; return 1; }
  previo=$(sed '/^# KUNTUR INICIO$/,/^# KUNTUR FIN$/d' "$archivo") || { fallo "no se pudo leer"; return 1; }
  marcado=$(printf '# KUNTUR INICIO\n%s\n# KUNTUR FIN' "$texto")
  if [ "$donde" = inicio ]; then printf '%s\n%s\n' "$marcado" "$previo"; else printf '%s\n%s\n' "$previo" "$marcado"; fi > "$archivo"
  if [ $? != 0 ] || ! "$@"; then cp -a "$COPIA$archivo" "$archivo"; fallo "la configuración no es válida; se restauró"; return 1; fi
  echo "  Aplicado."
}

# archivo_nuevo ARCHIVO TEXTO PRUEBA...: crea un archivo propio; si la prueba falla, lo quita.
archivo_nuevo() {
  local archivo=$1 texto=$2; shift 2
  echo "  $archivo:"; mostrar "$texto"
  [ "$APLICAR" = 1 ] || return 1
  printf '%s\n' "$texto" > "$archivo" || { fallo "no se pudo escribir"; return 1; }
  if ! "$@"; then rm -f "$archivo"; fallo "la configuración no es válida; se quitó"; return 1; fi
  echo "  Aplicado."
}

probar_ssh() { mkdir -p /run/sshd && sshd -t; }
servicio() {
  local accion=$1 s; shift
  for s in "$@"; do
    if systemctl "$accion" "$s" >/dev/null 2>&1 || service "$s" "$accion" >/dev/null 2>&1; then echo "  $s: $accion hecho."; return 0; fi
  done
  fallo "cambio guardado, pero no se pudo hacer $accion de $1"
}
recargar() { servicio reload "$@"; }
reiniciar() { servicio restart "$@"; }

'''

FINAL = r'''
echo
if [ "$APLICAR" = 0 ]; then echo "Simulación: no se cambió nada. Para aplicarlo: sudo bash $0 --aplicar"; exit 0; fi
[ -d "$COPIA" ] && echo "Copias de lo anterior en $COPIA"
[ "$FALLOS" = 0 ] && echo "Listo. Volvé a pasar Kuntur para comparar." || echo "Terminó con errores: revisá los mensajes." >&2
exit "$FALLOS"
'''


def plan(hechos):
    """[(puerto, servicio, pasos)] para lo que tiene consejos en el catálogo."""
    orden = sorted(hechos, key=lambda k: int(k.split("/")[1]))
    return [(k, hechos[k]["servicio"], PLAN[hechos[k]["servicio"]]) for k in orden if hechos[k]["servicio"] in PLAN]


def script(hechos):
    """Script de bash con los pasos que aplican, o None si no hay ninguno."""
    partes = [paso for servicio, producto, paso in AUTOMATICO
              if any(h["servicio"] == servicio and producto in h["producto"].lower() for h in hechos.values())]
    return BASE + "\n".join(partes) + FINAL if partes else None
