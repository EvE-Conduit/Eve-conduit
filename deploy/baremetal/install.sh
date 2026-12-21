#!/usr/bin/env bash
# EvE Conduit bare-metal installer.
#
# Automates the steps in docs/install-linux.md. Run it from an unpacked release:
#
#   tar -xzf eve-conduit-X.Y.Z.tar.gz && cd eve-conduit-X.Y.Z
#   sudo ./deploy/baremetal/install.sh --domain auth.example.com --email you@example.com
#
# No domain? Pass the server's public IPv4 address instead (--domain 203.0.113.7): Let's Encrypt issues an IP
# address certificate (valid six days, renewed automatically). The address must not change.
#
# Options:
#   --domain NAME        public hostname, or public IPv4 address (required)
#   --email ADDRESS      contact for Let's Encrypt and CCP's ESI user agent (required)
#   --db postgres|mariadb   database to install and use (default: postgres)
#   --esi-client-id ID   EVE application client ID (can be added to the config later)
#   --esi-secret KEY     EVE application secret key
#   --no-tls             skip certbot (e.g. behind another proxy or for a LAN test)
#   --yes                don't ask for confirmation
#
# Supported: Ubuntu 22.04/24.04, Debian 12/13, Rocky/Alma/RHEL/CentOS Stream 9/10.
set -euo pipefail

DOMAIN="" EMAIL="" DB="postgres" ESI_ID="" ESI_SECRET="" TLS=1 ASSUME_YES=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --domain) DOMAIN="$2"; shift 2 ;;
    --email) EMAIL="$2"; shift 2 ;;
    --db) DB="$2"; shift 2 ;;
    --esi-client-id) ESI_ID="$2"; shift 2 ;;
    --esi-secret) ESI_SECRET="$2"; shift 2 ;;
    --no-tls) TLS=0; shift ;;
    --yes | -y) ASSUME_YES=1; shift ;;
    -h | --help) sed -n '2,22p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

RELEASE_SRC=$(cd "$(dirname "$0")/../.." && pwd)
CONDUIT_HOME=/opt/conduit
CONDUIT_ETC=/etc/conduit
CONDUIT_WWW=/var/www/conduit
CONDUIT_LOG=/var/log/conduit
SERVICE_USER=conduit

step() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
die() { printf '\033[1;31mError:\033[0m %s\n' "$*" >&2; exit 1; }

