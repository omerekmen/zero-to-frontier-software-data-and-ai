# 4.2 How a computer runs a program

[Contents](../README.md) · [Part IV](README.md) · [← 4.1 What an application is](01-what-an-application-is.md) · [4.3 Operating systems →](03-operating-systems.md) · [Code](code/)

In chapter [4.1](01-what-an-application-is.md), the server of Rides computes a price: 325 cents, and 95 more for every kilometre. In the program this is one short line. This chapter follows that line down to the place where it really happens. What can a processor do? How does text that people write become something that a machine obeys? Why does the same line take half a nanosecond in one language, and thirty in another? And why does a fast processor spend so much of its time waiting? You will follow a tiny computer by hand, build a tiny compiler, look at real machine code, and measure how far away the memory is.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea; near and far | Explain what a processor does, what a program is for it, and why the place of the data matters |
| L2 | + Formal setup, the worked example, code | Follow a small program step by step, and read what Python and Rust make of one line |
| L3 | + How it works inside, in practice | Explain compilers, interpreters, caches, the stack and the heap, and find the slow part of a program |
| L4 | + Rust, guarantees and limits, at scale and in production | Choose data layouts and builds with numbers, and say what a compiler and a processor may do behind your back |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [4.1 What an application is](01-what-an-application-is.md) | The line that this chapter follows | L1 |
| [2.1 Programming from zero](../part-02-programming-and-tools/01-programming-from-zero.md) and [2.2 Python for ML](../part-02-programming-and-tools/02-python-for-ml.md) | Code | L2 |
| [2.7 Rust from zero](../part-02-programming-and-tools/07-rust-from-zero.md) | How it works inside, Rust | L3 |
| [1.12 Numerical computing](../part-01-mathematical-foundations/12-numerical-computing.md) | Numbers that do not fit | L4 |

The programs were run with Python 3.15.2 and Rust 1.100.1 on Linux, on a virtual machine with two cores of an Intel Xeon. Times are ranges over four runs.

## [L1] The big idea

A computer is fast, but it is not clever. Its **processor**, also called CPU, can only do very small steps: take a number from the memory, add two numbers, compare two numbers, continue at another place. Everything that a computer does, from a film to a language model, is made of such steps, billions of them every second.

The **memory** is a long row of boxes. Every box holds a small number, and every box has its own number, its **address**. The processor also has a few boxes of its own, the **registers**. Only there can it calculate.

A program is a list of steps, and every step is written as a number, too. So the program lies in the memory, right next to its data. Some boxes hold orders, others hold prices, and the boxes all look the same.

![The program and its data lie in the same row of boxes. A tiny computer at its second step · the worked example follows it to the end](images/02-1-the-program-and-its-data-lie.png)

*A tiny computer at its second step · the worked example follows it to the end*

The processor does the same three things again and again:

1. **Fetch.** It takes the next order from the memory. A register, the **counter**, says where this order is.
2. **Decode.** It finds out what the number means.
3. **Execute.** It does what the order says, and the counter moves on.

There is no moment at which the machine understands the whole. It only follows one small order after the other, and it follows a wrong order just as faithfully.

People do not want to write such numbers. They write `325 + 95 * km`, and somebody has to translate. There are two ways to do it:

- A **compiler** translates the whole program in advance. The result is a file full of machine orders, which the processor runs directly. Rust, C, Go and Swift work this way.
- An **interpreter** is a program that reads your program and does at once what it says, line after line. Python works this way.

Think of a cook who has an Italian recipe and speaks no Italian. A compiler is a translator who writes the whole recipe down in the language of the cook, before the cooking begins. An interpreter stands next to the cook, reads a sentence, says what to do, and reads the next one. If the cook makes the dish a thousand times, the interpreter translates every sentence a thousand times.

The difference can be measured. On our test machine, the price of a ride takes half a nanosecond in Rust, and 30 to 45 nanoseconds in Python. For most programs this does not matter, because a nanosecond is the billionth part of a second. It matters when something is computed billions of times. This is why Python programs hand their heavy work to compiled libraries such as NumPy (chapter [2.3](../part-02-programming-and-tools/03-numpy-and-vectorization.md)).

## [L1] Near and far

The processor is so fast that it mostly waits. Its clock ticks almost four billion times per second, once every 0.26 nanoseconds. In one tick it can finish several small steps, if the numbers for them are at hand. But the memory is far away, so far that a number from there arrives hundreds of ticks later.

Such times are hard to imagine. So let us slow the machine down until one tick takes a whole second:

| Where the number is | How long the processor waits | If one tick took a second |
| --- | --- | --- |
| In a register | 0.26 ns | 1 second |
| In the first cache, 48 KiB | 1.3 ns | 5 seconds |
| In the second cache, 2 MiB | 4.3 to 5.6 ns | About 20 seconds |
| In the main memory | 171 to 260 ns | 11 to 17 minutes |
| On the disk of our test machine | 34,000 to 45,000 ns | 1.5 to 2 days |
| On a server in Sydney, seen from Madrid (chapter [4.1](01-what-an-application-is.md)) | 255,000,000 ns | 31 years |

A register is like a tool in your hand. The first cache is the desk in front of you, and the second one the shelf behind you. The main memory is a shop at the other end of the town, and the disk is a parcel from another country.

This is what a **cache** is for: a small and fast memory close to the processor. It keeps a copy of what was used last, together with its neighbours. The processor bets that you will soon need the same things again, or the things next to them. A program that goes through its data in order wins this bet nearly every time. A program that jumps around in its memory loses it, and waits.

Two programs can therefore do the same number of steps, and one of them can still be a hundred times slower. The L3 layers measure this.

## [L2] Formal setup

These words return in every later chapter about speed, memory or crashes.

| Term | Meaning |
| --- | --- |
| Bit, byte | A bit is a 0 or a 1. A byte is 8 bits and holds a number from 0 to 255. |
| Address | The number of a byte in the memory. |
| Word | What one register holds: 64 bits, or 8 bytes, on the processors of today. |
| Register | A box inside the processor. There are 16 for everyday use on x86-64, and 31 on ARM64. |
| Instruction | One order for the processor: an operation, and what it works with. |
| Machine code | Instructions as the processor reads them: as numbers. |
| Assembly | The same instructions as words for people, one line for each. |
| Tick | One step of the clock. A processor with 4 GHz makes 4 billion of them per second. |
| Cache line | The block of bytes that travels as a whole between the memory and the caches: 64 bytes on most processors. |
| Stack | A part of the memory for the variables of the functions that are running now. |
| Heap | The part of the memory for data that must live longer, or whose size is not known in advance. |

Two families of processors run almost all software. **x86-64** comes from Intel and AMD and is found in most servers and in many laptops. **ARM64** is found in phones, in the computers of Apple, and in more and more servers. Machine code for one family means nothing to the other.

Machine code is usually shown in **hexadecimal** numbers, with the 16 digits 0 to 9 and a to f. Two digits are exactly one byte. A number with `0x` in front is hexadecimal:

