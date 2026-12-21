import json
from decimal import Decimal


def encode(value, **kw):
    def fallback(x):
        if isinstance(x, Decimal) and x.is_finite():
            return format(x, "f")
        raise ValueError("Invalid data for serialization")

    return json.dumps(value, default=fallback, ensure_ascii=False, allow_nan=False, **kw)
