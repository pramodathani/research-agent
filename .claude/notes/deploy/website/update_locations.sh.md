# deploy/website/update_locations.sh

DB-IP publishes its free City Lite and ASN Lite databases at the start of each month, named by the month. The loop checks once a day and downloads a month's files only once, recording the month in `<kind>.month`; a download that fails, such as early on the 1st before the file exists, is tried again the next day. The file is unpacked to `.new` and renamed, so GoAccess never opens half a database. The two files are about 127 MB and 10 MB.
