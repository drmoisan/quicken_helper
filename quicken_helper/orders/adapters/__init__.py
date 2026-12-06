"""Retailer order source adapters.

Each subpackage implements ``quicken_helper.orders.adapter.OrderSourceAdapter``
for one retailer source (retailer session captures, receipts, or an export)
and turns that source's input into ``Order`` objects of
``quicken_helper.orders.model``. This package module imports nothing, so
importing a single adapter module does not load the others.
"""
