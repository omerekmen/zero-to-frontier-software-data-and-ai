"""The worked example: an alarm with two causes, a machine that wears out, a curve through
two points, a walk through three rooms, and a round shape for a narrow one."""

from itertools import product

import numpy as np

np.set_printoptions(precision=4, suppress=True)

if __name__ == "__main__":
    print("1. An alarm with two causes")
    bug, peak = 0.1, 0.2
    alarm = {(0, 0): 0.05, (0, 1): 0.3, (1, 0): 0.9, (1, 1): 0.95}
    joint = {}
    for (b, t), p in alarm.items():
        prior = (bug if b else 1 - bug) * (peak if t else 1 - peak)
        joint[b, t] = prior * p
        print(f"   bug {b}, peak {t}: {prior:.2f} x {p:.2f} = {joint[b, t]:.4f}")
    total = sum(joint.values())
    print(f"   P(alarm) = {total:.4f}")
    print(f"   P(bug | alarm) = {(joint[1, 0] + joint[1, 1]) / total:.3f}")
    print(f"   P(peak | alarm) = {(joint[0, 1] + joint[1, 1]) / total:.3f}")
    given_peak = joint[1, 1] / (joint[0, 1] + joint[1, 1])
    given_none = joint[1, 0] / (joint[0, 0] + joint[1, 0])
    print(f"   P(bug | alarm, peak) = {given_peak:.3f}, no peak: {given_none:.3f}")

    print("\n2. A machine: fine or worn; three days: good, bad, bad")
    start = np.array([0.75, 0.25])
    move = np.array([[0.9, 0.1], [0.3, 0.7]])
    seen = np.array([[0.9, 0.4], [0.1, 0.6], [0.1, 0.6]])
    print("   shares in the long run:", start @ np.linalg.matrix_power(move, 100))
    forward = [start * seen[0]]
    for day in (1, 2):
        forward.append(forward[-1] @ move * seen[day])
    backward = [np.ones(2)]
    for day in (2, 1):
        backward.insert(0, move @ (seen[day] * backward[0]))
    for day in range(3):
        past, rest = forward[day], backward[day]
        print(
            f"   day {day + 1}: forward {past}, filtered {past / past.sum()}, "
            f"backward {rest}, smoothed {past * rest / (past @ rest)}"
        )
    print(f"   P(good, bad, bad) = {forward[2].sum():.6f}")
    paths = {}
    for path in product((0, 1), repeat=3):
        p = start[path[0]] * seen[0, path[0]]
        for day in (1, 2):
            p *= move[path[day - 1], path[day]] * seen[day, path[day]]
        paths["".join("FW"[s] for s in path)] = p
    for name, p in sorted(paths.items(), key=lambda item: -item[1]):
        print(f"   path {name}: {p:.6f}, share {p / forward[2].sum():.3f}")

    print("\n3. A curve through (0, 1) and (2, 2), similarity 2^(-d^2)")
    at, y = np.array([0.0, 2.0]), np.array([1.0, 2.0])
    k = 2.0 ** -(np.subtract.outer(at, at) ** 2)
    for x in (1.0, 2.0, 3.0, 4.0):
        near = 2.0 ** -((at - x) ** 2)
        w = np.linalg.solve(k, near)
        spread = np.sqrt(max(0.0, 1 - near @ w))
        print(f"   x = {x:g}: weights {w}, mean {w @ y:.3f}, spread {spread:.3f}")

    print("\n4. Three rooms with the weights 1, 2, 3")
    weight = np.array([1.0, 2.0, 3.0])
    walk = np.minimum(1, weight[None] / weight[:, None]) / 2
    np.fill_diagonal(walk, 0)
    np.fill_diagonal(walk, 1 - walk.sum(1))
    print("   one step from each room:", *walk)
    print("   flow from room i to room j:", *(weight[:, None] * walk))
    where = np.array([1.0, 0, 0])
    for step in range(1, 9):
        where = where @ walk
        gap = abs(where - weight / 6).sum() / 2
        print(f"   after {step} steps: {where}, distance {gap:.4f}")

    print("\n5. Two unknowns with correlation 0.9, described as if independent")
    r = 0.9
    print(f"   spread {np.sqrt(1 - r * r):.3f} instead of 1")
    print(f"   what is lost: {-0.5 * np.log(1 - r * r):.3f} nats")
