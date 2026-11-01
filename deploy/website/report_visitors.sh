#!/bin/sh
set -u

log_file=/var/log/website/access.log
report_folder=/report
database_folder=/var/lib/goaccess
style_file=/visitor_report.css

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
			--html-prefs='{"theme":"bright","layout":"horizontal","perPage":7}' \
			--tz=Asia/Kolkata \
			--no-progress \
			"$@" \
			-o "$report_folder/next.html"; then
			if [ -s "$style_file" ]; then
				awk -v style_file="$style_file" '
					!inserted && index($0, "</head>") > 0 {
						position = index($0, "</head>")
						printf "%s<style>\n", substr($0, 1, position - 1)
						while ((getline style_line < style_file) > 0) {
							print style_line
						}
						close(style_file)
						printf "</style>%s\n", substr($0, position)
						inserted = 1
						next
					}
					{
						print
					}
				' "$report_folder/next.html" > "$report_folder/styled.html" &&
					mv "$report_folder/styled.html" "$report_folder/next.html"
			fi
			mv "$report_folder/next.html" "$report_folder/index.html"
		fi
	fi
	sleep "${REPORT_INTERVAL_SECONDS:-600}"
done
