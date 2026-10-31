#!/bin/sh
set -u

log_file=/var/log/website/access.log
report_folder=/report
database_folder=/var/lib/goaccess

while true; do
	if [ -s "$log_file" ]; then
		set --
		for database in /locations/city.mmdb /locations/asn.mmdb; do
			if [ -s "$database" ]; then
				set -- "$@" "--geoip-database=$database"
			fi
		done
		if goaccess "$log_file" \
			--log-format=CADDY \
			--persist \
			--restore \
			--db-path="$database_folder" \
			--ignore-crawlers \
			--exclude-ip=10.0.0.0-10.255.255.255 \
			--exclude-ip=172.16.0.0-172.31.255.255 \
			--exclude-ip=192.168.0.0-192.168.255.255 \
			--exclude-ip=100.64.0.0-100.127.255.255 \
			--exclude-ip=127.0.0.1 \
			--html-report-title="Visitors to ${WEBSITE_DOMAIN}" \
			--tz=Asia/Kolkata \
			--no-progress \
			"$@" \
			-o "$report_folder/next.html"; then
			mv "$report_folder/next.html" "$report_folder/index.html"
		fi
	fi
	sleep "${REPORT_INTERVAL_SECONDS:-600}"
done
