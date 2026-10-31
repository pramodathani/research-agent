# gateway/routes/project_routes.py

The Projects page needs, in one request, the stage list (so the page does not hard-code it), every project Research Analyst's stage and history, and whether a gate card is waiting. Research Analysts without a stage, such as general, are left out. Retired Research Analysts are included so the page can show where their project stopped.

Setting a stage is a POST under /api/projects rather than /api/research-analysts because /api/research-analysts/{name}/... belongs to the Research Analyst routes' running-research-analyst actions.
