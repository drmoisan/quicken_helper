"""Automatic item categorization (epic decision E8).

The package applies, in order, manual corrections, learned rules, the date
rules, and the Claude API to the items of matched retailer orders, and records
token usage and cost. This module imports nothing, so that any submodule can be
imported on its own (``quicken_helper.settings.model`` imports
``quicken_helper.categorization.settings``).
"""
