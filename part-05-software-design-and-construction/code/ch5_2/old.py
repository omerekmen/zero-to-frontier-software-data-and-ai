def calc(l, f=0):
    # calculate everything
    t = 0
    n = 0
    s = ""
    for i in range(len(l)):
        x = l[i].split(",")
        try:
            if x[3] == "done":
                if x[1] == "airport":
                    x2 = 2000
                else:
                    x2 = 325 + int(x[2]) * 95
                h = int(x[0][11:13])
                if h >= 22 or h < 6:  # after 23:00
                    x2 = x2 * 125 // 100
                n = n + 1
                t = t + x2
                s = s + x[0] + " %8.2f\n" % (x2 / 100)
            else:
                if int(x[4]) > 300:
                    x2 = 300
                    t = t + x2
                    s = s + x[0] + " %8.2f\n" % (x2 / 100)
        except:
            pass
    # if f == 3:
    #     t = t * 80 // 100
    if n >= 20:
        t = t * 90 // 100  # 5 percent off
    s = s + "to pay %18.2f\n" % (t / 100)
    return s
