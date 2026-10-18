# browser_screenshot_tool.py

The screenshot is returned to the model as a PNG `MessageImage`, and its path relative to the analyst folder is returned as `picture_analyst_path` so the web page shows it in the tool's card. Playwright already saves it under `scratch/screenshots/`, inside the analyst folder, so the pictures route can serve it without making a copy.
