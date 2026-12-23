"""A computer with 24 boxes of memory, two registers and six instructions.

It computes the price of a ride: 325 cents, and 95 more for each of 3 kilometres."""

MEMORY = [
    *(1, 20),  #  0: load the price
    *(2, 21),  #  2: add the price of one kilometre
    *(3, 20),  #  4: store the price
    *(1, 22),  #  6: load the kilometres that are left
    *(4, 23),  #  8: subtract one
    *(3, 22),  # 10: store them
    *(5, 0),  # 12: go back to box 0, unless the result is zero
    *(6, 0),  # 14: stop
    *(0, 0, 0, 0),  # 16: empty
    *(325, 95, 3, 1),  # 20: the price, one kilometre, the kilometres, the number one
]
NAMES = {1: "LOAD", 2: "ADD", 3: "STORE", 4: "SUB", 5: "JUMP", 6: "STOP"}


def run(memory: list[int]) -> int:
    """Fetch, decode, execute, until the program says stop. Returns the number of steps."""
    counter = a = steps = 0  # the counter and A are the two registers
    while True:
        here, operation, box = counter, memory[counter], memory[counter + 1]  # fetch
        counter += 2
        steps += 1
        match operation:  # decode and execute
            case 1:
                a = memory[box]
            case 2:
                a += memory[box]
            case 3:
                memory[box] = a
            case 4:
                a -= memory[box]
            case 5:
                counter = box if a != 0 else counter
            case 6:
                return steps
        order = f"{NAMES[operation]} {box}"
        print(f"{steps:4} {here:4}  {order:9}{a:5}{memory[20]:7}{memory[22]:5}")


if __name__ == "__main__":
    print("Before:", MEMORY)
    print("step  box  order        A  price   km")
    steps = run(MEMORY)
    print(f"Stopped after {steps} steps. The price is {MEMORY[20]} cents.")
    print("After: ", MEMORY)
