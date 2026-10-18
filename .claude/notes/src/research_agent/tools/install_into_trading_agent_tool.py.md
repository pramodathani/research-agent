# tools/install_into_trading_agent_tool.py

The gateway runs trading-agent's own `packages install --replace <folder>` from trading-agent's folder, so the package lands exactly as one the user installs by hand, and a later monthly refresh can replace it. It needs the Hand-off gate passed and is asked about every time (plan: "Installing a package into trading-agent: approval card every time"). Installing places no orders.