[[ $EUID -eq 0 ]] || die "run as root (sudo $0 ...)"
[[ -n "$DOMAIN" ]] || die "--domain is required (a domain name, or the server's public IPv4 address)"
DOMAIN=${DOMAIN#*://}
DOMAIN=${DOMAIN%%/*}
# A public IPv4 address instead of a domain name gets a Let's Encrypt IP address certificate.
IP_SITE=0
if [[ "$DOMAIN" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]]; then
  IFS=. read -r o1 o2 o3 o4 <<<"$DOMAIN"
  for o in "$o1" "$o2" "$o3" "$o4"; do (( 10#$o <= 255 )) || die "$DOMAIN isn't a valid IP address"; done
  IP_SITE=1
  if [[ $TLS -eq 1 ]] && { (( o1 == 0 || o1 == 10 || o1 == 127 )) || (( o1 == 169 && o2 == 254 )) || (( o1 == 172 && o2 >= 16 && o2 <= 31 )) ||
      (( o1 == 192 && o2 == 168 )) || (( o1 == 100 && o2 >= 64 && o2 <= 127 )); }; then
    die "$DOMAIN is a private address, which can't get an HTTPS certificate. Use the server's public IP address or a domain name, or --no-tls for a local network."
  fi
elif [[ "$DOMAIN" == *:* ]]; then
  die "--domain $DOMAIN: IPv6 addresses and ports aren't supported; use a domain name or the server's IPv4 address"
elif [[ ! "$DOMAIN" =~ ^[A-Za-z0-9.-]+$ ]]; then
  die "--domain $DOMAIN doesn't look like a domain name or IP address"
fi
[[ -n "$EMAIL" ]] || die "--email is required (Let's Encrypt and CCP's ESI contact)"
[[ "$DB" == postgres || "$DB" == mariadb ]] || die "--db must be postgres or mariadb"
[[ -f "$RELEASE_SRC/VERSION" && -d "$RELEASE_SRC/web" ]] || die "run this from an unpacked release (see docs/install-linux.md)"
VERSION=$(cat "$RELEASE_SRC/VERSION")
[[ -e "$CONDUIT_ETC/conduit.env" ]] && die "EvE Conduit is already installed; use 'sudo conduit upgrade <release.tar.gz>'"

# --- detect the OS ------------------------------------------------------------
. /etc/os-release
case "$ID" in
  ubuntu | debian) FAMILY=debian ;;
  rocky | almalinux | rhel | centos) FAMILY=rhel ;;
  *) die "unsupported distribution: $PRETTY_NAME" ;;
esac
MAJOR=${VERSION_ID%%.*}
case "$ID:$MAJOR" in
  ubuntu:22 | ubuntu:24 | debian:12 | debian:13 | rocky:9 | rocky:10 | almalinux:9 | almalinux:10 | rhel:9 | rhel:10 | centos:9 | centos:10) ;;
  *) echo "Warning: $PRETTY_NAME is not a tested release; continuing." ;;
esac

echo "Installing EvE Conduit $VERSION on $PRETTY_NAME"
echo "  site:     $([[ $TLS -eq 1 ]] && echo https || echo http)://$DOMAIN"
echo "  database: $DB"
if [[ $IP_SITE -eq 1 && $TLS -eq 1 ]]; then
  echo "  No domain: Let's Encrypt issues an IP certificate, valid six days and renewed automatically. The address"
  echo "  must not change (the EVE login and the certificate are tied to it), and port 80 must be reachable."
fi
if [[ $ASSUME_YES -eq 0 ]]; then
  read -r -p "Continue? [y/N] " answer
  [[ "$answer" =~ ^[Yy]$ ]] || exit 1
fi

# --- 1. packages ----------------------------------------------------------------
step "Installing system packages"
if [[ $FAMILY == debian ]]; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -q
  pkgs=(curl ca-certificates build-essential pkg-config python3 python3-venv nginx redis-server supervisor certbot python3-certbot-nginx cron)
  if [[ $DB == postgres ]]; then pkgs+=(postgresql postgresql-client); else pkgs+=(mariadb-server mariadb-client libmariadb-dev); fi
  apt-get install -y -q "${pkgs[@]}"
  REDIS_SERVICE=redis-server
  SUPERVISOR_SERVICE=supervisor
  SUPERVISOR_CONF=/etc/supervisor/conf.d/conduit.conf
  NGINX_CONF=/etc/nginx/sites-available/conduit.conf
else
  dnf install -y -q epel-release 2>/dev/null || dnf install -y -q "https://dl.fedoraproject.org/pub/epel/epel-release-latest-$MAJOR.noarch.rpm"
  pkgs=(curl gcc make pkgconf python3 nginx supervisor certbot python3-certbot-nginx policycoreutils-python-utils cronie)
  if [[ $DB == postgres ]]; then pkgs+=(postgresql-server postgresql); else pkgs+=(mariadb-server mariadb mariadb-connector-c-devel); fi
  # RHEL 10 ships Valkey (a Redis fork, same protocol) instead of Redis.
  if dnf info -q redis >/dev/null 2>&1; then pkgs+=(redis); REDIS_SERVICE=redis; else pkgs+=(valkey); REDIS_SERVICE=valkey; fi
  dnf install -y -q "${pkgs[@]}"
  SUPERVISOR_SERVICE=supervisord
  SUPERVISOR_CONF=/etc/supervisord.d/conduit.ini
  NGINX_CONF=/etc/nginx/conf.d/conduit.conf
fi
systemctl enable --now "$REDIS_SERVICE"

# --- 2. service user and directories ---------------------------------------------
step "Creating the $SERVICE_USER user and directories"
id "$SERVICE_USER" >/dev/null 2>&1 || useradd --system --home-dir "$CONDUIT_HOME" --shell /usr/sbin/nologin "$SERVICE_USER"
install -d -o root -g "$SERVICE_USER" -m 0755 "$CONDUIT_HOME" "$CONDUIT_HOME/releases"
install -d -o root -g "$SERVICE_USER" -m 0750 "$CONDUIT_ETC"
# Root's: Supervisor (as root) opens the service logs here by name, so the service user must not be able to put a
# link in their place. Its group may read them.
install -d -o root -g "$SERVICE_USER" -m 0750 "$CONDUIT_LOG"
install -d -o root -g root -m 0755 "$CONDUIT_WWW" "$CONDUIT_WWW/web" "$CONDUIT_WWW/acme"
install -d -o "$SERVICE_USER" -g "$SERVICE_USER" -m 0755 "$CONDUIT_WWW/static"
# Writable state (the scheduler's bookkeeping) lives outside the code.
install -d -o "$SERVICE_USER" -g "$SERVICE_USER" -m 0750 /var/lib/conduit
install -d -o "$SERVICE_USER" -g "$SERVICE_USER" -m 0750 /var/lib/conduit/updates

RELEASE_DIR="$CONDUIT_HOME/releases/$VERSION"
mkdir -p "$RELEASE_DIR"
cp -a "$RELEASE_SRC/." "$RELEASE_DIR/"
chown -R root:"$SERVICE_USER" "$RELEASE_DIR"
ln -sfn "$RELEASE_DIR" "$CONDUIT_HOME/app"
install -m 0755 "$RELEASE_DIR/deploy/baremetal/conduit" /usr/local/bin/conduit

# --- 3. Python 3.12 and the virtualenv -----------------------------------------------
step "Setting up Python"
# uv gives every supported distro the same Python 3.12, without third-party repos.
python3 -m venv "$CONDUIT_HOME/tools"
"$CONDUIT_HOME/tools/bin/pip" install -q --upgrade pip uv
UV="$CONDUIT_HOME/tools/bin/uv"
UV_PYTHON_INSTALL_DIR="$CONDUIT_HOME/python" "$UV" python install 3.12
UV_PYTHON_INSTALL_DIR="$CONDUIT_HOME/python" "$UV" venv --seed --python 3.12 "$CONDUIT_HOME/venv"
# The venv stays root-owned: the service can run the code but not change it.

# --- 4. database --------------------------------------------------------------------
step "Setting up $DB"
DB_PASSWORD=$(head -c 32 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 32)
if [[ $DB == postgres ]]; then
  if [[ $FAMILY == rhel ]]; then
    [[ -f /var/lib/pgsql/data/PG_VERSION ]] || postgresql-setup --initdb
    # RHEL defaults to "ident" for TCP logins; the app logs in with a password.
    sed -i -E 's/^(host\s+all\s+all\s+(127\.0\.0\.1\/32|::1\/128)\s+)ident/\1scram-sha-256/' /var/lib/pgsql/data/pg_hba.conf
  fi
  systemctl enable --now postgresql
  systemctl reload postgresql
  runuser -u postgres -- psql -v ON_ERROR_STOP=1 -q <<SQL
CREATE USER conduit WITH PASSWORD '$DB_PASSWORD';
CREATE DATABASE conduit OWNER conduit ENCODING 'UTF8';
SQL
  DATABASE_URL="postgres://conduit:$DB_PASSWORD@127.0.0.1:5432/conduit"
else
  systemctl enable --now mariadb
  mariadb -u root <<SQL
CREATE DATABASE conduit CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'conduit'@'localhost' IDENTIFIED BY '$DB_PASSWORD';
CREATE USER 'conduit'@'127.0.0.1' IDENTIFIED BY '$DB_PASSWORD';
GRANT ALL PRIVILEGES ON conduit.* TO 'conduit'@'localhost';
GRANT ALL PRIVILEGES ON conduit.* TO 'conduit'@'127.0.0.1';
FLUSH PRIVILEGES;
SQL
  DATABASE_URL="mysql://conduit:$DB_PASSWORD@127.0.0.1:3306/conduit"
  echo "Tip: run mariadb-secure-installation afterwards to remove test users and databases."
fi

# --- 5. configuration -------------------------------------------------------------------
step "Writing $CONDUIT_ETC/conduit.env"
SECRET_KEY=$(head -c 64 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 60)
TOKEN_KEY=$(head -c 32 /dev/urandom | base64 | tr '+/' '-_')
SCHEME=https
[[ $TLS -eq 1 ]] || SCHEME=http
# Redis gets a password (the app keeps pickled data there): set in its config, printed for REDIS_URL.
CACHE_PASSWORD=$(/usr/local/bin/conduit _cache-password)
umask 027
cat > "$CONDUIT_ETC/conduit.env" <<ENV
# Written by install.sh on $(date -u +%Y-%m-%d). Apply changes with: sudo conduit restart
CONDUIT_SECRET_KEY=$SECRET_KEY
CONDUIT_TOKEN_KEY=$TOKEN_KEY
CONDUIT_SITE_URL=$SCHEME://$DOMAIN
CONDUIT_ALLOWED_HOSTS=$DOMAIN
CONDUIT_STATIC_ROOT=$CONDUIT_WWW/static
DATABASE_URL=$DATABASE_URL
REDIS_URL=redis://:$CACHE_PASSWORD@127.0.0.1:6379/0
# Updates: downloaded here by the website, installed by root's cron job (/etc/cron.d/conduit-update).
CONDUIT_INSTALL_KIND=baremetal
CONDUIT_UPDATES_DIR=/var/lib/conduit/updates
# From https://developers.eveonline.com/applications (callback: $SCHEME://$DOMAIN/sso/callback)
ESI_CLIENT_ID=$ESI_ID
ESI_SECRET_KEY=$ESI_SECRET
ESI_USER_AGENT_CONTACT=$EMAIL
ENV
umask 022
chown root:"$SERVICE_USER" "$CONDUIT_ETC/conduit.env"
chmod 0640 "$CONDUIT_ETC/conduit.env"
grep -v '^\s*#' "$RELEASE_DIR/requirements-plugins.txt" | sed '/^\s*$/d' > "$CONDUIT_ETC/plugins.txt"
chown root:"$SERVICE_USER" "$CONDUIT_ETC/plugins.txt"

# --- 6. application ---------------------------------------------------------------------
step "Installing EvE Conduit $VERSION"
EXTRAS=""
[[ $DB == mariadb ]] && EXTRAS="[mysql]"
(cd "$RELEASE_DIR" && "$CONDUIT_HOME/venv/bin/python" -I -m pip install -q "./backend$EXTRAS")
# Plugins depend on "conduit" by name, and PyPI has an unrelated package called conduit: pin it to the backend just
# installed so pip never fetches that one instead (the conduit script keeps this file up to date on upgrades).
"$CONDUIT_HOME/venv/bin/python" -I -m conduit.plugins.installer constraints > "$CONDUIT_HOME/venv/pip-constraints.txt"
(cd "$RELEASE_DIR" && "$CONDUIT_HOME/venv/bin/python" -I -m pip install -q -c "$CONDUIT_HOME/venv/pip-constraints.txt" -r "$CONDUIT_ETC/plugins.txt")
cp -a "$RELEASE_DIR/web/." "$CONDUIT_WWW/web/"
conduit manage migrate --noinput
conduit manage collectstatic --noinput -v0
SETUP_OUTPUT=$(conduit manage conduit_init)

# --- 7. services ---------------------------------------------------------------------------
step "Configuring Supervisor"
install -m 0644 "$RELEASE_DIR/deploy/baremetal/supervisor/conduit.conf" "$SUPERVISOR_CONF"
systemctl enable --now "$SUPERVISOR_SERVICE"
supervisorctl reread >/dev/null
supervisorctl update
sleep 3
supervisorctl status 'conduit:*' || true

# Installs updates an administrator approved on the website (Administration -> Updates) every two minutes. It does
# nothing until then; see "conduit apply-update".
cat > /etc/cron.d/conduit-update <<'CRON'
# EvE Conduit: install updates approved on the website (Administration -> Updates).
*/2 * * * * root /usr/local/bin/conduit apply-update >/dev/null 2>&1
CRON
chmod 0644 /etc/cron.d/conduit-update
systemctl enable --now cron 2>/dev/null || systemctl enable --now crond 2>/dev/null || true
# ...and starts it within seconds of the request, where systemd is available (cron above is the backup).
/usr/local/bin/conduit setup-updater

step "Configuring nginx"
sed "s/auth\.example\.com/$DOMAIN/g" "$RELEASE_DIR/deploy/baremetal/nginx/conduit.conf" > "$NGINX_CONF"
if [[ $FAMILY == debian ]]; then
  ln -sfn "$NGINX_CONF" /etc/nginx/sites-enabled/conduit.conf
  rm -f /etc/nginx/sites-enabled/default
fi
if command -v getenforce >/dev/null && [[ "$(getenforce)" == Enforcing ]]; then
  # Let nginx reach the app on 127.0.0.1:8000 and serve /var/www/conduit.
  setsebool -P httpd_can_network_connect 1
  restorecon -R "$CONDUIT_WWW"
fi
if command -v firewall-cmd >/dev/null && firewall-cmd --state >/dev/null 2>&1; then
  firewall-cmd -q --permanent --add-service=http --add-service=https && firewall-cmd -q --reload
fi
nginx -t
systemctl enable --now nginx
systemctl reload nginx

if [[ $TLS -eq 1 && $IP_SITE -eq 1 ]]; then
  step "Requesting a Let's Encrypt IP address certificate"
  if ! /usr/local/bin/conduit ip-cert; then
    echo "The certificate request failed (is port 80 open to the internet, and is $DOMAIN this server's public address?)."
    echo "Fix that, then run: sudo conduit ip-cert"
  fi
elif [[ $TLS -eq 1 ]]; then
  step "Requesting a Let's Encrypt certificate"
  if ! certbot --nginx -d "$DOMAIN" -m "$EMAIL" --agree-tos --non-interactive --redirect; then
    echo "certbot failed (is DNS for $DOMAIN pointing here and port 80 open?)."
    echo "Fix that, then run: sudo certbot --nginx -d $DOMAIN"
  fi
fi

# --- done ---------------------------------------------------------------------------------
step "EvE Conduit $VERSION is installed"
echo "$SETUP_OUTPUT" | grep -iE "setup code|ESI_CLIENT" || true
cat <<DONE

Next steps:
  1. Create an EVE application at https://developers.eveonline.com/applications
     with callback URL: $SCHEME://$DOMAIN/sso/callback
  2. Open $SCHEME://$DOMAIN. The setup wizard asks for its Client ID and Secret Key and the setup code above.
  3. Sign in with your main character: you become the administrator.

Day to day: sudo conduit status | logs | backup | upgrade <release.tar.gz>
DONE
