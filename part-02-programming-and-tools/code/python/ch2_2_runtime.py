"""Chapter 2.2: what the interpreter does underneath, measured."""

import gc
import sys
import sysconfig
import time
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


def count_primes(limit: int) -> int:
    """Deliberately slow pure-Python work: count primes below `limit`."""
    count = 0
    for n in range(2, limit):
        d = 2
        while d * d <= n:
            if n % d == 0:
                break
            d += 1
        else:
            count += 1
    return count


def wait(seconds: float) -> float:
    """Stands in for I/O: reading a file, a network call, a database query."""
    time.sleep(seconds)
    return seconds


def timed(work: Callable[[], object], repeats: int = 3) -> tuple[object, float]:
    """Run `work` several times; return its result and the best time."""
    best = float("inf")
    result: object = None
    for _ in range(repeats):
        start = time.perf_counter()
        result = work()
        best = min(best, time.perf_counter() - start)
    return result, best


def main() -> None:
    free_threaded = bool(sysconfig.get_config_var("Py_GIL_DISABLED"))
    gil = getattr(sys, "_is_gil_enabled", lambda: True)()
    print(
        f"Python {sys.version.split()[0]}, free-threaded build: {free_threaded}, GIL on: {gil}"
    )

    # 1. Every value is an object with a type, an identity and a reference count
    x = [1.5, 2.5]
    before = sys.getrefcount(x)
    y = x
    added = sys.getrefcount(x) - before
    print("1. sizes in bytes: int", sys.getsizeof(1), "float", sys.getsizeof(1.5))
    print("   x is y:", x is y, "| references added by `y = x`:", added)
    del y
    print("   change after `del y`:", sys.getrefcount(x) - before)

    # 2. Reference cycles need the garbage collector
    a: list[object] = []
    a.append(a)  # the list refers to itself
    del a
    print("2. objects freed by gc.collect():", gc.collect())

    # 3. CPU-bound work: four equal jobs, run four ways
    jobs = [150_000] * 4
    count_primes(10_000)  # warm up, so the first timing is not penalised
    expected, t_serial = timed(lambda: [count_primes(n) for n in jobs])
    with ThreadPoolExecutor(max_workers=2) as pool:
        got_t, t_threads = timed(lambda: list(pool.map(count_primes, jobs)))
    with ProcessPoolExecutor(max_workers=2) as procs:
        got_p, t_procs = timed(lambda: list(procs.map(count_primes, jobs)))
    assert got_t == expected and got_p == expected
    print(
        f"3. CPU-bound, 4 jobs, best of 3: serial {t_serial:.2f} s | 2 threads {t_threads:.2f} s | 2 processes {t_procs:.2f} s"
    )

    # 4. I/O-bound work: threads overlap the waiting
    waits = [0.2] * 4
    _, t_wait_serial = timed(lambda: [wait(s) for s in waits], repeats=1)
    with ThreadPoolExecutor(max_workers=4) as pool:
        _, t_wait_threads = timed(lambda: list(pool.map(wait, waits)), repeats=1)
    print(
        f"4. I/O-bound, 4 waits of 0.2 s: serial {t_wait_serial:.2f} s | 4 threads {t_wait_threads:.2f} s"
    )


if __name__ == "__main__":
    main()