- `0x5f` = 5 × 16 + 15 = 95
- `0x145` = 1 × 256 + 4 × 16 + 5 = 325

A number that needs several bytes is stored with its lowest byte first. So 325 lies in the memory as `45 01 00 00`. This order is called **little-endian**, and nearly every computer uses it today.

## [L2] Worked example by hand

Real processors know hundreds of instructions. Six are enough to understand all of them. Our tiny computer has 24 boxes of memory and two registers: the counter, and one register for calculating, which is called A. Every instruction takes two boxes, the operation and the box that it works with:

| Number | Name | What it does |
| --- | --- | --- |
| 1 | LOAD | Copies a box into A |
| 2 | ADD | Adds a box to A |
| 3 | STORE | Copies A into a box |
| 4 | SUB | Subtracts a box from A |
| 5 | JUMP | Continues at another box, unless A is zero |
| 6 | STOP | Ends the program |

There is no multiplication. So the price of a ride of 3 kilometres, 325 + 95 × 3, must be computed by adding 95 three times. This is the whole program:

| Boxes | Content | Meaning |
| --- | --- | --- |
| 0, 1 | 1 20 | LOAD 20: take the price |
| 2, 3 | 2 21 | ADD 21: add one kilometre |
| 4, 5 | 3 20 | STORE 20: keep the new price |
| 6, 7 | 1 22 | LOAD 22: take the kilometres that are left |
| 8, 9 | 4 23 | SUB 23: one less |
| 10, 11 | 3 22 | STORE 22: keep them |
| 12, 13 | 5 0 | JUMP 0: if there are any left, start again at box 0 |
| 14, 15 | 6 0 | STOP |
| 20 | 325 | The price so far |
| 21 | 95 | The price of one kilometre |
| 22 | 3 | The kilometres that are left |
| 23 | 1 | The number one |

Play the processor yourself, with a pencil. The counter starts at box 0. These are the seven steps of the first round:

| Step | Counter | Order | A | Box 20, price | Box 22, km |
| --- | --- | --- | --- | --- | --- |
| 1 | 0 | LOAD 20 | 325 | 325 | 3 |
| 2 | 2 | ADD 21 | 420 | 325 | 3 |
| 3 | 4 | STORE 20 | 420 | 420 | 3 |
| 4 | 6 | LOAD 22 | 3 | 420 | 3 |
| 5 | 8 | SUB 23 | 2 | 420 | 3 |
| 6 | 10 | STORE 22 | 2 | 420 | 2 |
| 7 | 12 | JUMP 0 | 2 | 420 | 2 |

A is 2 and not zero, so step 7 sets the counter back to 0. The second round ends with a price of 515 and one kilometre left, the third one with a price of 610 and none. Now A is zero, the jump does nothing, and the next order is STOP. The answer is 610 cents, after 3 × 7 + 1 = 22 steps.

Look at what this small machine already has: a loop, a decision, and variables that change. Nothing essential is missing. Everything else in a real processor is there to do the same faster, or with fewer steps.

## [L2] Code

### The tiny computer

The whole computer of the worked example fits into one page of Python. The memory is a list of 24 numbers, and the loop in `run` does nothing but fetch, decode and execute:

```python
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
```

The output repeats the table that you made by hand. It ends like this:

```text
  20   10  STORE 22     0    610    0
  21   12  JUMP 0       0    610    0
Stopped after 22 steps. The price is 610 cents.
After:  [1, 20, 2, 21, 3, 20, 1, 22, 4, 23, 3, 22, 5, 0, 6, 0, 0, 0, 0, 0, 610, 95, 0, 1]
```

Only boxes 20 and 22 have changed. But nothing protects the others. An order such as `3 0` would write into box 0 and change the program itself while it runs. Many attacks on real computers work in a similar way: they send data that is too long, so that a careless program writes over something important.

### What Python makes of one line

Python does not run your text directly either. It first translates every function into **bytecode**, orders for a machine that exists only inside Python. The module `dis` shows them:

```python
def fare(km: int) -> int:
    return 325 + 95 * km


dis.dis(fare, show_caches=False)
```

```text
  6           RESUME                   0

  7           LOAD_CONST               0 (325)
              LOAD_SMALL_INT          95
              LOAD_FAST_BORROW         0 (km)
              BINARY_OP                5 (*)
              BINARY_OP                0 (+)
              RETURN_VALUE
```

This machine has no registers. It keeps its numbers on a pile. The first order only marks the beginning, and the next three put 325, 95 and `km` on top of each other. Then `*` takes the two topmost numbers away and puts their product back, and `+` does the same with what is left. The interpreter walks through these seven orders one by one, and for each of them the real processor needs dozens of instructions.

### What Rust makes of the same line

In Rust, the function looks almost the same:

```rust
#[unsafe(no_mangle)]
pub fn fare(km: u64) -> u64 {
    325 + 95 * km
}
```

The first line only keeps the name of the function, so that we can find it in the result. The compiler writes real machine code, and the script `listing.sh` shows it for both families of processors:

```text
fare, x86-64:
   0:	48 6b c7 5f          	imul   rax,rdi,0x5f
   4:	48 05 45 01 00 00    	add    rax,0x145
   a:	c3                   	ret
fare, ARM64:
       0: 52800be8     	mov	w8, #0x5f               // =95
       4: d28028a9     	mov	x9, #0x145              // =325
       8: 9b082400     	madd	x0, x0, x8, x9
       c: d65f03c0     	ret
```

Each line has three parts: the address, the bytes, and the same instruction as assembly. Read the first program from top to bottom:

1. `imul rax,rdi,0x5f` takes the kilometres, which arrive in the register `rdi`, multiplies them by 95, and puts the result into the register `rax`. The last of its four bytes, `5f`, is the number 95.
2. `add rax,0x145` adds 325. You find the number in the bytes again: `45 01 00 00`.
3. `ret` goes back to where the function was called. The answer waits in `rax`.

The whole function is 11 bytes long. The processor of a phone needs other instructions for the same work, and one of them, `madd`, multiplies and adds in one step. So the same source text becomes two different programs. This is why you must download the right version of a program for your computer.

### Where languages stand

Between the pure compiler and the pure interpreter there are many mixtures. A **JIT** compiler, short for just in time, translates the parts that run often into machine code while the program is running.

| Languages | What the developer ships | Who translates into machine code, and when |
| --- | --- | --- |
| Rust, C, C++, Go, Swift | Machine code, one file for each kind of processor | The compiler, before the program is shipped |
| Java, C# | Bytecode | Usually a JIT compiler, on the machine of the user, while the program runs |
| JavaScript | The source text | The browser or Node.js, with several JIT compilers |
| Python | The source text | Nobody: an interpreter runs the bytecode. An experimental JIT compiler is part of Python 3.15, but it is switched off by default |
| SQL | A question | The database chooses a plan first, and some databases compile it (chapter [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md)) |

## [L3] How it works inside: a compiler

