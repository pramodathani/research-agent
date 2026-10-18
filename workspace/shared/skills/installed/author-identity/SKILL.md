---
name: author-identity
description: The user's author details and exactly how to show them in a study's pyproject.toml, CITATION.cff, README and companion page. Use it whenever writing anything that names the author.
---

# Author identity

The user publishes research as **Pramod Athani**. The table below gives each detail and how to show it.

| Detail | Value | How it is shown |
|---|---|---|
| Email | pramod.athani@gmail.com | A `mailto:` link; also the author email in `pyproject.toml` |
| ORCID iD | 0009-0002-0270-7045 | "ORCID 0009-0002-0270-7045", linking to https://orcid.org/0009-0002-0270-7045 |
| SSRN author ID | 13497529 | "SSRN 13497529", linking to https://papers.ssrn.com/sol3/cf_dev/AbsByAuth.cfm?per_id=13497529 |
| LinkedIn | https://www.linkedin.com/in/pramod-athani-b65b922a/ | A "LinkedIn" link; in `CITATION.cff` it goes under `website:`, which has no LinkedIn field |
| GitHub | pramodathani | Repositories under github.com/pramodathani |

On a companion page, the author line goes centred under the name, in this order: email · ORCID · SSRN · LinkedIn.

Never publish the private SSRN dashboard address, which starts `hq.ssrn.com`, nor any account, broker or holdings detail.

Two things are not decided yet: an affiliation line, and whether to acknowledge AI assistance. Ask the user with `ask_user` before adding either.

## CITATION.cff

```yaml
cff-version: 1.2.0
message: "If you use this replication, please cite it as below, and cite the original paper."
title: "<study title>"
authors:
  - family-names: Athani
    given-names: Pramod
    email: pramod.athani@gmail.com
    orcid: "https://orcid.org/0009-0002-0270-7045"
    website: "https://www.linkedin.com/in/pramod-athani-b65b922a/"
repository-code: "https://github.com/pramodathani/<repository>"
license: MIT
version: 0.1.0
date-released: <YYYY-MM-DD>
references:
  - type: article
    authors:
      - family-names: <author>
        given-names: <author>
    title: "<the paper's title>"
    journal: "<journal>"
    volume: <volume>
    issue: <issue>
    start: <first page>
    end: <last page>
    year: <year>
    doi: "<doi>"
```

## pyproject.toml

```toml
authors = [
    { name = "Pramod Athani", email = "pramod.athani@gmail.com" },
]
license = "MIT"
```
