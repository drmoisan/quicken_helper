"""Order source adapters for retailer session captures and receipts.

The subpackages turn a source's input (captured retailer payloads, receipt
text) into ``Order`` objects of ``quicken_helper.orders.model`` through the
``OrderSourceAdapter`` protocol. This package module imports nothing, so
importing a single adapter module does not load the others.
"""