The best way to understand a compiler is to write one. Ours is small. It knows whole numbers, `km`, `+`, `*` and brackets, and it writes orders for a machine with a pile, like the one inside Python. It works in four steps, and big compilers begin with the same four. The program `formula` shows them:

```text
Text:    300 + 25 + 95 * km
Words:   ["300", "+", "25", "+", "95", "*", "km"]
Tree:    Add(Add(Number(300), Number(25)), Multiply(Number(95), Km))
Simpler: Add(Number(325), Multiply(Number(95), Km))
Orders:  [Push(325), Push(95), PushKm, Multiply, Add]
Price for 4 km: 705
```

**Step 1: words.** The text is cut into words, also called tokens. This step knows nothing about their meaning.

```rust
/// Step 1: cuts the text into words. "95*km" becomes "95", "*" and "km".
pub fn words(text: &str) -> Vec<String> {
    let mut spaced = String::new();
    for c in text.chars() {
        match c {
            '+' | '*' | '(' | ')' => spaced.extend([' ', c, ' ']),
            _ => spaced.push(c),
        }
    }
    spaced.split_whitespace().map(String::from).collect()
}
```

**Step 2: the tree.** Which parts belong together? In `325 + 95 * km`, the multiplication comes first, although it stands last. The answer is a tree, in which the deepest parts are computed first:

```rust
/// A formula as a tree: what is computed first stands deepest.
#[derive(Debug, Clone, PartialEq)]
pub enum Tree {
    Number(i64),
    Km,
    Add(Box<Tree>, Box<Tree>),
    Multiply(Box<Tree>, Box<Tree>),
}
```

Three small functions build it. Each of them handles one kind of thing, and leaves the finer parts to the next one:

```rust
/// A sum of products: `*` binds more tightly than `+`, because it is handled deeper.
fn sum<'a>(rest: &mut Peekable<impl Iterator<Item = &'a str>>) -> Result<Tree, String> {
    let mut left = product(rest)?;
    while rest.next_if_eq(&"+").is_some() {
        left = Tree::Add(Box::new(left), Box::new(product(rest)?));
    }
    Ok(left)
}

fn product<'a>(rest: &mut Peekable<impl Iterator<Item = &'a str>>) -> Result<Tree, String> {
    let mut left = value(rest)?;
    while rest.next_if_eq(&"*").is_some() {
        left = Tree::Multiply(Box::new(left), Box::new(value(rest)?));
    }
    Ok(left)
}

fn value<'a>(rest: &mut Peekable<impl Iterator<Item = &'a str>>) -> Result<Tree, String> {
    match rest.next() {
        Some("km") => Ok(Tree::Km),
        Some("(") => {
            let inside = sum(rest)?;
            rest.next_if_eq(&")").ok_or("a bracket is still open")?;
            Ok(inside)
        }
        Some(word) => match word.parse() {
            Ok(number) => Ok(Tree::Number(number)),
            Err(_) => Err(format!("{word:?} is unknown")),
        },
        None => Err("the formula ends too early".into()),
    }
}
```

This technique is called **recursive descent**, and many real compilers use it. It also shows where good error messages come from. The compiler always knows what it expects, so it can say what is missing: for `95 * (km` it answers “a bracket is still open”.

**Step 3: simplify.** Whatever does not depend on `km` can be computed now, once, instead of for every ride. 300 + 25 becomes 325:

```rust
/// Step 3: computes now what does not depend on `km`, so that nobody has to do it later.
pub fn simplify(tree: Tree) -> Tree {
    match tree {
        Tree::Add(a, b) => match (simplify(*a), simplify(*b)) {
            (Tree::Number(a), Tree::Number(b)) => Tree::Number(a + b),
            (a, b) => Tree::Add(Box::new(a), Box::new(b)),
        },
```

The multiplication works in the same way. A real compiler has a hundred such steps and more. One of them recognizes a loop that adds the numbers from 1 to 100, and does not leave anything of it:

```rust
#[unsafe(no_mangle)]
pub fn sum_to_100() -> u64 {
    let mut sum = 0;
    for i in 1..=100 {
        sum += i;
    }
    sum
}
```

```text
sum_to_100, x86-64:
   0:	b8 ba 13 00 00       	mov    eax,0x13ba
   5:	c3                   	ret
```

`0x13ba` is 5050, the finished answer. The loop has run in the compiler, and never runs again.

**Step 4: orders.** The program walks through the tree and writes the deepest parts first:

```rust
/// Step 4: writes the orders, the deepest part of the tree first.
pub fn orders(tree: &Tree) -> Vec<Order> {
    let two = |a, b, last| [orders(a), orders(b), vec![last]].concat();
    match tree {
        Tree::Number(n) => vec![Order::Push(*n)],
        Tree::Km => vec![Order::PushKm],
        Tree::Add(a, b) => two(a, b, Order::Add),
        Tree::Multiply(a, b) => two(a, b, Order::Multiply),
    }
}
```

Compare the result with the bytecode of Python in the last section. It is the same program: 325, 95, `km`, multiply, add.

Here the ways part. A compiler such as the one of Rust goes on. It chooses instructions of the real processor, decides which value lives in which register, and writes machine code. An interpreter stops here, and a program like this one runs the orders:

```rust
/// The machine. It takes one order after the other, and keeps the numbers on a pile.
pub fn run(orders: &[Order], km: i64) -> i64 {
    let mut pile = [0; 16];
    let mut height = 0;
    for order in orders {
        match order {
            Order::Push(n) => {
                pile[height] = *n;
                height += 1;
            }
            Order::PushKm => {
                pile[height] = km;
                height += 1;
            }
            Order::Add => {
                height -= 1;
                pile[height - 1] += pile[height];
            }
            Order::Multiply => {
                height -= 1;
                pile[height - 1] *= pile[height];
            }
        }
    }
    pile[0]
}
```

### What each way costs

Now the same price can be computed in several ways. We can walk through the tree again for every ride, run the orders on our small machine, or let the compiler of Rust do everything in advance. `speeds` and `speeds.py` measure the time, and the tool Valgrind counts the machine instructions:

| Way | Machine instructions for one price | Time for one price |
| --- | --- | --- |
| Machine code from Rust | 13 | 0.52 to 0.53 ns |
| Orders on our small machine | 106 | 4.0 to 4.1 ns |
| Walking through the tree | 123 | 8.4 to 8.5 ns |
| Python | 691 | 30 to 45 ns |
| Python with its JIT compiler | Not counted | 25 to 31 ns |

The instructions include the loop around the formula. Three things are worth noticing.

- **Interpreting costs work.** Fetching and decoding an order takes many more instructions than the addition that it orders. This is the price of flexibility, and the machine pays it again for every ride.
- **Python does more than our machine.** Its numbers can be of any size, and `+` can mean something else for every type. Python has to look before it adds. It learns while it runs, and replaces a general order by a special one for whole numbers. Without this trick it would be slower still.
- **Instructions are not time.** The machine code needs 13 instructions, but only 2 ticks of the clock. Modern processors work on several instructions at once. Walking through the tree needs hardly more instructions than the small machine, and twice the time, because the processor has to follow pointers from one part of the tree to the next.

