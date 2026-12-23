"""What Python makes of one line, before it runs it."""

import dis


def fare(km: int) -> int:
    return 325 + 95 * km


dis.dis(fare, show_caches=False)
code = fare.__code__
print("As numbers:", list(code.co_code[:12]), "…", len(code.co_code), "bytes")
print("fare(4) =", fare(4))
