#!/bin/sh
set -u

folder=/locations

while true; do
	month=$(date -u +%Y-%m)
	for kind in city asn; do
		if [ "$(cat "$folder/$kind.month" 2>/dev/null)" != "$month" ]; then
			address="https://download.db-ip.com/free/dbip-$kind-lite-$month.mmdb.gz"
			if curl --fail --silent --show-error --location --output "$folder/$kind.mmdb.gz" "$address"; then
				gunzip -c "$folder/$kind.mmdb.gz" > "$folder/$kind.mmdb.new" \
					&& mv "$folder/$kind.mmdb.new" "$folder/$kind.mmdb" \
					&& echo "$month" > "$folder/$kind.month"
				rm -f "$folder/$kind.mmdb.gz"
			fi
		fi
	done
	sleep 86400
done