## [L3] How it works inside: memory and guesses

### A paper chase through the memory

How can a program measure the distance to its own memory? It must make the processor wait, and that is not easy, because the processor does everything to avoid it. The function `chase` lays a trail: every place holds the address of the next one, in random order. The processor cannot know where to go before the last answer has arrived.

```rust
/// Fills `bytes` of memory with a paper chase: each line tells where the next one is, in random
/// order. So the processor cannot guess the next address, and has to wait for every answer.
fn chase(bytes: usize, dice: &mut Dice) -> f64 {
    let lines = bytes / 64;
    let mut order: Vec<usize> = (0..lines).collect();
    for i in (1..lines).rev() {
        order.swap(i, dice.roll(i + 1));
    }
    let mut memory = vec![0_usize; lines * LINE];
    for (i, line) in order.iter().enumerate() {
        memory[line * LINE] = order[(i + 1) % lines] * LINE;
    }
    drop(order);
    let mut here = 0;
    let mut walk = |steps| (0..steps).for_each(|_| here = memory[here]);
    walk(lines.min(STEPS)); // the first round fills the caches
    let start = Instant::now();
    walk(STEPS);
    let time = start.elapsed().as_nanos() as f64 / STEPS as f64;
    black_box(here);
    time
}
```

The program repeats this for more and more memory, from 4 KiB to 768 MiB:

![Each cache is a step: 1.3 ns, then about 5 ns, then more than 150 ns. The distance of memory, measured · a paper chase through more and more memory](images/02-2-each-cache-is-a-step-1.png)

*The distance of memory, measured · a paper chase through more and more memory*

The curve is a staircase, and each step is the end of a cache. As long as the whole trail fits into the first cache of 48 KiB, every number arrives after 1.3 ns, or 5 ticks. Up to 2 MiB, the second cache answers after about 5 ns. Beyond it, more and more answers come from far away: from a third cache, which this machine shares with other virtual machines, and from the main memory. Because of the neighbours, these times change from run to run.

Three rules of the hardware explain what programmers feel in practice.

- **Memory travels in lines of 64 bytes.** Whoever asks for one number of 8 bytes gets its seven neighbours as well. So data that is used together should lie together.
- **The processor looks ahead.** When a program reads one line after the other, the processor notices the pattern and fetches the next lines before anybody has asked. At the end, `latency` reads half a gibibyte in order, and each number costs only 0.6 to 0.7 ns. In random order it cost 171 to 260 ns. It is the same memory, and a factor of more than 200 for each number.
- **Bandwidth is not latency.** Reading in order brings 12 to 14 gigabytes per second. This is how wide the road is. How long the first car needs is another question, and no wider road makes it shorter.

### Guessing at every `if`

There is a second reason to wait. A processor works on many instructions at the same time, each in a different stage, as on an assembly line. When it meets an `if`, it does not know yet which instructions come next. It cannot stop the line, so it guesses, and it goes on with the more likely side. If the guess was right, no time is lost. If it was wrong, it throws the half-finished work away and starts again.

This function counts expensive rides. It runs over the same ten million prices twice, once in random order and once sorted:

```rust
/// How many rides cost more than `limit`? `black_box` keeps the `if` in the machine code.
fn expensive(cents: &[u32], limit: u32) -> u32 {
    let mut count = 0;
    for &c in cents {
        if c > limit {
            count = black_box(count + 1);
        }
    }
    count
}
```

```text
random order    3.78 ns for each ride, 4996594 expensive ones
sorted          0.99 ns for each ride, 4996594 expensive ones
```

The work is the same, and so is the answer. But sorted prices are first all cheap and then all expensive, so the guess is nearly always right. In random order, every second guess is wrong. Over four runs, the random order took 3.8 to 3.9 ns for a ride and the sorted one 0.8 to 1.2. Each wrong guess therefore costs about 5 to 6 ns, or around 20 ticks.

Do not sort your data because of this. Usually the compiler finds a way without an `if`. That is why the function needs `black_box`: without it, the difference disappears. But remember the effect when a program is slow for some data and fast for other data of the same size.

## [L3] How it works inside: the stack and the heap

Where does a running program keep its variables? The program `places` asks for the addresses and prints them:

```text
  0x55efcd93f180  the machine code of main
  0x55efcd932395  the text "Lisbon"
  0x55effadddd60  a small box on the heap
  0x55effadddd80  another one
  0x7f4a44fff010  a vector of 10 MiB
  0x7fffaa3cfe98  a variable of main
  0x7fffaa3cfdc0  a variable of a called function
                                               216 bytes below main's variable
```

![A running program keeps its things in regions that lie far apart. The memory of one running program · addresses from one run of the program places](images/02-3-a-running-program-keeps-its-things.png)

*The memory of one running program · addresses from one run of the program places*

The numbers change with every start, because Linux moves the regions to random places. This makes life harder for attackers, who need to know where things are. The order stays the same.

**The stack** works like a pile of plates. When a function is called, it gets a **frame** on the pile, with room for its variables and for the address to which it must return. When it returns, the frame is gone. Nobody has to search for free space, and nobody has to clean up: one register, the stack pointer, moves down by the size of the frame and later up again. This costs almost nothing. The price is discipline. The size of everything must be known when the program is compiled, and nothing can live longer than its function.

**The heap** is for everything else: data whose size is known only while the program runs, or that must survive the function that made it. The program asks a special part of itself, the **allocator**, for a piece of a certain size, and later gives it back. The allocator has to find a free piece and to remember what is taken. That is more work, and pieces that belong together may end up far apart.

Who gives the memory back? The answer divides the languages. In C, the programmer does it by hand, and mistakes are a famous source of crashes and security holes. Python, Java, C# and Go have a **garbage collector**, or count how often something is used, and clean up while the program runs. In Rust, the compiler finds out where the owner of a value disappears, and puts the cleaning order there (chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md)).

In Rust, you decide: a plain `u64`, an array or a struct lives on the stack, unless it is part of something larger. `Box`, `Vec` and `String` keep a small handle on the stack and their content on the heap. In Python, there is no choice. Every object lives on the heap, even a number, and variables hold only its address. This is one more reason why Python has to follow so many pointers.

### When the stack is full

The stack of a program is small, 8 MiB on most Linux systems. A function that calls itself without an end fills it quickly. With the argument `deep`, the program does that:

```text
   20000 calls,  1562 KiB
   40000 calls,  3125 KiB
   60000 calls,  4687 KiB
   80000 calls,  6250 KiB
  100000 calls,  7812 KiB

thread 'main' (6841) has overflowed its stack
fatal runtime error: stack overflow, aborting
```

Each call needs a frame of 80 bytes, so there is room for a little more than 100,000 of them. The compiler of Rust even warns about this function, because it sees that it can never return. Python stops much earlier, after 1,000 nested calls, with a `RecursionError`. This is a safety limit and not the end of the memory.

