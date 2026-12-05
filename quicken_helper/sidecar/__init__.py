"""Python sidecar of the desktop interface: JSON-RPC 2.0 over standard streams.

The sidecar is started with ``python -m quicken_helper.sidecar``. It reads
newline-delimited JSON-RPC requests from standard input, writes responses and
notifications to standard output, and writes log output to standard error
(epic decisions D1 and D5). The protocol is version ``PROTOCOL_VERSION`` of
the contract under ``contracts/sidecar-protocol/v1/``.

Modules:
    framing: message reader and writer, error codes, and message builders.
    payloads: typed param readers and payload serializers.
    tasks: long-running task registry, progress notifications, and outcomes.
    context: injected services, session state, and the handler context.
    handlers_session: loads, conversion, and save.
    handlers_match: transaction and category matching.
    handlers_settings: settings read and update, and storage status.
    payloads_orders: param readers and serializers of the orders methods.
    handlers_orders: order listing and detail, and order matching.
    foundation_services: lazy settings, credential, and storage services.
    dispatcher: envelope validation, method table, and control methods.
    __main__: the process entry point and read loop.

Importing the package reads the installed distribution version and has no
other effect.
"""

from __future__ import annotations

from importlib.metadata import version

# Protocol version reported by system.handshake (epic decision D3).
PROTOCOL_VERSION: str = "1.0"

# Version of the installed quicken-helper distribution.
SIDECAR_VERSION: str = version("quicken-helper")
