# tools/place_test_order_tool.py

The approval card shows the order in full, its value, today's total and UBI's dry run of it, as the plan requires. The limits are checked when the card is made and again when the approved call runs, because another analyst's order may have used up the day's limit meanwhile. An order whose outcome UBI cannot confirm is reported as possibly sent, so the analyst checks the order book before retrying.