Recursion is not bad. The compiler of this chapter uses it, because its trees are only a few levels deep. But if the depth depends on data from outside, somebody can send a formula with a million brackets. Then the program needs a limit, or its own pile on the heap (chapter [4.12](12-algorithmic-problem-solving.md)).

## [L3] In practice

### First, build for speed

`cargo build` and `cargo run` make a **debug build**. It is compiled quickly, keeps every variable in memory, checks every calculation, and is easy to examine. With `--release`, the compiler takes more time and uses all of its steps. The difference is large:

| Way | Debug build | Release build |
| --- | --- | --- |
| Machine code | 6.9 to 7.4 ns | 0.52 to 0.53 ns |
| Orders on our small machine | 37 to 43 ns | 4.0 to 4.1 ns |
| Walking through the tree | 22 to 23 ns | 8.4 to 8.5 ns |

Even the order of the last two ways is different. So a measurement of a debug build says nothing about the program that your users get.

### Then look where the time goes

The program `slow.py` plays a small part of Rides. For every request, it finds the nearest of 200 drivers and names a price:

```python
def fare(km: float) -> int:
    return round(325 + 95 * km)


def nearest(place: float, drivers: list[float]) -> float:
    return min(drivers, key=lambda driver: abs(driver - place))


def answer(place: float, km: float, drivers: list[float]) -> tuple[float, int]:
    return nearest(place, drivers), fare(km)
```

Which function should become faster? Even experienced people guess wrong. A **profiler** knows. It looks at the running program many times per second, and writes down which function is running at that moment. Since version 3.15, Python has a good one built in:

```bash
python -m profiling.sampling run --no-summary -l 5 slow.py
```

```text
       nsamples   sample%  tottime (ms)    cumul%  cumtime (ms)  filename:lineno(function)
        417/629      62.5       417.000      94.3       629.000  slow.py:11(nearest)
        204/204      30.6       204.000      30.6       204.000  slow.py:11(nearest.<locals>.<lambda>)
         24/667       3.6        24.000     100.0       667.000  slow.py:23(<module>)
         11/643       1.6        11.000      96.4       643.000  slow.py:15(answer)
            8/8       1.2         8.000       1.2         8.000  slow.py:-1(nearest.<locals>.<lambda>)
```

Read the column `cumul%`. It says in how many of the samples a function was running, or was waiting for a function that it had called. The search for the driver takes 94 percent of the time. The price does not even appear among the first five lines, so it takes about one percent or less. Write `fare` in the fastest language of the world, and nobody will notice.

There is a formula for this, **Amdahl’s law**. If a part takes the share p of the time, and you make it s times as fast, the whole program becomes faster by the factor

```math
\frac{1}{(1 - p) + p / s}
```

For the search, p is 0.943. If it becomes ten times as fast, the program becomes 6.6 times as fast. For the price, p is 0.01 at most. Even if it took no time at all, the whole would gain one percent.

### The right tool

