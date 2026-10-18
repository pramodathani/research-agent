# skill_commands.py

`research-agent skills list` prints, per analyst, each usable skill with its origin and each hidden skill with what it needs. It checks needs against the variables the sandbox would pass, built from `[sandbox] passed_environment`, exactly as the running analysts do. `skills import` prints one line per skill folder found, and exits with status 1 if any was invalid.
