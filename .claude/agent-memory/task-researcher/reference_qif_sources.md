---
name: reference-qif-sources
description: Which QIF/Quicken documentation URLs WebFetch can and cannot reach, for QIF field research
metadata:
  type: reference
---

quicken.com support pages and community.quicken.com return HTTP 403 to WebFetch; DuckDuckGo serves a bot challenge and Bing results are not useful for Quicken field limits.

Reachable QIF sources: Wikipedia "Quicken_Interchange_Format", the W3C mirror `w3.org/2000/10/swap/pim/qif-doc/QIF-doc.htm`, `respmech.com/mym2qifw/qif_new.htm`, and quiffen source on raw.githubusercontent.com. None of them documents Quicken tags or a memo length limit (checked 2026-12-03); treat those as unverified and route confirmation to the owner's QIF import test.
