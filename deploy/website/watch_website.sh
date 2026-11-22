#!/bin/sh
set -u

cd "$(dirname "$0")/../.." || exit 1

address=$(sed -n 's/^RESEARCH_AGENT_WEBSITE_ADDRESS=//p' .env 2>/dev/null | tail -n 1)
address=${address:-192.168.1.2}

if [ -z "$(docker compose ps --status running --quiet website)" ]; then
	exit 0
fi

status=$(curl --silent --output /dev/null --write-out '%{http_code}' --max-time 10 "http://$address/")

if [ "$status" = "000" ]; then
	echo "The website container is running but nothing answered on http://$address/, so it is being recreated."
	docker compose up -d --force-recreate website
fi
