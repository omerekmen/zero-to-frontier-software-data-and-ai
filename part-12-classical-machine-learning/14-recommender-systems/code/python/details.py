"""The regression for the next books: which of its details matter?"""

from functools import partial

import next_books
from data import ratings
from lists import after, best, summary
from new_readers import from_books
from three_tests import same_for_all


def main() -> None:
    test = after(ratings(), 0.9)
    fit = partial(next_books.fit, test.known)
    model = fit()
    print(f"Everything after one moment hidden, {len(test.readers):,} readers")
    constant = best(same_for_all(model.base), test)
    print(f"  {'the constant alone':38s}{summary(constant, test)}")
    others = {
        "as in the listing": fit,
        "also readers who joined in the period": partial(fit, least=0),
        "period of 2% instead of 5%": partial(fit, period=0.02),
        "period of 10%": partial(fit, period=0.1),
        "penalty 300 instead of 1,000": partial(fit, penalty=300.0),
        "penalty 3,000": partial(fit, penalty=3000.0),
    }
    for name, changed in others.items():
        lists = best(from_books(changed(), test.seen), test)
        print(f"  {name:38s}{summary(lists, test)}", flush=True)


if __name__ == "__main__":
    main()
