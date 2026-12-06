---
name: price-source-fetchability
description: Which public grocery price docs WebFetch can read (BLS yes, Kroger developer portal no) for grocery baseline research
metadata:
  type: reference
---

- BLS pages (api_faqs, api_signature_v2, termsOfService, cpi/factsheets/average-prices) and the flat file `download.bls.gov/pub/time.series/ap/ap.item` (item codes with units) are readable through WebFetch (verified 2026-12-03, issue #70).
- developer.kroger.com pages (quick-start, product API reference, terms) are client-rendered and return empty content; pypi.org project pages also returned no content. Only unofficial GitHub READMEs (raw.githubusercontent.com) gave Kroger facts, so treat them as secondary.

**How to apply:** for later price-source research (epic #62 child 8 or follow-ups), go straight to the BLS flat files and mark any Kroger claim as unverified-primary.
