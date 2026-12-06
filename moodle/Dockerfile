# Moodle 5.x built from the official source at start-up (so MOODLE_BRANCH can change).
FROM moodlehq/moodle-php-apache:8.3
RUN apt-get update && apt-get install -y --no-install-recommends git unzip curl && rm -rf /var/lib/apt/lists/*
COPY --from=composer:2 /usr/bin/composer /usr/local/bin/composer
COPY entrypoint.sh /usr/local/bin/sebe2e-entrypoint
COPY provision.php /opt/provision.php
RUN chmod +x /usr/local/bin/sebe2e-entrypoint
ENTRYPOINT ["sebe2e-entrypoint"]
CMD ["apache2-foreground"]
