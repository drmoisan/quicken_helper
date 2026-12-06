"""Receipt parsing: lossless lines, amounts, quantities, and reconciliation.

The modules apply the receipt grammar of the feature specification (rules R1
to R9) to receipt text. Every amount is a ``decimal.Decimal`` built from the
matched text. This package module imports nothing.
"""
