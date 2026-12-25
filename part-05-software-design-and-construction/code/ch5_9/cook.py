"""A cook who comes when somebody orders, answers one question, and goes home again."""

import sys

from rides.billing import BASE, PER_KM

if __name__ == "__main__":
    print(BASE + round(PER_KM * float(sys.argv[1])))
