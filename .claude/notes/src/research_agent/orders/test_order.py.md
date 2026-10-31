# orders/test_order.py

## Why test orders exist

The user's original request: no real orders except for testing, behind approval gates. The plan: "Dry run by default; a real order needs an approval card that shows the order in full, with a configured maximum value per order and per day, and no 'always allow'."

## Choices

- Cash equities only (`segment` fixed to equities, `cnc` or `mis`), because a test order checks that a study's portfolio can be traded, and derivatives would need margin and lot checks.
- An order is valued at its limit price, or the last price for a market order; an order that cannot be valued is refused.
- The limits default to Rs 2,000 per order and Rs 5,000 per India day, across all Research Analysts, from [test_orders]. They were chosen as small defaults; the user can change them.
- Every order carries the tag RESEARCHTEST, so it is recognisable in the broker's order book.
- The dry run uses tradingmachine's own `dry_run=True`, which asks UBI to build the broker's request without sending it.
