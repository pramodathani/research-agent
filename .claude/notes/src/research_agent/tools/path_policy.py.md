# path_policy.py

The file tools follow the user's decision that a desk may edit only its own notes and memory. Relative paths start at the desk's folder, so `Memory.md` and `notes/x.md` mean the desk's own files. Every path is resolved before it is checked, so `notes/../../TradingRules.md` and a link inside `notes/` pointing at the user's file are both refused; tests cover both. The tests still use the name of TradingRules.md, the rules file before 2026-10-18, as the user's file to attack; the name does not matter to the check.

Reading is allowed anywhere except the same secrets the bash sandbox hides, because the terminal can already read the rest of the filesystem; refusing reads that the terminal allows would only make the tools inconsistent.
