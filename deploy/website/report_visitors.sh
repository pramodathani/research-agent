#!/bin/sh
set -u

log_folder=/var/log/website
log_file=$log_folder/access.log
report_folder=/report
pages_folder=$report_folder/pages
work_folder=/tmp/visitor_report
database_folder=/var/lib/goaccess
papers_folder=/website/papers
style_file=/visitor_report.css
finish_program=/finish_report.awk

location_options() {
	local database
	for database in /locations/city.mmdb /locations/asn.mmdb; do
		if [ -s "$database" ]; then
			printf -- '--geoip-database=%s\n' "$database"
		fi
	done
}

run_goaccess() {
	local input_file=$1
	local output_file=$2
	local title=$3
	shift 3
	goaccess "$input_file" \
		--log-format=CADDY \
		--ignore-crawlers \
		--exclude-ip=10.0.0.0-10.255.255.255 \
		--exclude-ip=172.16.0.0-172.31.255.255 \
		--exclude-ip=192.168.0.0-192.168.255.255 \
		--exclude-ip=100.64.0.0-100.127.255.255 \
		--exclude-ip=127.0.0.1 \
		--html-report-title="$title" \
		--html-prefs='{"theme":"bright","layout":"horizontal","perPage":7}' \
		--tz=Asia/Kolkata \
		--no-progress \
		$(location_options) \
		"$@" \
		-o "$output_file"
}

read_all_logs() {
	local file
	for file in "$log_folder"/access*.log*; do
		[ -s "$file" ] || continue
		case "$file" in
			*.gz)
				zcat "$file"
				;;
			*)
				cat "$file"
				;;
		esac
	done
}

page_title() {
	local page=$1
	local title
	if [ "$page" = home ]; then
		echo 'Home page'
		return
	fi
	title=$(sed -n 's:.*<title>\([^<]*\)</title>.*:\1:p' "$papers_folder/$page/index.html" 2>/dev/null | head -n 1 | tr -d "<>'\"")
	if [ -n "$title" ]; then
		echo "$title"
	else
		echo "$page"
	fi
}

collect_page_logs() {
	local folder page file
	rm -rf "$work_folder"
	mkdir -p "$work_folder/logs"
	read_all_logs > "$work_folder/all.log"
	grep -E '"uri":"/(index\.html)?(\?[^"]*)?"' "$work_folder/all.log" > "$work_folder/logs/home.log"
	for folder in "$papers_folder"/*/; do
		[ -d "$folder" ] || continue
		page=$(basename "$folder")
		case "$page" in
			'' | home | *[!a-z0-9-]* | -* | *- | *--*)
				continue
				;;
		esac
		grep -F "\"uri\":\"/papers/$page/" "$work_folder/all.log" > "$work_folder/logs/$page.log"
	done
	for file in "$work_folder"/logs/*.log; do
		[ -s "$file" ] || rm -f "$file"
	done
	rm -f "$work_folder/all.log"
}

page_names() {
	local file page
	if [ -s "$work_folder/logs/home.log" ]; then
		echo home
	fi
	for file in "$work_folder"/logs/*.log; do
		[ -e "$file" ] || continue
		page=$(basename "$file" .log)
		if [ "$page" != home ]; then
			echo "$page"
		fi
	done
}

write_page_links() {
	local current=$1
	local prefix=$2
	local output_file=$3
	local page title label
	{
		printf "<div class='report-pages' role='navigation' aria-label='Pages'>"
		if [ "$current" = all ]; then
			printf "<a class='report-page selected' aria-current='page' href='%s'>All pages</a>" "${prefix:-./}"
		else
			printf "<a class='report-page' href='%s'>All pages</a>" "$prefix"
		fi
		for page in $(page_names); do
			title=$(page_title "$page")
			label=${title%%:*}
			if [ "$page" = "$current" ]; then
				printf "<a class='report-page selected' aria-current='page' href='%s%s/' title='%s'>%s</a>" "$prefix" "$page" "$title" "$label"
			else
				printf "<a class='report-page' href='%s%s/' title='%s'>%s</a>" "$prefix" "$page" "$title" "$label"
			fi
		done
		printf '</div>'
	} > "$output_file"
}

finish_and_publish() {
	local draft_file=$1
	local links_file=$2
	local final_file=$3
	local style=
	if [ -s "$style_file" ]; then
		style=$style_file
	fi
	if awk -v style_file="$style" -v pages_file="$links_file" -f "$finish_program" "$draft_file" > "$draft_file.finished.html"; then
		mv "$draft_file.finished.html" "$draft_file"
	else
		rm -f "$draft_file.finished.html"
	fi
	mv "$draft_file" "$final_file"
}

build_site_report() {
	write_page_links all '' "$work_folder/links-all.html"
	if run_goaccess "$log_file" "$report_folder/next.html" "Visitors to ${WEBSITE_DOMAIN}" \
		--persist \
		--restore \
		--db-path="$database_folder"; then
		finish_and_publish "$report_folder/next.html" "$work_folder/links-all.html" "$report_folder/index.html"
	fi
}

build_page_reports() {
	local page title file
	mkdir -p "$pages_folder"
	for page in $(page_names); do
		title=$(page_title "$page")
		write_page_links "$page" '../' "$work_folder/links-$page.html"
		if run_goaccess "$work_folder/logs/$page.log" "$pages_folder/next-$page.html" "Visitors to $title"; then
			finish_and_publish "$pages_folder/next-$page.html" "$work_folder/links-$page.html" "$pages_folder/$page.html"
		fi
	done
	for file in "$pages_folder"/*.html; do
		[ -e "$file" ] || continue
		page=$(basename "$file" .html)
		if [ ! -s "$work_folder/logs/$page.log" ]; then
			rm -f "$file"
		fi
	done
}

while true; do
	if [ -s "$log_file" ]; then
		collect_page_logs
		build_site_report
		build_page_reports
	fi
	sleep "${REPORT_INTERVAL_SECONDS:-600}"
done
