"""The Amazon account-data export ("Request Your Data") order source.

The modules split the work as follows: ``source`` reads the CSV entries of a
ZIP archive or an extracted folder, ``columns`` classifies each CSV by its
header, ``parsing`` turns cells into exact values, ``mapper`` groups rows into
order drafts, ``charges`` derives the per-shipment charges, and ``returns``
links return requests and refunds and constructs the final orders.
"""
