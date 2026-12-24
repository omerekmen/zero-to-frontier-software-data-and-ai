"""The blackboard of Paula, step by step, and then the answers of all four colleagues."""

import fatma
import oscar
import paula
import selim

if __name__ == "__main__":
    total = number = 0
    for ride, (kind, km, end) in zip(fatma.EVENING, paula.EVENING, strict=True):
        cents = fatma.price(ride) if end == "done" else 0
        total += cents
        number += end == "done"
        print(
            f"{kind:<8}{km:>3} km {end:<10}{cents / 100:>6.2f}"
            f"   total {total / 100:>6.2f}   number {number}"
        )
    print(f"minus 20 percent {total * 80 / 10_000:>28.2f}")
    print(f"and the bonus    {total * 80 / 10_000 + 10:>28.2f}")
    print()
    print(f"Paula  {paula.payout(paula.EVENING) / 100:.2f}")
    print(f"Oscar  {oscar.payout(oscar.EVENING) / 100:.2f}")
    print(f"Fatma  {fatma.payout(fatma.EVENING) / 100:.2f}")
    print(f"Selim  {selim.payout(paula.EVENING) / 100:.2f}")
