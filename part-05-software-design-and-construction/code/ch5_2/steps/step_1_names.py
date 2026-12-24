"""Step 1: every name says what is inside. Nobody has ever used the f, so it is gone."""


def invoice(lines):
    # calculate everything
    total = 0
    rides = 0
    text = ""
    for i in range(len(lines)):
        fields = lines[i].split(",")
        try:
            if fields[3] == "done":
                if fields[1] == "airport":
                    price = 2000
                else:
                    price = 325 + int(fields[2]) * 95
                hour = int(fields[0][11:13])
                if hour >= 22 or hour < 6:  # after 23:00
                    price = price * 125 // 100
                rides = rides + 1
                total = total + price
                text = text + fields[0] + " %8.2f\n" % (price / 100)
            else:
                if int(fields[4]) > 300:
                    price = 300
                    total = total + price
                    text = text + fields[0] + " %8.2f\n" % (price / 100)
        except:
            pass
    if rides >= 20:
        total = total * 90 // 100  # 5 percent off
    text = text + "to pay %18.2f\n" % (total / 100)
    return text