| Question | Tool |
| --- | --- |
| Which function takes the time, in Python? | `python -m profiling.sampling run program.py`, or `attach` with the number of a program that is already running |
| And in Rust, C or C++? | `perf record` and `perf report` on Linux; Instruments on a Mac |
| How many instructions does it need? | `valgrind --tool=callgrind`: slow, but it gives almost the same number every time |
| How long does one small function take? | `timeit` in Python, criterion in Rust (chapter [2.8](../part-02-programming-and-tools/08-numerical-rust.md)) |
| What does the compiler make of this line? | [Compiler Explorer](https://godbolt.org), or our script `listing.sh` |

### How measurements lie

- **The compiler removes the work.** It sees that nobody uses the result, and throws the whole calculation away. Then you measure an empty loop and are proud of it. In Rust, `std::hint::black_box` tells the compiler that a value is needed.
- **The data is too small.** A thousand prices fit into the first cache, ten million do not. Measure with the size that you will really have.
- **The first round is different.** The caches are empty, and a JIT compiler has not started yet. Let the program run for a while before you look at the clock.
- **One run is no result.** Other programs share the machine with you. Repeat the measurement, and give a range, as this chapter does.

### What you see, and what it may mean

| What you see | A likely cause | What helps |
| --- | --- | --- |
| A Rust program is ten times slower than you expected | It is a debug build | `cargo build --release` |
| Twice as much data needs much more than twice the time | The data does not fit into a cache any more, or the method looks at everything again and again | Smaller items, reading in order, a better method (chapter [4.11](11-data-structures-and-algorithms.md)) |
| The program is slow, but the processor has nothing to do | It does not compute, it waits: for a disk, a network, or another program | Fewer and shorter waits (chapters [4.1](01-what-an-application-is.md), [4.3](03-operating-systems.md) and [4.5](05-concurrency.md)) |
| “attempt to multiply with overflow” | A number is too large for its type | `checked_mul`, or a larger type |
| “Segmentation fault” | The program touched an address that is not its own | Look into `unsafe` code, and into libraries written in C |
| “Illegal instruction” | The program was built for a newer processor | Build it for an older family of processors, as shown below |

## [L3–L4] Rust: how data lies in memory

Most programs spend more time waiting for data than calculating with it. So it pays to know how your data lies in memory. In Rust, you can see and choose it.

### Empty bytes

How large is this struct? A `bool` and a `u8` take one byte each, and a `u64` takes 8. Together that is 10.

```rust
struct Small {
    paid: bool,
    cents: u64,
    city: u8,
}
```

```text
bool 1, u8 1, u64 8
Small: 16 bytes
SmallInOrder: 24 bytes
```

It takes 16 bytes, and 24 if the order of the lines is kept. The reason is **alignment**. Processors like to find a number of 8 bytes at an address that can be divided by 8. So the compiler leaves empty bytes between the fields, which are called **padding**. In the order in which it is written, `paid` is followed by 7 empty bytes, and so is `city`. Rust is allowed to change the order. It puts `cents` first, and only 6 bytes stay empty at the end.

`SmallInOrder` is the same struct with the line `#[repr(C)]` above it. This keeps the order, as the language C does. You need it when a program in another language reads the same memory (chapter [2.10](../part-02-programming-and-tools/10-python-and-rust-together.md)). For four million rides, the 8 bytes make a difference of 32 megabytes.

### Safety that costs nothing

```text
Box<u64>: 8, Option<Box<u64>>: 8
String: 24, Ride: 64
```

A `Box` is an address, so it takes 8 bytes. An `Option<Box<u64>>` may also be empty, and still takes 8. A box never lies at the address 0, so Rust uses this impossible value for `None`. Such a free value is called a **niche**. You get the safety of an `Option`, and pay neither memory nor time for it. A `String` takes 24 bytes on the stack: the address of the text, its length, and the room that is reserved for it.

### Four ways to add the same prices

A full ride has more than a price: two places, a driver, a rider and a time. Together that is 64 bytes, as much as one line of the cache. The program `layout` adds the prices of four million rides, which lie in memory in four different ways:

| How the prices lie in memory | Time for each ride |
| --- | --- |
| Only the prices, one after the other, in a `Vec<u64>` | 0.29 to 0.30 ns |
| Only the prices, in a linked list | 2.3 to 2.5 ns |
| Whole rides, one after the other, in a `Vec<Ride>` | 4.0 to 4.1 ns |
| Whole rides, each in a box of its own, in random order | 12.6 to 14.3 ns |

The same four million additions, the same sum, and a factor of more than 40. Three things make the difference.

1. **How much of each line is useful.** In the first case, eight prices arrive with every line. In the third case it is one price, and seven eighths of the memory travels for nothing.
2. **Whether the next address is known.** In a `Vec`, the processor can calculate it and fetch it early. In a linked list, the address stands in the element before. In our list the elements lie one after the other, because they were made in this order. That is the best case. After many changes, a list looks more like the last row.
3. **Whether several numbers fit into one step.** Processors have special registers for two, four or more numbers, and add them with a single instruction. This is called **SIMD** (chapter [2.8](../part-02-programming-and-tools/08-numerical-rust.md)). It needs the numbers side by side.

Tables for analysis therefore keep every column together, as Polars does (chapter [2.4](../part-02-programming-and-tools/04-tabular-data-tools.md)) and as data warehouses do (chapter 10.5). If you need the whole ride at once, for example to show it on a screen, one struct for each ride is the better choice. Ask what is read together, and put that together.

### Habits that follow

- Use `Vec` unless you have a reason not to. A `LinkedList` is almost never faster.
- Prefer `Vec<Ride>` to `Vec<Box<Ride>>`.
- If you know how many elements will come, reserve the room at once with `Vec::with_capacity`. Otherwise a growing vector must move again and again.
- Every `clone` of a `String` or a `Vec` asks the allocator for new memory. In a loop that runs millions of times, borrow instead.

## [L4] Guarantees and limits

### What a compiler promises

A compiler changes your program a great deal. It may remove loops, reorder calculations and merge functions. One rule holds it back, and it is called the **as-if rule**: the finished program must behave as if every line had been executed as written. This means its output, its files, and what it sends to others.

Time is not part of the promise. Neither is work that nobody can see. This has a consequence for security. A program that fills a password with zeros before it gives the memory back does something invisible, and the compiler may remove it. Libraries for secrets therefore use special commands that must not be removed.

### Numbers have an end

The largest `u64` is 18,446,744,073,709,551,615. What happens to a price for 200,000,000,000,000,000 kilometres?

```rust
fn main() {
    let km: u64 = black_box(200_000_000_000_000_000);
    println!("checked: {:?}", km.checked_mul(95));
    println!("95 * km = {}", 95 * km);
}
```

```text
debug:
checked: None

thread 'main' (6842) panicked at src/bin/overflow.rs:8:30:
attempt to multiply with overflow
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
release:
checked: None
95 * km = 553255926290448384
```

The debug build stops. The release build starts again at zero, like the counter of an old car, and prints a price that is wrong but looks fine. Whenever a number comes from outside, use `checked_mul`, or `saturating_mul`, which stops at the largest value. Or switch the check on for release builds too, with `overflow-checks = true` in `Cargo.toml`.

| Language | What happens when a whole number is too large |
| --- | --- |
| Rust | Defined: a panic in debug builds, and a new start at the smallest value in release builds |
| C and C++, numbers with a sign | Undefined: anything may happen |
| Java, C# | A new start at the smallest value. C# can check it on request |
| Python | Nothing: its whole numbers grow as long as there is memory |
| JavaScript | Numbers above 9,007,199,254,740,991 lose their last digits |

### Undefined behaviour

C, C++ and the `unsafe` parts of Rust have rules that no compiler checks, for example: never read behind the end of an array, and never use memory that you have given back. The compiler trusts you, and builds its improvements on this trust. If you break such a rule, the program has **undefined behaviour**. It may crash. It may go on with wrong numbers. It may work for years, until the next version of the compiler uses the trust in a new way.

Safe Rust makes a strong promise: a program without `unsafe` has no undefined behaviour, as long as the compiler and the `unsafe` parts of its libraries are correct. This promise is one of the main reasons why companies move system software to Rust.

### What no compiler can know

In exercise 3, our tiny computer runs without an end. Could a clever compiler warn about every such program? No. In 1936, Alan Turing proved that no program can decide for all other programs whether they will ever stop. This is the **halting problem**, and many other questions about programs share its fate.

Compilers live with it by being careful. If they are not sure that a change is safe, they do not make it. And if Rust is not sure that your use of a reference is safe, it refuses the program, even if you know better.

### When guesses leave traces

When the processor guesses wrongly at an `if`, it throws the results away. But the data that it has loaded in the meantime stays in the cache. Whoever measures how quickly a number arrives can find out what was loaded, and so read things that were never meant for them. In January 2018, researchers made this public under the name **Spectre**. It concerned nearly every fast processor in the world, because all of them guess.

Since then, processors, operating systems, compilers and browsers contain countermeasures, and some of them cost speed. The lesson goes further than this one attack: time is also an output. A function that compares passwords letter by letter, and stops at the first wrong one, tells an attacker how many letters were right (chapter [4.9](09-cryptography-and-https.md)).

### Distance is a law of nature

In one tick of our machine, 0.262 nanoseconds, light travels 7.9 centimetres. Signals in a chip are slower, and an answer has to come back as well. So memory that answers within a few ticks must be close, and only little room is close. This is why there are several caches and not one large and fast memory. No invention will change that.

The clock has reached a limit too. Until about 2005, processors became faster with every year because their ticks became shorter. Then the heat became too great, and since then the number of ticks has grown only little. What has grown is the number of cores. To use them, a program must do several things at the same time, and that is a craft of its own (chapter [4.5](05-concurrency.md)).

## [L4] At scale and in production

### Which processor do you build for?

A compiled program works on one family of processors. A team whose laptops have ARM64 and whose servers have x86-64 therefore builds twice, or builds on one machine for the other. In Rust, `rustup target add aarch64-unknown-linux-gnu` prepares the second family. That is how `listing.sh` writes machine code for a phone on an ordinary server. The images of containers, too, are built for each family separately (chapter 9.4).

Within a family, there are generations. Unless you say something else, the compiler of Rust writes code that runs on every x86-64 processor since 2003. So it does not use what came later. The program `wide.rs` looks for the highest of 8,000 prices, and `wide.sh` builds it twice:

| Built for | Time for each price |
| --- | --- |
| `x86-64`: every processor of the family | 0.18 ns |
| `x86-64-v3`: processors with the wider registers that came around 2013 | 0.02 to 0.03 ns |

The same source text is five to ten times as fast, for two reasons. One instruction now works on eight prices instead of four. And there is a single instruction that keeps the larger one of two such prices, for which the oldest processors need several. You choose the generation with `-C target-cpu=x86-64-v3`, or with `native` for exactly the machine on which you build.

The danger is the other direction. On an older processor, this program ends with “Illegal instruction”. That may happen years later, on the one old server in the data centre. So choose the oldest generation that you really have, and write it down. Libraries such as NumPy take a third way: they contain several versions of their most important functions, and choose when the program starts.

### How large, and how quickly there?

A program that prints a single line, built in five ways:

| Build | Size |
| --- | --- |
| `rustc` without options | 4,388 KiB |
| `rustc -O` | 4,387 KiB |
| `cargo build --release` | 434 KiB |
| The same, without the names of the functions: `strip=symbols` | 329 KiB |
| With every option that saves room | 276 KiB |

Most of the size is not machine code, but information for people who look for mistakes. You need it when a crash must be explained. So keep the full version in a safe place, and send the small one to the servers.

How long does it take until a program has started, printed its line, and ended?

| Program | Time |
| --- | --- |
| Rust | 1.2 to 1.3 ms |
| Python | 11 to 14 ms |
| Python with `import numpy` | 65 to 81 ms |

For a server that runs for weeks, this is unimportant. It matters for tools on the command line, for tests, and for services that are started for a single request, which are called **serverless** (chapter 9.7). There, people speak of a **cold start**.

### The last word of a program

Every program leaves a number behind when it ends, its **exit status**. In production, this number is often the only thing that you know about a crash. The script `statuses.sh` ends eight programs in eight ways:

```text
0  Python: all went well
1  Python: a division by zero
101  Rust: a panic, because a number was too large
132  a program meets an instruction that it does not know
134  Rust: the stack is full
137  somebody ends a program by force
139  Python reads the address 0
143  somebody asks a program to end
```

Zero means success, and everything else is a kind of failure. Numbers above 128 usually mean that the operating system has ended the program with a **signal**. Subtract 128, and you have the number of the signal: 137 is signal 9, KILL. If you see 137 and nobody has pressed a button, the machine was probably out of memory, and Linux has ended the program to save the others (chapter [4.3](03-operating-systems.md)).

The line with 139 shows that even a Python program can crash like this. Python itself does not touch foreign memory, but the libraries underneath are written in C, C++ or Rust.

### Looking for lost time on running servers

A profiler that takes samples costs very little. So large companies let one run all the time, on a small part of their servers, and collect the results. This is called **continuous profiling**. It shows which function costs the most money in the whole company, and after every new version it shows what has become slower. For a single Python server, `python -m profiling.sampling attach` with its process number does the same for a few seconds.

Before you change the language or buy larger machines, find out whether your program calculates or waits. A server like Rides mostly waits, for the network and for its database (chapter [4.1](01-what-an-application-is.md)). For such a program, the price of 30 nanoseconds in Python instead of half a nanosecond in Rust hardly matters. For a program that adds up the rides of a whole year, or trains a model, it decides whether the work takes a minute or an hour.

## Summary

- A processor repeats three steps: fetch an instruction, understand it, execute it. Everything that a computer does is made of such small steps.
- A program and its data lie in the same memory, as numbers. A compiler translates your text into these numbers in advance. An interpreter reads orders while the program runs, and pays for it with more instructions.
- Memory is a matter of distance. The first cache answers in about one nanosecond, the main memory in more than a hundred. Data that is used together should lie together.
- Variables of running functions live on the stack, which is quick but small. Data that must live longer, or whose size is not known in advance, lives on the heap.
- Measure before you change anything: a release build, real amounts of data, several runs. Then work on the part that takes the time.

### The words of this chapter

| Word | Meaning |
| --- | --- |
| Processor, core | The part that executes instructions; one of several such parts on the same chip |
| Register, cache, memory | Places for data, from tiny and immediate to large and far away |
| Machine code, assembly | Instructions as numbers; the same instructions as words |
| Bytecode | Orders for a machine that exists only as a program |
| Compiler, interpreter, JIT | Translates in advance; executes order by order; translates while the program runs |
| Stack, frame | The pile for running functions; the part of it that belongs to one call |
| Heap, allocator | The memory for everything else; the part of the program that hands it out |
| Cache line | A block of memory that travels as a whole, usually 64 bytes |
| Branch prediction | The processor guesses how an `if` will end, and goes on at once |
| Debug build, release build | Made for finding mistakes; made for speed |
| Profiler | A tool that shows where a program spends its time |
| Undefined behaviour | A broken rule that no compiler reports, after which anything may happen |
| Exit status | The number that a program leaves behind: 0 means success |

## Exercises

1. **L1.** “My computer has 4 GHz, so it does 4 billion calculations per second,” says a friend. What is right about this, and what is missing?
2. **L1.** A program for a Windows laptop does not run on a phone, but a web page opens on both. Give two reasons for the first, and one for the second.
3. **L2.** Write 0 into box 22 of the tiny computer, and run it. What happens to a ride without kilometres? Repair the program.
4. **L2.** How many steps does the tiny computer need for 100 kilometres? What does this tell you about the instruction `imul`?
5. **L2.** Write the number 610 in hexadecimal. Which four bytes stand in the memory, from the first to the last?
6. **L3.** Teach our compiler to subtract, so that `95 * km - 20` works. Which of the four steps must change? Test that `10 - 3 - 2` gives 5 and not 9.
7. **L3.** You want to read each of 67 million numbers once, half a gibibyte in total. Use the measurements of this chapter to estimate the time in order, and the time when you jump to a random place for every number.
8. **L3.** In one of our runs, machine code took 0.53 ns for a price and Python took 30.0 ns. How many instructions did the processor finish in each tick of 0.263 ns? What does this say about the reason why Python is slower?
9. **L3.** How many bytes does this struct take in Rust, and how many with `#[repr(C)]`?

   ```rust
   struct Stop {
       kind: u8,
       number: u32,
       open: u8,
       id: u64,
   }
   ```

10. **L4.** A service ends again and again. One day its exit status is 137, and on another day it is 139. What do you look at first in each case?
11. **L4.** Somebody measures a billion prices with this loop, and reports 48 nanoseconds for all of them. What went wrong, and how do you repair it?

    ```rust
    let start = Instant::now();
    for km in 0..1_000_000_000_u64 {
        let _price = 325 + 95 * km;
    }
    println!("{:?}", start.elapsed());
    ```

### Answer sketches

The answers to 3, 4, 6, 9 and 11 were tried out, and their programs lie next to those of the chapter. The output for 3, 4 and 8 is in `exercises.out`, and the solution of 6 in `exercise_6.patch`.

1. The clock really ticks 4 billion times per second. But in one tick, a processor can finish several instructions, so it may do more. And while it waits for the main memory, hundreds of ticks pass without any result, so it may do much less. What counts is the program.
2. The laptop has an x86-64 processor and the phone has an ARM64 one, so the instructions are different. And the program asks Windows for windows, files and connections, which a phone does not know (chapter [4.3](03-operating-systems.md)). A web page arrives as text, and the browser of each device translates it for its own processor.
3. The program never ends. It adds one kilometre before it checks, and then goes from 0 to −1, which is not zero either. After 1,000 steps, the price stands at 13,910 cents. The check must come before the work: load the kilometres first, and jump to the work only if some are left. The repaired program in `exercises.py` needs 3 steps for 0 kilometres and 33 steps for 3.
4. 7 × 100 + 1 = 701 steps, and the price is 9,825 cents. With additions alone, the work grows with the number. A real processor has a part of its own for multiplication, and it needs the same few ticks for 3 kilometres and for 3 million.
5. 610 = 2 × 256 + 6 × 16 + 2, so it is `0x262`. The lowest byte comes first: `62 02 00 00`.
6. All of them, but each only a little. Step 1 must know the sign, step 2 needs a new kind of tree, step 3 can calculate two known numbers, and step 4 and the machine need one more order. The only difficult place is `sum`. It must go from left to right and accept both signs:

   ```rust
   while let Some(sign) = rest.next_if(|word| ["+", "-"].contains(word)) {
       let right = Box::new(product(rest)?);
       left = match sign {
           "+" => Tree::Add(Box::new(left), right),
           _ => Tree::Subtract(Box::new(left), right),
       };
   }
   ```

7. In order: 67 million × 0.6 to 0.7 ns, or about 0.04 seconds. By jumping: 67 million × 171 to 260 ns, or 11 to 17 seconds. The method decides, and not the language.
8. Machine code: 13 instructions in 2.0 ticks, or about 6 per tick. Python: 691 instructions in 114 ticks, also about 6 per tick. The processor works equally well in both cases. Python is slower because it gives the processor 53 times as many instructions for the same price.
9. In C, 24 bytes: 1, then 3 empty, 4, then 1, then 7 empty, 8. In Rust, 16 bytes: 8, 4, 1, 1, and 2 empty ones at the end.
10. 137 means that somebody ended the service by force. Look at its use of memory first, and at the limit that the container or the machine sets. 139 means that it touched an address that is not its own. Look for a new version of a library that is written in C or C++, and for new `unsafe` code.
11. Nobody uses the prices, so the compiler has removed the whole loop, and the clock has measured nothing. Write `black_box(325 + 95 * black_box(km))` in the loop. Now the billion prices take 0.3 seconds. Whenever a result looks too good, look at the machine code.

## Interview questions

**L1. What is the difference between a compiler and an interpreter?** A compiler translates the whole program into machine code before it runs. An interpreter is itself a program: it reads the orders of your program and executes them one by one. Many languages mix both. Java is compiled into bytecode first, and a JIT compiler translates the busy parts into machine code while the program runs.

**L1. Why does a computer have caches, and not simply a large and fast memory?** Fast memory must be close to the processor, and there is only little room nearby. So there are several levels: small and fast ones close by, large and slow ones farther away. This works because programs often use the same data again, and the data next to it.

**L2. What are the stack and the heap?** The stack holds the variables of the functions that are running. Every call adds a frame, and every return removes one. This is very quick, but the sizes must be known in advance, and the space is small. The heap holds data of any size for as long as it is needed. An allocator must find room for it, and somebody must give it back: the programmer, a garbage collector, or in Rust the rules of ownership.

**L2. Why is a program in Python slower than the same program in Rust? When does it not matter?** Python executes bytecode, looks at the type of every value before it uses it, and follows pointers to objects all over the heap. For one price, that was 691 machine instructions instead of 13. It does not matter when the program mostly waits for a network or a database, or when the heavy work is done by a library such as NumPy, which is written in C.

**L3. Two loops add the same numbers. One is ten times slower. How is that possible?** They read the memory in different orders. The fast one goes through it line by line: every line brings eight numbers, and the processor fetches the next ones in advance. The slow one jumps, for example down the columns of a large table that is stored by rows, so that every number needs a line of its own. A third reason may be SIMD, which only works on numbers that lie side by side.

**L3. What does a processor do when it meets an `if`?** It guesses the result from what happened there before, and goes on with the instructions of that side. If the guess was wrong, it throws the work away and loses around 20 ticks. So a branch that nearly always goes the same way is almost free, and one that depends on random data is expensive.

**L3. After a new version, your service needs twice as much processor time. What do you do?** Compare before you guess. Take a profile of the old and of the new version under the same load, and look for the function whose share has grown. Check whether it is a release build with the same options. Then look at the changes in and around that function. Repair one thing, measure again, and keep the measurement as a test for later versions.

**L4. What is undefined behaviour, and how does Rust deal with it?** Some rules of C and C++ are not checked, such as the end of an array or the life of a pointer. The compiler assumes that nobody breaks them, and uses this for its improvements. If a program breaks one, nothing about its result is guaranteed. Safe Rust excludes this with types, ownership and checks while the program runs. Where that is not enough, the programmer writes `unsafe` and takes the responsibility for a small and marked piece of code.

**L4. What did Spectre teach us?** That a computer can keep every rule about results and still reveal secrets. A processor that guesses wrongly throws the results away, but the cache remembers which data was loaded, and a clock can make it visible. Since then, time counts as an output when people design processors, browsers and code for encryption.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1 | Charles Petzold, [*Code: The Hidden Language of Computer Hardware and Software*](https://codehiddenlanguage.com), 2nd edition (Microsoft Press, 2022) | From two torches to a working processor, without any previous knowledge |
| L1–L2 | Noam Nisan and Shimon Schocken, [*The Elements of Computing Systems*](https://www.nand2tetris.org), 2nd edition (MIT Press, 2021) | Build a whole computer yourself, from a single logic gate to a game |
| L2–L3 | Robert Nystrom, [*Crafting Interpreters*](https://craftinginterpreters.com) (2021), free on the web | A complete language, built twice: once by walking through the tree, and once with bytecode |
| L2–L4 | Randal Bryant and David O’Hallaron, [*Computer Systems: A Programmer’s Perspective*](https://csapp.cs.cmu.edu), 3rd edition (Pearson, 2015) | The classic about everything in this chapter and the next one |
| L3 | Nicholas Nethercote and others, [*The Rust Performance Book*](https://nnethercote.github.io/perf-book/) | Short and practical: build options, profilers, and data in memory |
| L3–L4 | Ulrich Drepper, [*What every programmer should know about memory*](https://lwn.net/Articles/250967/) (2007) | Where the staircase comes from. The numbers are old, the ideas are not |
| L4 | Paul Kocher and others, [*Spectre Attacks: Exploiting Speculative Execution*](https://arxiv.org/abs/1801.01203) (2019) | The original paper, and surprisingly readable |
| L4–L5 | John Hennessy, David Patterson and Christos Kozyrakis, *Computer Architecture*, 7th edition (Morgan Kaufmann, 2025) | How the people think who design processors |

In this chapter, one program had the whole computer for itself. In reality, hundreds of them share it, and none of them may touch the memory of another. Who makes sure of that? The next chapter is about operating systems (4.3).

---

[Contents](../README.md) · [Part IV](README.md) · [← 4.1 What an application is](01-what-an-application-is.md) · [4.3 Operating systems →](03-operating-systems.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
