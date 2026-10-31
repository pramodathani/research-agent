# orders/test_order_ledger.py

The daily limit needs to know what was already spent today, across all Research Analysts and gateway restarts, so real orders are appended to workspace/shared/test_orders.jsonl after UBI answers. Dry runs are not recorded, because they spend nothing.
