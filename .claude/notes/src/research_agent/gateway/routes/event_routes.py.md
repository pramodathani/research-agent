# event_routes.py

The handler races the next event against the client hanging up. The first version only waited for events, and the live test on 2026-10-16 showed the problem: a client that disconnected was only noticed when the next event was sent, so on a quiet bus its handler and subscription stayed alive forever, and the stuck handler also stopped the server from shutting down gracefully. `test_closed_event_stream_releases_its_subscription` guards against this coming back.

## Analyst filter (milestone 17)

A client can add `analyst=<name>` to receive one analyst's events only. Events that belong to no analyst are always sent, because every analyst's page needs to know about them. (In trading-agent the examples were account status and the kill switch, both removed on 2026-10-18.) The filter runs in the handler rather than in the bus, so the bus stays simple and every subscriber still costs one queue. The live test on 2026-10-17, in trading-agent, sent `/status` to the scalper and the intraday analyst with the stream filtered to intraday, and only intraday's four events arrived.
