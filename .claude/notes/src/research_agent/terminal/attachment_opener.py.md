# attachment_opener.py

The web page opens a Research Analyst's file in a new browser tab. A terminal cannot show a PDF or a spreadsheet, so the file is saved under `~/.local/state/research-agent/downloads` and handed to `xdg-open`, which starts the desktop's default program. The process is started in its own session with its output discarded, so it neither blocks nor writes over the Textual screen. File names are reduced to safe characters because they come from the Research Analyst.
