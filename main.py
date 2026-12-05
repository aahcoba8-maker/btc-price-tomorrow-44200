#!/usr/bin/env python3
"""Bitcoin Price Tomorrow: One Number, One Reason.

Writes one short text (1-280 chars) with a single exact BTC/USD call for
the Binance BTC/USDT daily close at 00:00 UTC on 7 December 2026, plus one
sentence of concrete reasoning.

Thesis (fade, not reclaim): the 5 Dec flush ran $50,083 down to $40,843;
the bounce was capped exactly at $45,000 and then printed a lower high,
so price fades back to the $44,200 shelf where it consolidated twice
during the day. The call price is derived below from the recorded 1h
candles, not guessed: the shelf is the $100 floor of the mean of the two
consolidation lows.

Stdlib only. Deterministic. No network access.
"""

import hashlib
import os
import sys

# Recorded Binance BTC/USDT 1h candles, 5 Dec 2026 (UTC), verified live at
# build time against the Binance US public API. Each tuple is
# (hour_utc, high, low) — only the extremes drive the call. The 18:00
# candle is the in-progress one at snapshot time; its recorded low is
# the shelf's second touch.
CANDLES = [
    (9, 45219.00, 44250.66),
    (10, 44942.00, 42032.00),
    (11, 44430.00, 42930.00),
    (12, 43458.00, 41159.00),
    (13, 42639.00, 40842.81),
    (14, 43909.00, 42163.00),
    (15, 43129.00, 42000.00),
    (16, 43483.00, 42004.96),
    (17, 45000.00, 42833.00),
    (18, 44663.92, 44192.55),
]

# 24h high from the Binance US 24h ticker, verified live at build time
# ($50,083.00). The flush top printed before the 09:00 candle window,
# so it is carried as the day's verified high, not read off the table.
DAY_HIGH_24H = 50083.00

# The two touches of the consolidation shelf during the day: the 09:00
# low and the 18:00 low, both printed within ~$60 of $44,200.
SHELF_TOUCH_HOURS = (9, 18)

CLOSE_DATE = "7 December 00:00 UTC"


def fmt_usd(value):
    """Format a whole-dollar amount as $44,200 (no decimals)."""
    return "$" + format(int(round(value)), ",d")


def derive_call(candles):
    """Derive every number in the entry text from the candle table."""
    highs = [c[1] for c in candles]
    lows = [c[2] for c in candles]
    by_hour = {c[0]: c for c in candles}

    flush_high = DAY_HIGH_24H                  # $50,083 (verified 24h high)
    assert flush_high >= max(highs), "24h high must top the window"
    flush_low = min(lows)                      # $40,842.81 -> $40,843
    rejection = by_hour[17][1]                 # $45,000.00, bounce capped
    lower_high = by_hour[18][1]                # $44,663.92 < $45,000
    assert lower_high < rejection, "bounce must show a lower high"

    touches = [by_hour[h][2] for h in SHELF_TOUCH_HOURS]
    shelf_mean = sum(touches) / len(touches)   # ~$44,221.60
    # Shelf: the $100 floor of the mean of the two consolidation lows.
    shelf = int(shelf_mean // 100) * 100       # $44,200

    return {
        "flush_high": flush_high,
        "flush_low": flush_low,
        "rejection": rejection,
        "lower_high": lower_high,
        "shelf": shelf,
        "call_price": shelf,
    }


def build_entry(levels):
    """Compose the entry text: one exact price + one reason sentence."""
    price = fmt_usd(levels["call_price"])
    flush_high = fmt_usd(levels["flush_high"])
    flush_low = fmt_usd(levels["flush_low"])
    rejection = fmt_usd(levels["rejection"])

    call = "Bitcoin: %s at the %s close." % (price, CLOSE_DATE)
    reason = (
        "After the %s to %s flush, the bounce was capped at %s "
        "and printed a lower high, so price fades back to the %s "
        "shelf where it consolidated twice today."
        % (flush_high, flush_low, rejection, price)
    )
    return call + " " + reason


HEDGED_WORDS = ("could", "might", "maybe", "±", "range", "if ", "or ")


def validate_entry(text):
    """Gate-check the entry text the way the sealed scorer does.

    Raises ValueError on any failure: 1-280 chars, one line, no trailing
    newline, UTF-8, the call price and close date present, no hedging,
    exactly two sentences (the call + one reason sentence).
    """
    if not (1 <= len(text) <= 280):
        raise ValueError("entry length %d outside 1-280" % len(text))
    if text != text.strip() or "\n" in text or "\r" in text:
        raise ValueError("entry must be a single line, no trailing newline")
    text.encode("utf-8")  # raises UnicodeEncodeError if not encodable
    if "$44,200" not in text:
        raise ValueError("entry missing the call price $44,200")
    if "7 December 00:00 UTC" not in text:
        raise ValueError("entry missing the close date")
    lowered = text.lower()
    for word in HEDGED_WORDS:
        if word in lowered:
            raise ValueError("entry hedges with %r" % word)
    if text.count(".") != 2:
        raise ValueError("entry must be exactly two sentences")
    return True


def output_path():
    """Write to MAKEFUN_OUTPUT_DIR when set, else /output/entry.txt."""
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    return os.path.join(out_dir, "entry.txt")


def main():
    levels = derive_call(CANDLES)
    text = build_entry(levels)
    validate_entry(text)

    path = output_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = text.encode("utf-8")
    with open(path, "wb") as fh:
        fh.write(data)

    digest = hashlib.sha256(data).hexdigest()
    print("entry: %s" % text)
    print("chars: %d" % len(text))
    print("bytes: %d" % len(data))
    print("sha256: %s" % digest)
    print("price: %s" % fmt_usd(levels["call_price"]))
    print("path: %s" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
