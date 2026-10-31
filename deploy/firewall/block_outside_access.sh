#!/usr/bin/env bash
set -euo pipefail

home_network=192.168.1.0/24
website_address=192.168.1.2
outside_interface=eno1
after_rules=/etc/ufw/after.rules
marker_begin='# BEGIN research-agent outside access'
marker_end='# END research-agent outside access'

if [ "$(id -u)" -ne 0 ]; then
	echo "Run this with sudo: sudo $0" >&2
	exit 1
fi

backup_folder="/etc/ufw/backup-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$backup_folder"
cp -a /etc/ufw/*.rules "$backup_folder/"
echo "Saved the current rules in $backup_folder"
echo
echo "Rules before the change:"
ufw status numbered
echo

ufw allow in on tailscale0 comment 'Tailscale devices'
ufw allow from "$home_network" comment 'home network'
ufw allow 41641/udp comment 'Tailscale direct connections'
echo

open_rules=$(ufw status numbered \
	| sed -E 's/ *#.*$//; s/[[:space:]]+$//' \
	| grep -E '^\[ *[0-9]+\]' \
	| grep -E 'ALLOW|LIMIT' \
	| grep -E 'Anywhere( \(v6\))?$' \
	| grep -v 'on tailscale0' \
	| grep -v -E '^\[ *[0-9]+\] (41641/udp|80/tcp|443/tcp)' \
	| sed -E 's/^\[ *([0-9]+)\].*/\1/' \
	| sort -rn \
	|| true)

if [ -z "$open_rules" ]; then
	echo "No rule lets the whole internet in."
else
	echo "These rules let the whole internet in. ufw asks before deleting each one; answer y to delete it."
	for number in $open_rules; do
		ufw status numbered | grep -E "^\[ *$number\]"
		ufw delete "$number" < /dev/tty
	done
fi
echo

temporary_rules=$(mktemp)
sed "/^$marker_begin\$/,/^$marker_end\$/d" "$after_rules" > "$temporary_rules"
cat >> "$temporary_rules" <<RULES
$marker_begin
*filter
:DOCKER-USER - [0:0]
-A DOCKER-USER -i $outside_interface -m conntrack --ctstate RELATED,ESTABLISHED -j RETURN
-A DOCKER-USER -i $outside_interface -s $home_network -j RETURN
-A DOCKER-USER -i $outside_interface -p tcp -m conntrack --ctorigdst $website_address --ctorigdstport 80 -j RETURN
-A DOCKER-USER -i $outside_interface -p tcp -m conntrack --ctorigdst $website_address --ctorigdstport 443 -j RETURN
-A DOCKER-USER -i $outside_interface -j DROP
COMMIT
$marker_end
RULES
install -m 640 -o root -g root "$temporary_rules" "$after_rules"
rm -f "$temporary_rules"
echo "Wrote the Docker rules into $after_rules"

ufw reload
echo
echo "Rules after the change:"
ufw status verbose
echo
echo "Docker rules now in force:"
iptables -S DOCKER-USER
