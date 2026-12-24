"""Step 4: each function has one job, and its name says which one."""

BASE_PRICE = 325  # all amounts are in cents
PRICE_PER_KM = 95
AIRPORT_PRICE = 2000
CANCELLATION_FEE = 300

FREE_SECONDS = 5 * 60  # so long, cancelling costs nothing
NIGHT_BEGINS = 22
NIGHT_ENDS = 6
NIGHT_EXTRA_PERCENT = 25
RIDES_FOR_DISCOUNT = 20
DISCOUNT_PERCENT = 10


def is_night(ordered_at):
    hour = int(ordered_at[11:13])
    return hour >= NIGHT_BEGINS or hour < NIGHT_ENDS


def price_of_ride(ordered_at, kind, km):
    price = AIRPORT_PRICE
    if kind != "airport":
        price = BASE_PRICE + int(km) * PRICE_PER_KM
    if is_night(ordered_at):
        price = price * (100 + NIGHT_EXTRA_PERCENT) // 100
    return price


def price_of_cancellation(seconds):
    return CANCELLATION_FEE if int(seconds) > FREE_SECONDS else 0


def total_after_discount(total, rides):
    if rides >= RIDES_FOR_DISCOUNT:
        return total * (100 - DISCOUNT_PERCENT) // 100
    return total


def invoice(lines):
    total = 0
    rides = 0
    text = ""
    for line in lines:
        try:
            ordered_at, kind, km, end, seconds = line.split(",")
            if end == "done":
                price = price_of_ride(ordered_at, kind, km)
                rides += 1
            else:
                price = price_of_cancellation(seconds)
        except:
            continue
        if price > 0:
            total += price
            text += f"{ordered_at} {price / 100:8.2f}\n"
    return text + f"to pay {total_after_discount(total, rides) / 100:18.2f}\n"
