"""Step 3: what is not interesting leaves early, so the rest moves to the left."""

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


def invoice(lines):
    total = 0
    rides = 0
    text = ""
    for line in lines:
        fields = line.split(",")
        try:
            if fields[3] == "done":
                price = AIRPORT_PRICE
                if fields[1] != "airport":
                    price = BASE_PRICE + int(fields[2]) * PRICE_PER_KM
                hour = int(fields[0][11:13])
                if hour >= NIGHT_BEGINS or hour < NIGHT_ENDS:
                    price = price * (100 + NIGHT_EXTRA_PERCENT) // 100
                rides += 1
            elif int(fields[4]) > FREE_SECONDS:
                price = CANCELLATION_FEE
            else:
                continue
        except:
            continue
        total += price
        text += fields[0] + " %8.2f\n" % (price / 100)
    if rides >= RIDES_FOR_DISCOUNT:
        total = total * (100 - DISCOUNT_PERCENT) // 100
    return text + "to pay %18.2f\n" % (total / 100)
