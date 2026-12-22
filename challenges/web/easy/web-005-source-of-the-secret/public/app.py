"""Legacy maintenance page module (simulation only).

The public page only shows a maintenance banner. The old debug endpoint used
build_flag() to assemble its diagnostic value. The endpoint is no longer served,
but this module was left in the deployment archive.
"""

from __future__ import annotations

HEX_CHUNKS = (
    "4c4b537b726561645f7468655f636f64655f6e6f745f",
    "6a7573745f7468655f706167657d",
)

MAINTENANCE_BANNER = "Sistem sedang dalam pemeliharaan. Kembali lagi nanti."


def _decode(chunk: str) -> str:
    return bytes.fromhex(chunk).decode("utf-8")


def build_flag() -> str:
    """Return the diagnostic value assembled from the legacy chunks."""
    return "".join(_decode(chunk) for chunk in HEX_CHUNKS)


def render_banner() -> str:
    return f"<html><body><h1>{MAINTENANCE_BANNER}</h1></body></html>"


if __name__ == "__main__":
    print(render_banner())
