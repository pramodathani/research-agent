# deploy/website/finish_report.awk

`report_visitors.sh` runs this program on every report GoAccess writes, before renaming the report into place. It takes two variables, `style_file` and `pages_file`, and either may be empty.

1. It inserts the contents of `style_file` in a `<style>` element just before `</head>`.
2. It inserts the contents of `pages_file`, the row of page chips, just after the `<div class='report-title'>…</div>` element in the page header, so the stylesheet can place the chips under the title.

GoAccess 1.9.3 writes the whole report as a single line with no newline, so both insertions can happen in the same record. The program therefore works through the line in order: it cuts at `</head>`, then looks for the title in what is left. Files are read with `getline`, so backslashes in the CSS are not treated as escapes, and nothing from the page is used as a `printf` format.

The program runs in busybox `awk` inside the `allinurl/goaccess:1.9.3` image. The file paths passed with `-v` contain no backslashes, so `awk`'s escape processing of `-v` values does not change them, and busybox handles the 800 KB line without trouble.
