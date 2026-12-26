#!/usr/bin/env bash
# Installs Moodle + the SEB Server plugin on first start, then runs Apache.
# Progress is written to /state/moodle-setup.log so that './run.sh logs moodle'
# shows what happens.
set -euo pipefail

WWW=/var/www/html
DATA=/var/www/moodledata
STATE=/state
LOG="$STATE/moodle-setup.log"
mkdir -p "$STATE" "$DATA"
log() { echo "[$(date +%H:%M:%S)] $*" | tee -a "$LOG"; }

# Moodle 5.1+ serves from /public, older from the root. The settings of Apache are part of the container and not of the
# volumes, so they are written at every start: "./run.sh down" removes the container.
configure_apache() {
  if [ -d "$WWW/public" ]; then DOCROOT="$WWW/public"; else DOCROOT="$WWW"; fi
  sed -ri "s#DocumentRoot .*#DocumentRoot $DOCROOT#" /etc/apache2/sites-available/000-default.conf
  grep -q "Directory $DOCROOT>" /etc/apache2/apache2.conf || cat >> /etc/apache2/apache2.conf <<APACHE
<Directory $DOCROOT>
  AllowOverride All
  Require all granted
</Directory>
APACHE
}

if [ ! -f "$STATE/moodle-ready" ]; then
  rm -f "$STATE/moodle-ready"
  log "First start: installing Moodle ($MOODLE_BRANCH). This takes several minutes."

  if [ ! -f "$WWW/admin/cli/install.php" ]; then
    find "$WWW" -mindepth 1 -delete 2>/dev/null || true
    git clone --depth 1 --branch "$MOODLE_BRANCH" https://github.com/moodle/moodle.git "$WWW"
  fi

  configure_apache
  PLUGIN_PARENT="$DOCROOT/mod/quiz/accessrule"
  log "Document root: $DOCROOT"

  if [ ! -d "$WWW/vendor" ]; then
    log "Installing PHP dependencies (composer)"
    # With the development packages: the question generators of Moodle need PHPUnit.
    (cd "$WWW" && composer install --optimize-autoloader --no-interaction)
  fi

  if [ ! -d "$PLUGIN_PARENT/sebserver" ]; then
    log "Installing SEB Server plugin from $SEBSERVER_PLUGIN_REPO ($SEBSERVER_PLUGIN_REF)"
    git clone --depth 1 --branch "$SEBSERVER_PLUGIN_REF" "$SEBSERVER_PLUGIN_REPO" "$PLUGIN_PARENT/sebserver"
  fi

  chown -R www-data:www-data "$DATA"
  chmod -R 0775 "$DATA"

  if [ ! -f "$WWW/config.php" ]; then
    log "Running the Moodle installer"
    php "$WWW/admin/cli/install.php" \
      --lang=en --wwwroot="$MOODLE_WWWROOT" --dataroot="$DATA" \
      --dbtype=pgsql --dbhost="$DB_HOST" --dbname=moodle --dbuser=moodle --dbpass=moodle-db-pass \
      --fullname="SEB E2E Moodle" --shortname="E2E" \
      --adminuser=admin --adminpass="$MOODLE_ADMIN_PASSWORD" --adminemail=admin@example.test \
      --agree-license --non-interactive
    # Browsers come through the HTTPS proxy, SEB Server and the tests directly over HTTP.
    sed -i "s#^require_once.*setup.php.*#\$CFG->sslproxy = true;\n\$CFG->reverseproxy = true;\n&#" "$WWW/config.php"
    # The installer runs as root and keeps the file to itself, but Apache has to read it.
    chown www-data:www-data "$WWW/config.php"
  else
    log "config.php exists; upgrading database"
    php "$WWW/admin/cli/upgrade.php" --non-interactive || true
  fi

  # Moodle refuses to call hosts like host.docker.internal (private network) unless allowed.
  # Needed because the SEB Server plugin talks to SEB Server from Moodle.
  php "$WWW/admin/cli/cfg.php" --name=curlsecurityblockedhosts --set="" || true
  php "$WWW/admin/cli/cfg.php" --name=curlsecurityallowedport --set="$(printf '80\n443\n8443\n8080\n8000\n%s' "${SEBSERVER_PORT:-8080}")" || true

  log "Provisioning users, course, quiz and web service"
  php /opt/provision.php 2>&1 | tee -a "$LOG"

  chown -R www-data:www-data "$DATA"
  touch "$STATE/moodle-ready"
  log "Moodle is ready."
else
  configure_apache
fi

exec "$@"
