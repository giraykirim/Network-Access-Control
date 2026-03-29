FROM freeradius/freeradius-server:latest-3.2

# Custom REST config and default sites
COPY mods-enabled-rest /etc/raddb/mods-enabled/rest
COPY sites-enabled-default /etc/raddb/sites-enabled/default
COPY clients.conf /etc/raddb/clients.conf

# Set permissions skipped as default COPY works for config reads
