# publishing/secret_scanner.py

Findings name the kind of secret and where it was, never the value, because they appear on approval cards, in Telegram and in the Research Analyst's conversation.

The exact secret values come from SecretRedactor (research-agent's own tokens and tradingmachine's passwords). Its token "shapes" are not used here, because they match ordinary code such as `token=self._token`; the scanner has its own stricter shapes instead. `hq.ssrn.com` is included because the user's private SSRN dashboard address must never be published (author-identity memory).
