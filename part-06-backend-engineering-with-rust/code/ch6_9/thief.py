"""Eight ways to prove who you are, and ten thieves. Who gets in?

python3.15 thief.py            the whole table
python3.15 thief.py 4 c        how the third thief gets past the fourth door

The rules are ours, in plain words. The program only finds out what follows from them. So if
you do not believe a line, change it, and look at the table again."""

import sys
from collections.abc import Iterable, Iterator

RULES = """
he knows her password from another house -> he knows her password
he has read our tables + our tables hold her password, stirred -> he guesses until one fits
he guesses until one fits -> he knows her password
he has taken over the account that copies her keys -> he finds her password there
he has her phone, and its number -> he finds her password there
he finds her password there -> he knows her password
he has a false door -> she stands at the false door

our house asks for her password + she stands at the false door -> she types her password there
she types her password there -> he knows her password
our house asks for her password + he knows her password -> our house believes her password

our house asks for the digits -> our house sends a message to her number
our house sends a message to her number + he has taken over her number -> he knows the digits
our house sends a message to her number + he has her phone, locked -> the digits light up on it
our house sends a message to her number + he has her phone, and its number -> the digits light up on it
the digits light up on it -> he knows the digits
our house sends a message to her number + she stands at the false door -> she types them there
she types them there -> he knows the digits
he knows the digits -> our house believes the digits

our house asks for the code + she stands at the false door -> she types the code of her app there
she types the code of her app there -> he knows the code
he has read our tables + our tables hold the secret of her app -> he knows the code
he has her phone, and its number + our house asks for the code -> he knows the code
our house asks for the code + he knows the code -> our house believes the code

our house asks for a tap -> her phone asks: is this you?
her phone asks: is this you? + she stands at the false door -> she taps yes
her phone asks: is this you? + he asks until she is tired -> she taps yes
her phone asks: is this you? + he has her phone, and its number -> he taps yes himself
he taps yes himself -> our house believes a tap
she taps yes -> our house believes a tap

our house asks for a number -> our house shows him a number
our house shows him a number + she stands at the false door -> the false door shows it to her
the false door shows it to her -> she types it into her phone
she types it into her phone -> our house believes a number
our house shows him a number + he has her phone, and its number -> he types it into her phone
he types it into her phone -> our house believes a number

our house asks for a seal -> our house gives him a question
our house gives him a question + she stands at the false door -> the false door passes it on
the false door passes it on -> her browser writes the name of the false door beside it
her browser writes the name of the false door beside it -> her phone has no key for this name
our house gives him a question + he has her phone, locked -> her phone waits for her finger
our house gives him a question + he has her phone, and its number + her key lies in her phone -> he makes a seal
he has taken over the account that copies her keys + her key lies in her phone -> he has a copy of it
our house gives him a question + he has a copy of it -> he makes a seal
he makes a seal -> our house believes a seal
he has read our tables + our tables hold one half of her key -> he can check a seal, and not make one

he sits in her browser -> he waits until she is in
he waits until she is in -> he copies her badge
he copies her badge -> he is in
he calls our help desk -> he says that he has lost everything
he says that he has lost everything -> our help desk makes a new key for him
our help desk makes a new key for him -> he is in
"""
DOORS = {
    "a password": ["her password"],
    "digits in a message": ["the digits"],
    "a password, and digits in a message": ["her password", "the digits"],
    "a password, and a code from an app": ["her password", "the code"],
    "a password, and a tap on the phone": ["her password", "a tap"],
    "a password, and a number to type over": ["her password", "a number"],
    "a passkey in her phone": ["a seal"],
    "a key on her key ring, and its number": ["a seal"],
}
THIEVES = {
    "a": "he knows her password from another house",
    "b": "he has read our tables",
    "c": "he has a false door",
    "d": "he has taken over her number",
    "e": "he has her phone, locked",
    "f": "he has her phone, and its number",
    "g": "he asks until she is tired",
    "h": "he has taken over the account that copies her keys",
    "i": "he sits in her browser",
    "j": "he calls our help desk",
}
AT_THE_BEGINNING = {
    "her password": "our tables hold her password, stirred",
    "the code": "our tables hold the secret of her app",
    "a seal": "our tables hold one half of her key",
    "a passkey in her phone": "her key lies in her phone",
}

IN = "he is in"

type Rule = tuple[tuple[str, ...], str]
type Steps = dict[str, tuple[str, ...]]  # what has happened, and why


def rules(text: str) -> Iterator[Rule]:
    for line in filter(None, text.splitlines()):
        before, after = line.split(" -> ")
        yield tuple(before.split(" + ")), after


def door(proofs: list[str]) -> Iterator[Rule]:
    """The door asks for one proof after the other. Only the right one leads to the next."""
    before = "he stands at our door"
    for proof in proofs:
        yield (before,), f"our house asks for {proof}"
        before = f"our house believes {proof}"
    yield (before,), IN


def follow(name: str, thieves: Iterable[str]) -> Steps:
    """Everything that can happen, until nothing new comes any more."""
    known = [*rules(RULES), *door(DOORS[name])]
    begin = [THIEVES[thief] for thief in thieves] + ["he stands at our door"]
    begin += [
        AT_THE_BEGINNING[word]
        for word in (name, *DOORS[name])
        if word in AT_THE_BEGINNING
    ]
    steps: Steps = dict.fromkeys(begin, ())
    while new := {
        end: needs
        for needs, end in known
        if end not in steps and all(need in steps for need in needs)
    }:
        steps |= new
    return steps


def why(steps: Steps, end: str) -> list[str]:
    """The way back from the end to the beginning."""
    way: list[str] = []
    for before in steps[end]:
        way += [step for step in why(steps, before) if step not in way]
    return [*way, end]


def mark(name: str, thief: str) -> str:
    """Is he in, alone or together with the first thief?"""
    if IN in follow(name, thief):
        return "IN"
    return (
        "+a" if IN in follow(name, "a" + thief) and IN not in follow(name, "a") else "-"
    )


def main() -> None:
    print(" " * 42 + "".join(f"{thief:>4}" for thief in THIEVES))
    for number, name in enumerate(DOORS, 1):
        marks = "".join(f"{mark(name, thief):>4}" for thief in THIEVES)
        print(f"{number} {name:40}{marks}")
    print()
    for thief, words in THIEVES.items():
        print(f"    {thief}  {words}")


if __name__ == "__main__":
    match sys.argv[1:]:
        case []:
            main()
        case [number, thieves]:
            steps = follow([*DOORS][int(number) - 1], thieves)
            print("\n".join(why(steps, IN) if IN in steps else steps))
