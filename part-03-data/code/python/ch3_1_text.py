"""Chapter 3.1, layer 2: text is a sequence of code points stored as bytes, and the two do not line up."""

import unicodedata

# 1. Characters, code points and bytes
SAMPLES = [
    ("cafe", "cafe"),
    ("café", "café"),
    ("euro sign", "€"),
    ("thumbs up", "👍"),
    # man, zero-width joiner, woman, joiner, girl: shown as one picture
    ("family", "👨\N{ZERO WIDTH JOINER}👩\N{ZERO WIDTH JOINER}👧"),
]
print(f"1. {'text':<10} {'code points':>11} {'UTF-8 bytes':>11}   code points")
for label, text in SAMPLES:
    points = " ".join(f"U+{ord(c):04X}" for c in text)
    print(f"   {label:<10} {len(text):>11} {len(text.encode()):>11}   {points}")
print(f"   the bytes of 'café': {list('café'.encode())}")

# 2. The same word written two ways
nfc = unicodedata.normalize("NFC", "café")  # é as one code point
nfd = unicodedata.normalize("NFD", "café")  # e followed by a combining accent
print(
    f"2. composed {len(nfc)} code points, decomposed {len(nfd)}; they print alike: {nfc} {nfd}"
)
print(
    f"   equal as Python strings: {nfc == nfd}; equal after NFC on both: {unicodedata.normalize('NFC', nfd) == nfc}"
)

# 3. Changing case is a language question, not a character question
print(
    f"3. 'İstanbul'.lower() has {len('İstanbul'.lower())} code points, not 8: {[f'U+{ord(c):04X}' for c in 'İstanbul'.lower()[:2]]}"
)
print(
    f"   'I'.lower() = {'I'.lower()!r}; in Turkish the lower case of I is 'ı' (U+0131)"
)
print(
    f"   'Straße'.upper() = {'Straße'.upper()!r}; 'Straße'.casefold() = {'Straße'.casefold()!r}"
)

# 4. Text that looks the same and is not
plain, nbsp = "10 km", "10\N{NO-BREAK SPACE}km"  # the second is U+00A0
print(f"4. {plain!r} == {nbsp!r}: {plain == nbsp}")
print(
    f"   bytes written as UTF-8 and read as Latin-1: {'café'.encode().decode('latin-1')!r}"
)
print(f"   sorted by code point: {sorted(['zebra', 'apple', 'Apple', 'éclair'])}")
