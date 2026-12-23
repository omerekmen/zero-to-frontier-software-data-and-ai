"""Chapter 2.9, layer 6: train and use a BPE tokenizer from Python, with Hugging Face tokenizers.

The Python package is a thin layer over the Rust crate that src/bin/tokenize.rs uses directly.
"""

import sysconfig
import time
from pathlib import Path

from tokenizers import AddedToken, Tokenizer, decoders, models, pre_tokenizers, trainers

# The corpus: the top-level modules of this Python's standard library. The list is saved for the
# Rust program, src/bin/tokenize.rs, so both train on the same files.
files = [str(p) for p in sorted(Path(sysconfig.get_path("stdlib")).glob("*.py"))]
Path("data/corpus_files.txt").write_text("\n".join(files) + "\n")
texts = [Path(f).read_text(encoding="utf-8") for f in files]
mb = sum(len(t.encode()) for t in texts) / 1e6

tok = Tokenizer(models.BPE())
tok.pre_tokenizer = pre_tokenizers.ByteLevel()
tok.decoder = decoders.ByteLevel()
trainer = trainers.BpeTrainer(
    vocab_size=8000,
    min_frequency=2,
    show_progress=False,
    special_tokens=[AddedToken("<|end|>", special=True)],
    initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
)
t = time.perf_counter()
tok.train(files, trainer)
print(
    f"1. trained on {len(files)} files ({mb:.1f} MB) in {time.perf_counter() - t:.2f} s, vocabulary {tok.get_vocab_size()}"
)
tok.save("models/tokenizer_python.json")

line = "def fare(distance_km: float) -> float:"
enc = tok.encode(line)
print(f"2. {line!r} -> {len(enc.ids)} tokens: {enc.tokens}")
print(f"   ids {enc.ids}, decoded back: {tok.decode(enc.ids)!r}")

best = float("inf")
for _ in range(3):
    t = time.perf_counter()
    encs = tok.encode_batch(texts)
    best = min(best, time.perf_counter() - t)
n_tokens = sum(len(e.ids) for e in encs)
print(
    f"3. encode_batch: {n_tokens:,} tokens in {best * 1e3:.0f} ms, {mb / best:.1f} MB/s, {mb * 1e6 / n_tokens:.2f} bytes per token"
)
