"""The chapter's data, downloaded once and checked: 70,000 pictures of clothes (Fashion-MNIST,
Xiao, Rasul and Vollgraf, 2017, MIT licence), a heartbeat (SciPy's electrocardiogram, record 208
of the MIT-BIH Arrhythmia Database), and the handwritten digits that come with scikit-learn."""

import gzip
import hashlib
import urllib.request
from pathlib import Path

import numpy as np
from sklearn.datasets import load_digits

type Array = np.ndarray

GITHUB = "https://raw.githubusercontent.com/"
CLOTHES = GITHUB + "zalandoresearch/fashion-mnist/master/data/fashion/"
SOURCES = {
    "train-images-idx3-ubyte.gz": (
        CLOTHES,
        "3aede38d61863908ad78613f6a32ed271626dd12800ba2636569512369268a84",
    ),
    "train-labels-idx1-ubyte.gz": (
        CLOTHES,
        "a04f17134ac03560a47e3764e11b92fc97de4d1bfaf8ba1a3aa29af54cc90845",
    ),
    "t10k-images-idx3-ubyte.gz": (
        CLOTHES,
        "346e55b948d973a97e58d2351dde16a484bd415d4595297633bb08f03db6a073",
    ),
    "t10k-labels-idx1-ubyte.gz": (
        CLOTHES,
        "67da17c76eaffca5446c3361aaab5c3cd6d1c2608764d35dfb1850b086bf8dd5",
    ),
    "ecg.dat": (
        GITHUB + "scipy/dataset-ecg/main/",
        "f20ad3365fb9b7f845d0e5c48b6fe67081377ee466c3a220b7f69f35c8958baf",
    ),
}
RATE = 360  # samples per second of the heartbeat
NAMES = [
    "T-shirt",
    "Trouser",
    "Pullover",
    "Dress",
    "Coat",
    "Sandal",
    "Shirt",
    "Sneaker",
    "Bag",
    "Ankle boot",
]


def fetch(name: str) -> Path:
    """The path of a data file; downloads it into data/ on first use."""
    path = Path(__file__).parent / "data" / name
    folder, digest = SOURCES[name]
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen(folder + name) as response:
            path.write_bytes(response.read())
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit(f"{path} is not the file that this chapter used")
    return path


def clothes(part: str) -> tuple[Array, Array]:
    """The 60,000 pictures of "train" or the 10,000 of "t10k", 784 grey values between 0 and
    1 for each, and their classes (NAMES)."""
    raw = gzip.decompress(fetch(f"{part}-images-idx3-ubyte.gz").read_bytes())
    pictures = np.frombuffer(raw, np.uint8, offset=16).reshape(-1, 784)
    labels = gzip.decompress(fetch(f"{part}-labels-idx1-ubyte.gz").read_bytes())
    return pictures.astype(np.float32) / 255, np.frombuffer(labels, np.uint8, offset=8)


def heartbeat(seconds: int) -> Array:
    """The start of the recording, in millivolts."""
    return (np.load(fetch("ecg.dat"))["ecg"][: seconds * RATE].astype(int) - 1024) / 200


def digits() -> tuple[Array, Array]:
    """1,797 handwritten digits, 64 grey values from 0 to 16 for each, and the digits."""
    return load_digits(return_X_y=True)


if __name__ == "__main__":
    x, y = digits()
    print(f"{len(x):,} digits, {x.shape[1]} features")
    for part in ("train", "t10k"):
        x, y = clothes(part)
        print(
            f"{len(x):,} pictures of clothes, {x.shape[1]} features, {np.bincount(y)}"
        )
    signal = heartbeat(300)
    print(f"{len(signal):,} samples of a heartbeat, {len(signal) / RATE:g} seconds")
