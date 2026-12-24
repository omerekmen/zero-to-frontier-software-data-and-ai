"""A secret behind noise: the idea of ML-KEM with very small numbers."""

import random

PRIME, SIZE = 97, 4
dice = random.Random(9)  # so that everybody sees the same numbers

type Row = list[int]


def times(row: Row, secret: Row) -> int:
    return sum(a * b for a, b in zip(row, secret, strict=True)) % PRIME


def solve(rows: list[Row], results: Row) -> Row:
    """Four equations with four unknowns, as at school, but modulo a prime."""
    table = [[*row, result] for row, result in zip(rows, results, strict=True)]
    for i in range(SIZE):
        swap = next(j for j in range(i, SIZE) if table[j][i])
        table[i], table[swap] = table[swap], table[i]
        back = pow(table[i][i], -1, PRIME)
        table[i] = [value * back % PRIME for value in table[i]]
        for j in range(SIZE):
            if j != i:
                table[j] = [
                    (a - table[j][i] * b) % PRIME for a, b in zip(table[j], table[i])
                ]
    return [row[-1] for row in table]


def close(rows: list[Row], results: Row, bit: int) -> tuple[Row, int]:
    """Adds up some of the equations. The bit moves the result by half of the circle."""
    chosen = [i for i in range(len(rows)) if dice.random() < 0.5]
    row = [sum(rows[i][column] for i in chosen) % PRIME for column in range(SIZE)]
    return row, (sum(results[i] for i in chosen) + bit * (PRIME // 2)) % PRIME


def open_again(secret: Row, row: Row, result: int) -> tuple[int, int]:
    rest = (result - times(row, secret)) % PRIME
    return rest, int(PRIME / 4 < rest < 3 * PRIME / 4)


secret = [dice.randrange(PRIME) for _ in range(SIZE)]
rows = [[dice.randrange(PRIME) for _ in range(SIZE)] for _ in range(12)]
exact = [times(row, secret) for row in rows]
noisy = [(result + dice.choice((-1, 0, 1))) % PRIME for result in exact]
print("the secret:               ", secret)
print("solved without noise:     ", solve(rows[:SIZE], exact[:SIZE]))
print("solved with a little noise:", solve(rows[:SIZE], noisy[:SIZE])[:SIZE])
for bit in (0, 1):
    row, result = close(rows, noisy, bit)
    rest, found = open_again(secret, row, result)
    print(
        f"the bit {bit} travels as {row} and {result}. Rides finds {rest}, so it is {found}"
    )
tries = [(bit, close(rows, noisy, bit)) for bit in (0, 1) * 5000]
print(
    "10,000 bits, all right:",
    all(open_again(secret, *it)[1] == bit for bit, it in tries),
)
