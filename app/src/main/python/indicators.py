"""Indikátory: EMA, RSI, MACD, ATR. Výstup má rovnakú dĺžku ako vstup (None = málo dát)."""


def ema(values, period):
    out = [None] * len(values)
    if len(values) < period:
        return out
    k = 2.0 / (period + 1)
    prev = sum(values[:period]) / period          # štart: jednoduchý priemer
    out[period - 1] = prev
    for i in range(period, len(values)):
        prev = (values[i] - prev) * k + prev
        out[i] = prev
    return out


def rsi(closes, period=14):
    """RSI s Wilderovým vyhladzovaním."""
    out = [None] * len(closes)
    if len(closes) <= period:
        return out
    diffs = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    gain = sum(max(d, 0.0) for d in diffs[:period]) / period
    loss = sum(max(-d, 0.0) for d in diffs[:period]) / period

    def value(g, l):
        if l == 0:
            return 50.0 if g == 0 else 100.0
        return 100.0 - 100.0 / (1.0 + g / l)

    out[period] = value(gain, loss)
    for i in range(period, len(diffs)):
        gain = (gain * (period - 1) + max(diffs[i], 0.0)) / period
        loss = (loss * (period - 1) + max(-diffs[i], 0.0)) / period
        out[i + 1] = value(gain, loss)
    return out


def macd(closes, fast=12, slow=26, signal=9):
    """Vracia (macd, signálna čiara, histogram)."""
    f, s = ema(closes, fast), ema(closes, slow)
    line = [a - b if a is not None and b is not None else None for a, b in zip(f, s)]
    sig = [None] * len(closes)
    start = slow - 1
    if len(closes) >= start + signal:
        sig[start:] = ema(line[start:], signal)
    hist = [a - b if a is not None and b is not None else None for a, b in zip(line, sig)]
    return line, sig, hist


def atr(highs, lows, closes, period=14):
    """ATR s Wilderovým vyhladzovaním."""
    out = [None] * len(closes)
    if len(closes) <= period:
        return out
    tr = [max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1]))
          for i in range(1, len(closes))]
    prev = sum(tr[:period]) / period
    out[period] = prev
    for i in range(period, len(tr)):
        prev = (prev * (period - 1) + tr[i]) / period
        out[i + 1] = prev
    return out
