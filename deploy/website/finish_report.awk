function read_file(path,    text, row) {
	text = ""
	if (path == "") {
		return text
	}
	while ((getline row < path) > 0) {
		text = text row "\n"
	}
	close(path)
	return text
}

{
	line = $0
	output = ""
	if (!style_done && style_file != "") {
		position = index(line, "</head>")
		if (position > 0) {
			output = output substr(line, 1, position - 1) "<style>\n" read_file(style_file) "</style>"
			line = substr(line, position)
			style_done = 1
		}
	}
	if (!pages_done && pages_file != "") {
		start = index(line, "<div class='report-title'>")
		if (start > 0) {
			finish = index(substr(line, start), "</div>")
			if (finish > 0) {
				cut = start + finish + length("</div>") - 2
				output = output substr(line, 1, cut) read_file(pages_file)
				line = substr(line, cut + 1)
				pages_done = 1
			}
		}
	}
	print output line
}
