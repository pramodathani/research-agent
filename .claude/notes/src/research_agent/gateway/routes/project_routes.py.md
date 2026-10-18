# gateway/routes/project_routes.py

The Projects page needs, in one request, the stage list (so the page does not hard-code it), every project analyst's stage and history, and whether a gate card is waiting. Analysts without a stage, such as general, are left out. Retired analysts are included so the page can show where their project stopped.

Setting a stage is a POST under /api/projects rather than /api/analysts because /api/analysts/{name}/... belongs to the analyst routes' running-analyst actions.
