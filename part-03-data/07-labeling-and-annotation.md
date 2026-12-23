# 3.7 Labeling and annotation

[Contents](../README.md) · [Part III](README.md) · [← 3.6 Splitting and validation](06-splitting-and-validation.md) · [3.8 Data at scale →](08-data-at-scale.md) · [Code](code/)

Supervised learning learns from labels, and labels are usually the most expensive and least examined part of a dataset. Someone, or something, decided that this ride comment is a complaint, that this image shows a cat, that this payment was fraud. People disagree, get tired, misread guidelines and take shortcuts; rules miss cases; and whatever a model learns, it learns from those decisions, mistakes included. The test set is labelled the same way, so the mistakes also reach the number that judges the model.

This chapter measures what wrong labels cost and how to get good ones for less. The items to label are the ride comments of chapter [3.5](05-feature-engineering.md), whose true ratings are known, so every method can be checked against the truth that a real project never sees. The first layers deal with mistakes: what they do, how several annotators can outvote them, and how a model can point at them. The next two get labels more cheaply, from rules of thumb and from letting the model choose what to label. The last is about data that is generated rather than collected, and about running labeling as an operation.

## Level map

| Layer | Level | Read it if |
| --- | --- | --- |
| Wrong labels | L2 | You train or evaluate on labels made by people or rules |
| Many annotators | L3 | Several people label the same items, or you have to choose and pay annotators |
| Finding wrong labels | L3 | You suspect that some of your labels are wrong and cannot check them all |
| Weak supervision | L4 | Labels are scarce, but rules of thumb are easy to write |
| Active learning | L4 | Every label costs real money or expert time |
| Synthetic data and labeling at scale | L5 | You decide how an organization gets its labels, or are offered generated data |

An L2 reader can stop after the first layer, the summary and the L2 exercises.

## Prerequisites

Chapter [3.5](05-feature-engineering.md) for turning text into features (TF-IDF, word pairs) and for ROC AUC, and chapter [3.6](06-splitting-and-validation.md) for cross-validation and out-of-fold predictions. From Part I: conditional probability and Bayes' rule (chapter [1.7](../part-01-mathematical-foundations/07-probability.md)), which the label models of the second and fourth layers are built on. Expectation-maximization, the algorithm behind the Dawid-Skene model, is explained here as far as it is needed.

The programs were run with Python 3.15.2, Polars 2.2.0, NumPy 2.5.5, scikit-learn 1.10.0 and statsmodels 0.15.0, and Rust 1.100.1 with no external crates, on a Linux machine with 2 cores. Python programs run from the `python` folder after `make_rides.py`.

## [L2] Wrong labels

Label mistakes come in two shapes. Random noise flips labels without regard to the item: a slip of the mouse, a tired annotator. Systematic noise follows a pattern: an annotator who never marks mild complaints, a rule that misses one kind of case. The program trains the same classifier as chapter [3.5](05-feature-engineering.md), TF-IDF over words and word pairs with logistic regression, on labels with each kind of mistake. It scores the result twice: against the true labels, which only a generated dataset has, and against test labels with the same mistakes, which is all a real project can measure.

The comments come from a small module, the generator of chapter [3.5](05-feature-engineering.md) moved into a file of its own, so that every program in this chapter labels the same 33,987 comments:

```python
"""Chapter 3.7: the ride comments of chapter 3.5, as a module the labeling programs share."""

import numpy as np
import polars as pl

GOOD = ["great", "friendly", "clean", "smooth", "quick", "polite"]
BAD = ["late", "rude", "dirty", "detour", "slow", "loud"]
FILLER = ["the", "driver", "car", "ride", "was", "trip", "very", "and", "a", "to"]
FILLER += ["airport", "centre", "music"]


def make_comments(n_rows: int = 40_000, seed: int = 11) -> tuple[list[str], np.ndarray]:
    """One comment per rated ride, written from its rating; returns the texts and ratings."""
    rng = np.random.default_rng(seed)
    ratings = (
        pl.read_parquet("data/rides.parquet", columns=["rating"], n_rows=n_rows)
        .drop_nulls()["rating"]
        .to_numpy()
    )
    texts = []
    for rating in ratings:
        words = list(rng.choice(FILLER, size=rng.integers(3, 7)))
        p_good = (int(rating) - 1) / 4
        for _ in range(rng.integers(1, 3)):
            happy = rng.random() < p_good
            if rng.random() < 0.4:
                words += ["not", rng.choice(BAD if happy else GOOD)]
            else:
                words.append(rng.choice(GOOD if happy else BAD))
        texts.append(" ".join(words))
    return texts, ratings
```

```python
"""Chapter 3.7, layer 1: what wrong labels do to a model, and to the score that judges it."""

import numpy as np
from sklearn.feature_extraction.text import (  # type: ignore[import-untyped]
    TfidfVectorizer,
)
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.metrics import roc_auc_score  # type: ignore[import-untyped]

from ch3_7_comments import make_comments

texts, ratings = make_comments()
low = ratings <= 2  # the label: a complaint, from a ride rated 1 or 2
n_train = 20_000
vec = TfidfVectorizer(ngram_range=(1, 2)).fit(texts[:n_train])
X_train, X_test = vec.transform(texts[:n_train]), vec.transform(texts[n_train:])
y_train, y_test = low[:n_train], low[n_train:]
rng = np.random.default_rng(37)
print(
    f"1. {len(texts):,} comments; {n_train:,} to train, {len(y_test):,} to test; {low.mean():.1%} complaints"
)


def flip(y: np.ndarray, rate_pos: float, rate_neg: float) -> np.ndarray:
    """Wrong labels: each complaint loses its label with rate_pos, each other comment gains one with rate_neg."""
    u = rng.random(len(y))
    return np.where(y, u >= rate_pos, u < rate_neg)


def report(name: str, y_fit: np.ndarray, y_judge: np.ndarray | None = None) -> None:
    """Fit on y_fit; score against the true test labels, and against y_judge if given."""
    model = LogisticRegression(max_iter=2000).fit(X_train, y_fit)
    prob = model.predict_proba(X_test)[:, 1]
    pred = prob >= 0.5
    noisy = (
        ""
        if y_judge is None
        else f", vs noisy test labels {np.mean(pred == y_judge):.3f}"
    )
    print(
        f"   {name:<26} accuracy {np.mean(pred == y_test):.3f}{noisy};"
        f" AUC {roc_auc_score(y_test, prob):.3f}; complaints found {pred[y_test].mean():.1%}"
    )


# 2. Random mistakes, in training labels and in the test labels used to score
print("2. random mistakes both ways, at one rate in training and test labels")
print("   (accuracy, AUC and complaints found are measured against the true labels):")
for rate in [0.0, 0.1, 0.2, 0.3, 0.4]:
    report(
        f"{rate:.0%} of labels flipped",
        flip(y_train, rate, rate),
        flip(y_test, rate, rate),
    )

# 3. One-sided mistakes: annotators who miss complaints
print("3. one-sided mistakes in the training labels: complaints labelled as fine")
for rate in [0.15, 0.3, 0.45]:
    report(f"{rate:.0%} of complaints missed", flip(y_train, rate, 0.0))
```

Output (`python3 ch3_7_noise.py`):

```text
1. 33,987 comments; 20,000 to train, 13,987 to test; 40.0% complaints
2. random mistakes both ways, at one rate in training and test labels
   (accuracy, AUC and complaints found are measured against the true labels):
   0% of labels flipped       accuracy 0.830, vs noisy test labels 0.830; AUC 0.875; complaints found 83.4%
   10% of labels flipped      accuracy 0.825, vs noisy test labels 0.763; AUC 0.873; complaints found 82.8%
   20% of labels flipped      accuracy 0.812, vs noisy test labels 0.688; AUC 0.863; complaints found 80.8%
   30% of labels flipped      accuracy 0.797, vs noisy test labels 0.613; AUC 0.854; complaints found 76.9%
   40% of labels flipped      accuracy 0.711, vs noisy test labels 0.543; AUC 0.769; complaints found 69.0%
3. one-sided mistakes in the training labels: complaints labelled as fine
   15% of complaints missed   accuracy 0.810; AUC 0.874; complaints found 74.5%
   30% of complaints missed   accuracy 0.731; AUC 0.873; complaints found 43.9%
   45% of complaints missed   accuracy 0.630; AUC 0.870; complaints found 10.1%
```

![Flip 30% of labels: true accuracy 0.797, measured on noisy test labels 0.613. ch3_7_noise.py, item 2 · 20,000 training and 13,987 test ride comments generated by ch3_7_comments.py](images/07-1-flip-30-of-labels-true-accuracy.png)

*ch3\_7\_noise.py, item 2 · 20,000 training and 13,987 test ride comments generated by ch3\_7\_comments.py*

**Reading it.**

- **The model tolerates random noise better than the score does.** With 30% of training labels flipped at random, the classifier is still right on 0.797 of test comments, against 0.830 with clean labels. Random mistakes in both directions largely cancel, and the boundary between the classes moves little. Only at 40%, close to the 50% at which labels carry no information at all, does accuracy fall to 0.711.
- **The measured score falls much faster.** Scored against test labels with the same noise, the same model looks like 0.613 at 30%. A model with true accuracy a, scored on labels flipped at rate r, agrees with them on a(1 − r) + (1 − a)r of the items (exercise L2.1), so noisy test labels make a good model look bad and shrink the visible difference between two models. Real benchmarks are not clean either: Curtis Northcutt, Anish Athalye and Jonas Mueller estimated label errors in at least 3.3% of test items on average across ten widely used datasets, about 6% in the ImageNet validation set. Test labels deserve more care than training labels: more annotators, experts, a second pass.
- **One-sided noise breaks the threshold, not the ranking.** When 45% of complaints are labelled as fine, the AUC hardly moves (0.870, against 0.874 when 15% are missed), so the model still ranks complaints above the other comments. But it has learned that complaints are rare, and at the usual cut-off of 0.5 it finds only 10.1% of them. Lowering the cut-off brings most of them back (exercise L2.2): a model trained on one-sided labels needs its threshold chosen on clean labels.
- **Where mistakes come from.** Ambiguous items, such as a 3-star ride with mixed feelings, cause disagreement that no guideline fully removes. Unclear guidelines cause systematic differences between annotators. Fatigue and pressure for speed cause random slips, and incentives cause shortcuts, like the lazy annotator of the next layer. Each needs its own remedy: examples of hard cases in the guidelines, gold questions with known answers mixed into the work, reasonable pace and pay, and regular checks of each annotator's output.

## [L3] Many annotators

When labels matter, items are labelled by more than one person, for two reasons: to measure how reliable the labels are, and to combine several imperfect opinions into a better one. Raw agreement, the share of items two annotators label alike, overstates reliability, because two annotators who both answer "positive" most of the time agree often by chance. Cohen's kappa, introduced by Jacob Cohen in 1960, corrects for this: κ = (pₒ − pₑ) / (1 − pₑ), where pₒ is the observed agreement and pₑ the agreement expected if each annotator labelled at random with their own label frequencies. A kappa of 1 is perfect agreement and 0 is no better than chance. Joseph Fleiss extended the idea in 1971 to many raters per item.

Combining labels by majority vote treats every annotator as equally good. The model of Philip Dawid and Allan Skene, published in 1979 for doctors' diagnoses, instead estimates how often each annotator gives each answer for each true class, a confusion matrix per annotator, without knowing the truth. It uses expectation-maximization (EM): start from the vote shares as a guess of each item's class; estimate every annotator's confusion matrix from that guess (the M step); recompute each item's class probabilities from the annotators' answers, weighted by those matrices with Bayes' rule (the E step); and repeat until nothing changes. The program simulates five annotators labelling 3,000 comments into three classes, negative (1 or 2 stars), neutral (3) and positive (4 or 5), with known confusion matrices.

```python
"""Chapter 3.7, layer 2: five annotators, how much they agree, and how to combine their labels."""

import numpy as np
from sklearn.metrics import cohen_kappa_score  # type: ignore[import-untyped]
from statsmodels.stats.inter_rater import (  # type: ignore[import-untyped]
    aggregate_raters,
    fleiss_kappa,
)

from ch3_7_comments import make_comments

CLASSES = ["negative", "neutral", "positive"]
_, ratings = make_comments()
# The true class of the first 3,000 comments: 1-2 stars, 3 stars, 4-5 stars
truth = np.select([ratings <= 2, ratings == 3], [0, 1], 2)[:3000]
n, K = len(truth), 3
rng = np.random.default_rng(73)


def confusion(correct: float) -> np.ndarray:
    """An annotator right with probability `correct`, whose mistakes go to a neighbouring class."""
    m = np.full((K, K), 0.0)
    for k in range(K):
        m[k, k] = correct
        neighbours = [j for j in (k - 1, k + 1) if 0 <= j < K]
        for j in neighbours:
            m[k, j] = (1 - correct) / len(neighbours)
    return m


# A lazy annotator answers "positive" for 60% of comments that are not positive
lazy = np.array([[0.4, 0.0, 0.6], [0.0, 0.4, 0.6], [0.0, 0.0, 1.0]])
ANNOTATORS = {
    "A expert": confusion(0.90),
    "B good": confusion(0.80),
    "C average": confusion(0.70),
    "D lazy": lazy,
    "E random": np.full((K, K), 1 / K),
}
# Every annotator labels every comment: one column per annotator
labels = np.column_stack(
    [[rng.choice(K, p=m[t]) for t in truth] for m in ANNOTATORS.values()]
)
names = list(ANNOTATORS)
print(
    f"1. {n:,} comments, true classes "
    + ", ".join(f"{c} {np.mean(truth == i):.1%}" for i, c in enumerate(CLASSES))
)

# 2. Each annotator against the truth, and against annotator A
print("2. annotator   accuracy   raw agreement with A   Cohen's kappa with A")
for j, name in enumerate(names):
    acc = np.mean(labels[:, j] == truth)
    raw = np.mean(labels[:, j] == labels[:, 0])
    kappa = cohen_kappa_score(labels[:, j], labels[:, 0])
    print(f"   {name:<11} {acc:8.3f}   {raw:20.3f}   {kappa:20.3f}")

# 3. Agreement of the whole group
table, _ = aggregate_raters(labels)
print(
    f"3. Fleiss' kappa, all five: {fleiss_kappa(table):.3f}; without E: {fleiss_kappa(aggregate_raters(labels[:, :4])[0]):.3f}"
)


# 4. Two ways to combine: majority vote, and Dawid-Skene
def majority(lab: np.ndarray) -> np.ndarray:
    counts = np.stack([(lab == k).sum(axis=1) for k in range(K)], axis=1)
    return counts.argmax(axis=1)  # ties go to the lowest class number


def dawid_skene(lab: np.ndarray, iterations: int = 50) -> tuple[np.ndarray, np.ndarray]:
    """EM estimate of each item's class probabilities and each annotator's confusion matrix."""
    raters = lab.shape[1]
    # onehot[i, r, l] is 1 when rater r gave item i the label l
    onehot = np.stack([lab == k for k in range(K)], axis=2).astype(float)
    T = onehot.sum(axis=1) / raters  # start from the vote shares
    for _ in range(iterations):
        prior = T.mean(axis=0)
        # pi[r, k, l]: probability that rater r says l when the class is k
        pi = np.einsum("ik,irl->rkl", T, onehot) + 0.01
        pi /= pi.sum(axis=2, keepdims=True)
        log_t = np.log(prior) + np.einsum("irl,rkl->ik", onehot, np.log(pi))
        T = np.exp(log_t - log_t.max(axis=1, keepdims=True))
        T /= T.sum(axis=1, keepdims=True)
    return T, pi


vote = majority(labels)
T, pi = dawid_skene(labels)
print(
    f"4. majority vote accuracy {np.mean(vote == truth):.3f}; Dawid-Skene accuracy {np.mean(T.argmax(axis=1) == truth):.3f}"
)
print(
    "   annotator accuracy estimated without the truth (Dawid-Skene) against the real one:"
)
prior = T.mean(axis=0)
for j, name in enumerate(names):
    est = float(np.sum(prior * np.diag(pi[j])))
    print(
        f"   {name:<11} estimated {est:.3f}, real {np.mean(labels[:, j] == truth):.3f}"
    )
# The labels and the result, for the Rust cross-check
np.savetxt("data/labels_5.csv", labels, fmt="%d", delimiter=",")
np.savetxt("data/ds_python.csv", T, fmt="%.17g", delimiter=",")
```

Output (`python3 ch3_7_agreement.py`):

```text
1. 3,000 comments, true classes negative 41.9%, neutral 20.2%, positive 37.9%
2. annotator   accuracy   raw agreement with A   Cohen's kappa with A
   A expert       0.900                  1.000                  1.000
   B good         0.799                  0.734                  0.601
   C average      0.709                  0.663                  0.497
   D lazy         0.632                  0.577                  0.347
   E random       0.338                  0.342                  0.014
3. Fleiss' kappa, all five: 0.231; without E: 0.383
4. majority vote accuracy 0.921; Dawid-Skene accuracy 0.957
   annotator accuracy estimated without the truth (Dawid-Skene) against the real one:
   A expert    estimated 0.897, real 0.900
   B good      estimated 0.799, real 0.799
   C average   estimated 0.713, real 0.709
   D lazy      estimated 0.637, real 0.632
   E random    estimated 0.343, real 0.338
```

**Reading it.**

- **Raw agreement flatters.** The lazy annotator D agrees with the expert on 57.7% of comments; kappa puts that at 0.347. The random annotator E still agrees on 34.2%, by chance alone, and kappa gives 0.014, as it should. Exercise L3.3 takes this to the extreme: two annotators who each say "positive" 90% of the time, independently of each other, agree on 81.9% of items with a kappa of −0.005.
- **Fleiss' kappa grades the team.** It is 0.231 for all five and 0.383 without E. A low kappa is a property of the annotators and the guidelines as much as of the items: on the same comments, better annotators would score higher. Published scales that call one range of kappa "moderate" and another "substantial" are conventions; the level that is enough depends on the task, and is best fixed on a pilot before the real labeling starts.
- **Dawid-Skene beats the vote, and the expert.** The majority vote is right on 0.921 of comments, Dawid-Skene on 0.957, better than the expert alone (0.900). The model learns that E is noise and that D's "positive" means little, and weighs them accordingly, while the vote gives both a full say. Its estimates of each annotator's accuracy, made without the truth, are within 0.005 of the real values, so the same method can rank annotators, set pay or screen out spammers without a gold standard.
- **More annotators help only if they add information.** In exercise L3.4, three middling annotators (B, C and D) combined by Dawid-Skene beat the expert alone, 0.913 against 0.900, and adding the random annotator to the other four changes almost nothing (0.958, then 0.957). Every extra label costs money, so a common design labels everything once, a sample several times to measure agreement, and disputed items again.
- **The model's assumptions.** Dawid-Skene assumes annotators make their mistakes independently, given the true class. Annotators trained together, or tripped by the same ambiguous comment, err together, and the model is then more confident than it should be. EM can also settle on a poor solution when most annotators are bad, which is why it is started from the vote rather than at random.

Both statistics are short enough to write out in full, and a second implementation is a check on the first. The crate `rust/ch3_7` computes Fleiss' kappa and runs the same Dawid-Skene algorithm on the labels the Python program saved: the same start, the same smoothing of 0.01, the same 50 rounds.

```rust
//! Annotator agreement and label aggregation, chapter 3.7: Fleiss' kappa and Dawid-Skene.

/// Fleiss' kappa from a table of counts: one row per item, one column per class,
/// each row summing to the same number of raters.
pub fn fleiss_kappa(table: &[Vec<u32>]) -> f64 {
    let items = table.len() as f64;
    let raters = f64::from(table[0].iter().sum::<u32>());
    let classes = table[0].len();
    let mut agreement = 0.0; // mean over items of the share of agreeing rater pairs
    let mut class_share = vec![0.0; classes];
    for row in table {
        let squares: f64 = row.iter().map(|&c| f64::from(c) * f64::from(c)).sum();
        agreement += (squares - raters) / (raters * (raters - 1.0));
        for (k, &c) in row.iter().enumerate() {
            class_share[k] += f64::from(c);
        }
    }
    agreement /= items;
    let chance: f64 = class_share
        .iter()
        .map(|s| (s / (items * raters)).powi(2))
        .sum();
    (agreement - chance) / (1.0 - chance)
}

/// Dawid-Skene by expectation-maximization. `labels[i][r]` is rater r's class for item i.
/// Returns each item's class probabilities, the same algorithm as the Python version:
/// start from the vote shares, add 0.01 to every confusion count, run `iterations` rounds.
pub fn dawid_skene(labels: &[Vec<usize>], classes: usize, iterations: usize) -> Vec<Vec<f64>> {
    let raters = labels[0].len();
    let mut t: Vec<Vec<f64>> = labels
        .iter()
        .map(|row| {
            let mut p = vec![0.0; classes];
            for &l in row {
                p[l] += 1.0 / raters as f64;
            }
            p
        })
        .collect();
    for _ in 0..iterations {
        // M-step: class prior and each rater's confusion matrix pi[r][k][l]
        let n = t.len() as f64;
        let prior: Vec<f64> = (0..classes)
            .map(|k| t.iter().map(|p| p[k]).sum::<f64>() / n)
            .collect();
        let mut pi = vec![vec![vec![0.01; classes]; classes]; raters];
        for (row, p) in labels.iter().zip(&t) {
            for (r, &l) in row.iter().enumerate() {
                for k in 0..classes {
                    pi[r][k][l] += p[k];
                }
            }
        }
        for rater in &mut pi {
            for given_class in rater.iter_mut() {
                let total: f64 = given_class.iter().sum();
                given_class.iter_mut().for_each(|v| *v /= total);
            }
        }
        // E-step: each item's class probabilities, computed in logs
        for (row, p) in labels.iter().zip(t.iter_mut()) {
            let logs: Vec<f64> = (0..classes)
                .map(|k| {
                    prior[k].ln()
                        + row
                            .iter()
                            .enumerate()
                            .map(|(r, &l)| pi[r][k][l].ln())
                            .sum::<f64>()
                })
                .collect();
            let top = logs.iter().cloned().fold(f64::NEG_INFINITY, f64::max);
            let exps: Vec<f64> = logs.iter().map(|v| (v - top).exp()).collect();
            let total: f64 = exps.iter().sum();
            for (slot, e) in p.iter_mut().zip(exps) {
                *slot = e / total;
            }
        }
    }
    t
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn fleiss_matches_statsmodels() {
        // value from statsmodels.stats.inter_rater.fleiss_kappa on the same table
        let table = vec![
            vec![0, 0, 3],
            vec![0, 3, 0],
            vec![3, 0, 0],
            vec![1, 1, 1],
            vec![2, 1, 0],
            vec![0, 2, 1],
        ];
        assert!((fleiss_kappa(&table) - 0.411_214_953_271_028_1).abs() < 1e-12);
    }

    #[test]
    fn unanimous_items_keep_their_label() {
        let labels = vec![vec![0, 0, 0], vec![1, 1, 1], vec![2, 2, 2], vec![0, 0, 1]];
        let t = dawid_skene(&labels, 3, 20);
        for (i, want) in [0, 1, 2, 0].iter().enumerate() {
            let best = (0..3).max_by(|&a, &b| t[i][a].total_cmp(&t[i][b])).unwrap();
            assert_eq!(best, *want);
        }
    }
}
```

```rust
//! Read the five annotators' labels written by ch3_7_agreement.py, combine them, and time it.

use std::fs;
use std::time::Instant;

use ch3_7::{dawid_skene, fleiss_kappa};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let text = fs::read_to_string("../../python/data/labels_5.csv")?;
    let labels: Vec<Vec<usize>> = text
        .lines()
        .map(|line| line.split(',').map(|v| v.trim().parse()).collect())
        .collect::<Result<_, _>>()?;
    let table = |raters: usize| -> Vec<Vec<u32>> {
        labels
            .iter()
            .map(|row| {
                let mut counts = vec![0; 3];
                for &l in &row[..raters] {
                    counts[l] += 1;
                }
                counts
            })
            .collect()
    };
    println!("{} items, {} raters", labels.len(), labels[0].len());
    println!(
        "Fleiss' kappa, all five: {:.3}; without E: {:.3}",
        fleiss_kappa(&table(5)),
        fleiss_kappa(&table(4))
    );
    let start = Instant::now();
    let t = dawid_skene(&labels, 3, 50);
    let ms = start.elapsed().as_secs_f64() * 1e3;
    let out: String = t
        .iter()
        .map(|p| {
            p.iter()
                .map(|v| format!("{v:.17e}"))
                .collect::<Vec<_>>()
                .join(",")
        })
        .collect::<Vec<_>>()
        .join("\n");
    fs::write("../../python/data/ds_rust.csv", out + "\n")?;
    println!("Dawid-Skene, 50 rounds: {ms:.1} ms");
    Ok(())
}
```

Output (`cargo run --release` in `rust/ch3_7`, the fourth of four runs), then `cargo test --release`:

```text
3000 items, 5 raters
Fleiss' kappa, all five: 0.231; without E: 0.383
Dawid-Skene, 50 rounds: 20.6 ms

running 2 tests
..
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

**Reading it.**

- **The same answers.** Fleiss' kappa is 0.231 and 0.383, as statsmodels gives, and the class probabilities of all 3,000 comments agree with Python's to within 9.4 × 10⁻¹⁶ (exercise L4.6): the last bit of a float, from adding numbers in a different order.
- **Speed.** 50 rounds take 20.6 to 37.4 ms in Rust over four runs, against 65.1 to 79.2 ms with NumPy. NumPy's vectorized `einsum` is not slow, and the difference matters only at the scale of large crowdsourcing platforms, with millions of items and thousands of annotators, where the data no longer fits one array.

## [L3] Finding wrong labels

Checking every label again costs as much as labeling it the first time. A model trained on the labels can point to the ones most worth checking: those it finds unlikely. The probabilities must be out of fold (chapter [3.6](06-splitting-and-validation.md)), each comment scored by a model that never saw its label, or the model will have memorized the wrong labels and believe them. Confident learning, developed by Curtis Northcutt, Lu Jiang and Isaac Chuang, turns this into a rule with a threshold per class: a label is suspect when the model's probability for another class exceeds that class's average self-confidence, the mean probability the model gives the class on items labelled with it. The program flips 10% of 20,000 training labels and asks how many of them each method finds.

```python
"""Chapter 3.7, layer 3: finding the wrong labels with the model's own out-of-fold predictions."""

import numpy as np
from sklearn.feature_extraction.text import (  # type: ignore[import-untyped]
    TfidfVectorizer,
)
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.model_selection import cross_val_predict  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]

from ch3_7_comments import make_comments

texts, ratings = make_comments()
truth = ratings <= 2
n_train = 20_000
rng = np.random.default_rng(5)
wrong = rng.random(n_train) < 0.10  # 10% of the training labels are flipped
given = np.where(wrong, ~truth[:n_train], truth[:n_train])
print(
    f"1. {n_train:,} training labels, {wrong.sum():,} of them wrong ({wrong.mean():.1%})"
)

# 2. Out-of-fold probabilities: each comment is scored by a model that never saw its label
pipe = make_pipeline(
    TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=2000)
)
oof = cross_val_predict(pipe, texts[:n_train], given, cv=5, method="predict_proba")
prob = oof[:, 1]  # out-of-fold probability of a complaint
# The model's belief in the label each comment was given
p_given = np.where(given, prob, 1 - prob)
order = np.argsort(p_given)  # least believed first
print("2. labels the model believes least, checked against the truth:")
for k in [250, 500, 1000, 2000]:
    found = wrong[order[:k]].sum()
    print(
        f"   lowest {k:>5,}: {found:>5,} wrong ({found / k:.1%} precision, {found / wrong.sum():.1%} of all wrong labels)"
    )

# 3. Confident learning's threshold: a label is suspect when the other class is more
#    likely than the average confidence of comments labelled with that other class
t_pos, t_neg = prob[given].mean(), (1 - prob[~given]).mean()
suspect = np.where(given, (1 - prob) >= t_neg, prob >= t_pos)
print(
    f"3. thresholds {t_pos:.3f} (complaint) and {t_neg:.3f} (fine): {suspect.sum():,} flagged,"
    f" {wrong[suspect].mean():.1%} of them wrong, {suspect[wrong].mean():.1%} of wrong labels caught"
)

false_alarm = suspect & ~wrong
border = np.isin(ratings[:n_train], [2, 3])
print(
    f"   flagged labels that are right: {false_alarm.sum():,}; {border[false_alarm].mean():.1%}"
    f" of them from 2- or 3-star rides, against {border.mean():.1%} of all comments"
)

# 4. Does cleaning help? Train on all labels, on the unflagged ones, and on the truth
X_test, y_test = texts[n_train:], truth[n_train:]
for name, rows, y in [
    ("noisy labels", np.ones(n_train, bool), given),
    ("flagged rows removed", ~suspect, given),
    ("true labels", np.ones(n_train, bool), truth[:n_train]),
]:
    model = pipe.fit(
        [t for t, keep in zip(texts[:n_train], rows, strict=True) if keep], y[rows]
    )
    acc = np.mean(model.predict(X_test) == y_test)
    print(f"4. trained on {name:<22} {rows.sum():>6,} rows, test accuracy {acc:.3f}")
```

Output (`python3 ch3_7_label_errors.py`):

```text
1. 20,000 training labels, 2,027 of them wrong (10.1%)
2. labels the model believes least, checked against the truth:
   lowest   250:   182 wrong (72.8% precision, 9.0% of all wrong labels)
   lowest   500:   338 wrong (67.6% precision, 16.7% of all wrong labels)
   lowest 1,000:   601 wrong (60.1% precision, 29.6% of all wrong labels)
   lowest 2,000: 1,006 wrong (50.3% precision, 49.6% of all wrong labels)
3. thresholds 0.560 (complaint) and 0.683 (fine): 3,842 flagged, 38.2% of them wrong, 72.5% of wrong labels caught
   flagged labels that are right: 2,373; 77.6% of them from 2- or 3-star rides, against 40.4% of all comments
4. trained on noisy labels           20,000 rows, test accuracy 0.827
4. trained on flagged rows removed   16,158 rows, test accuracy 0.826
4. trained on true labels            20,000 rows, test accuracy 0.830
```

**Reading it.**

- **The least-believed labels are often wrong.** Among the 250 labels the model believes least, 72.8% are wrong, seven times the base rate of 10.1%; among the lowest 2,000, half are. Checking labels in this order finds wrong ones far faster than checking at random.
- **The confident-learning rule catches most of them, with false alarms.** It flags 3,842 labels, 38.2% of them wrong, and catches 72.5% of all wrong labels.
- **Hard items look like wrong labels.** Of the 2,373 correct labels flagged, 77.6% come from 2- and 3-star rides, against 40.4% of all comments: comments from rides on either side of the complaint line read alike, and the model doubts their labels too. A flag is a reason to look, not a correction. In Northcutt, Athalye and Mueller's study of benchmark test sets, about half of the algorithmically flagged labels turned out to be real errors once people checked them.
- **Dropping flagged rows did not help here.** Trained without the 3,842 flagged rows, the model scores 0.826, against 0.827 with all the noisy labels and 0.830 with the true ones. Ten percent of random noise costs this model little (first layer), and dropping rows removes hard, informative comments along with the errors. Cleaning pays most when the noise is systematic, or when the labels being cleaned are the test set; correcting flagged labels by hand, rather than dropping them, keeps the information.

## [L4] Weak supervision

Hand labels are slow, but people who know a domain can write rules of thumb in minutes: a comment that says "not clean" is probably a complaint. Weak supervision turns such rules, called labeling functions, into training labels. Each rule labels an item or abstains; rules overlap and disagree; and a label model combines their votes into one label per item, with a confidence, which then trains an ordinary classifier. Alexander Ratner and colleagues built this into Snorkel, whose label model estimates the rules' accuracies from their agreements and disagreements, without hand labels, and which came within an average of 3.6% of models trained on large hand-labelled sets in their evaluations.

The program writes seven rules for complaints, from careful ones that look at the word before ("not + praise") to crude ones ("says not"). It combines them in three ways: a majority vote; a label model that counts, on 200 hand-labelled comments, how often each rule says complaint, fine or nothing for each true class and then combines the rules as independent evidence with Bayes' rule (a naive Bayes model); and an EM label model that uses no hand labels at all. The labels then train the same classifier as before, compared with classifiers trained on hand labels.

```python
"""Chapter 3.7, layer 4: weak supervision: rules instead of hand labels, combined by a label model."""

import numpy as np
from sklearn.feature_extraction.text import (  # type: ignore[import-untyped]
    TfidfVectorizer,
)
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.metrics import roc_auc_score  # type: ignore[import-untyped]

from ch3_7_comments import BAD, GOOD, make_comments

ABSTAIN, FINE, COMPLAINT = -1, 0, 1
texts, ratings = make_comments()
truth = (ratings <= 2).astype(int)
n_train = 20_000


def plain(words: list[str], vocab: list[str]) -> bool:
    """True if a word from vocab appears without "not" just before it."""
    return any(
        w in vocab and (i == 0 or words[i - 1] != "not") for i, w in enumerate(words)
    )


def negated(words: list[str], vocab: list[str]) -> bool:
    """True if a word from vocab appears right after "not"."""
    return any(
        w in vocab and i > 0 and words[i - 1] == "not" for i, w in enumerate(words)
    )


# Labeling functions: quick rules a person could write in an afternoon, each allowed to abstain
RULES = {
    "plain praise": lambda w: FINE if plain(w, GOOD) else ABSTAIN,
    "plain complaint": lambda w: COMPLAINT if plain(w, BAD) else ABSTAIN,
    "not + praise": lambda w: COMPLAINT if negated(w, GOOD) else ABSTAIN,
    "not + complaint": lambda w: FINE if negated(w, BAD) else ABSTAIN,
    "says great": lambda w: FINE if "great" in w else ABSTAIN,
    "says late": lambda w: COMPLAINT if "late" in w else ABSTAIN,
    "says not": lambda w: COMPLAINT if "not" in w else ABSTAIN,
}
words = [t.split() for t in texts]
L = np.array([[rule(w) for rule in RULES.values()] for w in words])  # comments x rules
print(f"1. {len(RULES)} rules over {len(texts):,} comments:")
for j, name in enumerate(RULES):
    on = L[:, j] != ABSTAIN
    print(
        f"   {name:<20} covers {on.mean():6.1%}, right on {np.mean(L[on, j] == truth[on]):.1%} of those"
    )


# 2. Combining the rules: a majority vote, and a label model that weighs each rule
def majority(lab: np.ndarray) -> np.ndarray:
    votes = (lab == COMPLAINT).sum(axis=1) - (lab == FINE).sum(axis=1)
    return np.select([votes > 0, votes < 0], [COMPLAINT, FINE], ABSTAIN)


def label_model(lab: np.ndarray, dev: np.ndarray, y_dev: np.ndarray) -> np.ndarray:
    """P(complaint) per comment. How often each rule says abstain, fine or complaint for each
    true class is counted on a small hand-labelled dev set; the rules are then combined as
    independent evidence (naive Bayes)."""
    outputs = np.stack([lab == v for v in (ABSTAIN, FINE, COMPLAINT)], axis=2).astype(
        float
    )
    prior = np.array([1 - y_dev.mean(), y_dev.mean()])
    # pi[r, k, v]: share of dev comments of class k for which rule r gave output v (+1 smoothing)
    pi = np.stack([outputs[dev][y_dev == k].sum(axis=0) + 1 for k in (0, 1)], axis=1)
    pi /= pi.sum(axis=2, keepdims=True)
    log_t = np.log(prior) + np.einsum("irv,rkv->ik", outputs, np.log(pi))
    return 1 / (1 + np.exp(log_t[:, 0] - log_t[:, 1]))


dev = np.arange(200)  # 200 comments labelled by hand, to measure the rules
mv = majority(L[:n_train])
p_lm = label_model(L[:n_train], dev, truth[dev])
covered = mv != ABSTAIN
print(
    f"2. majority vote labels {covered.mean():.1%} of the {n_train:,} training comments,"
    f" right on {np.mean(mv[covered] == truth[:n_train][covered]):.1%} of them"
)
print(
    f"   label model (rules measured on {len(dev)} hand labels) labels all of them,"
    f" right on {np.mean((p_lm >= 0.5) == truth[:n_train]):.1%}"
)


def unsupervised(lab: np.ndarray, iterations: int = 50) -> np.ndarray:
    """P(complaint) from the rules alone: EM with one accuracy per rule, no hand labels."""
    fires = lab != ABSTAIN
    vote = np.where(lab == COMPLAINT, 1.0, -1.0)
    start = majority(lab)
    p = np.where(start == ABSTAIN, 0.5, start.astype(float))
    for _ in range(iterations):
        prior = np.clip(p.mean(), 1e-6, 1 - 1e-6)
        agrees = np.where(lab == COMPLAINT, p[:, None], 1 - p[:, None])
        acc = np.clip((agrees * fires).sum(axis=0) / fires.sum(axis=0), 0.01, 0.99)
        logit = np.log(prior / (1 - prior)) + (
            fires * vote * np.log(acc / (1 - acc))
        ).sum(axis=1)
        p = 1 / (1 + np.exp(-logit))
    return p


p_em = unsupervised(L[:n_train])
print(
    f"   label model from the rules alone (EM, no hand labels): right on"
    f" {np.mean((p_em >= 0.5) == truth[:n_train]):.1%}, calls {np.mean(p_em >= 0.5):.1%} complaints"
)

# 3. Train the same classifier on weak labels and on hand labels; score on the true test labels
vec = TfidfVectorizer(ngram_range=(1, 2)).fit(texts[:n_train])
X_train, X_test = vec.transform(texts[:n_train]), vec.transform(texts[n_train:])
y_test = truth[n_train:]


def auc(X: object, y: np.ndarray, weight: np.ndarray | None = None) -> float:
    model = LogisticRegression(max_iter=2000).fit(X, y, sample_weight=weight)
    return float(roc_auc_score(y_test, model.predict_proba(X_test)[:, 1]))


print("3. test AUC of a classifier trained on:")
confidence = np.abs(p_lm - 0.5) * 2  # 0 when the label model is unsure, 1 when certain
rows = [
    (
        f"majority-vote labels ({covered.sum():,} comments)",
        auc(X_train[covered], mv[covered]),
    ),
    (
        "label-model labels, weighted by confidence",
        auc(X_train, (p_lm >= 0.5).astype(int), confidence),
    ),
]
rows += [
    (f"{n:,} hand labels", auc(X_train[:n], truth[:n]))
    for n in [100, 200, 1000, 3000, 20_000]
]
for label, value in rows:
    print(f"   {label:<44} {value:.3f}")
```

Output (`python3 ch3_7_weak.py`):

```text
1. 7 rules over 33,987 comments:
   plain praise         covers  38.4%, right on 89.1% of those
   plain complaint      covers  38.7%, right on 67.4% of those
   not + praise         covers  26.9%, right on 68.8% of those
   not + complaint      covers  26.6%, right on 89.4% of those
   says great           covers  12.3%, right on 66.4% of those
   says late            covers  12.0%, right on 46.4% of those
   says not             covers  51.6%, right on 40.2% of those
2. majority vote labels 84.0% of the 20,000 training comments, right on 75.7% of them
   label model (rules measured on 200 hand labels) labels all of them, right on 81.6%
   label model from the rules alone (EM, no hand labels): right on 39.9%, calls 100.0% complaints
3. test AUC of a classifier trained on:
   majority-vote labels (16,797 comments)       0.829
   label-model labels, weighted by confidence   0.874
   100 hand labels                              0.658
   200 hand labels                              0.713
   1,000 hand labels                            0.837
   3,000 hand labels                            0.865
   20,000 hand labels                           0.875
```

**Reading it.**

- **Rules are partial and uneven.** The best two are right about 89% of the time on the 38% and 27% of comments they cover. "Says late" (46.4%) and "says not" (40.2%) are worse than a coin, because they ignore what "not" does. In a real project these accuracies come from a small hand-labelled sample, since the truth is unknown.
- **A majority vote is dragged down by bad rules.** It labels 84.0% of the comments and is right on 75.7% of them. Every rule counts the same, so "says not", which fires on half of all comments, outvotes better rules.
- **Weighing the rules is what matters.** The label model, with each rule measured on 200 hand labels, labels every comment and is right on 81.6%: it learns that "says not" is nearly worthless and that "plain praise" is reliable. Its labels train a classifier with a test AUC of 0.874, as good as 20,000 hand labels (0.875) and far better than the same 200 hand labels used directly (0.713). The rules supplied the quantity, the hand labels the calibration.
- **The classifier goes beyond the rules.** It learns from every word and word pair, not only those the rules look at, and it scores every comment, including those on which the rules abstain or tie. The rules are needed only to make training labels; once the classifier is trained, they can be retired.
- **Without any hand labels, the label model failed here.** The EM version, which estimates each rule's accuracy from its agreement with the others, ended by calling every comment a complaint and was right on 39.9%. Each rule here votes for one class only, so a rule that only ever says complaint agrees perfectly with a labeling that calls everything a complaint, and EM drifted to that solution. Snorkel's label model adds structure against this, such as the class balance and the correlations between rules; whichever model is used, a few hundred hand labels to check its output are cheap insurance, and exercise L4.5 shows that 50 already give 80.3%.

## [L4] Active learning

When labels are bought one at a time, which items get labelled is a choice. A random sample is the default. Active learning lets the model choose, usually the items it is least sure about, on the reasoning that items it already predicts confidently teach it little. Burr Settles' survey of the field describes this strategy, uncertainty sampling, as the simplest and most commonly used.

The program starts from 20 random labelled comments, fits the classifier, and adds 20 labels per round, either at random or the 20 comments whose predicted probability is closest to 0.5, until 2,000 are labelled. Five runs from different starting samples are averaged.

```python
"""Chapter 3.7, layer 4: active learning: let the model choose which comments to label next."""

import numpy as np
from sklearn.feature_extraction.text import (  # type: ignore[import-untyped]
    TfidfVectorizer,
)
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.metrics import roc_auc_score  # type: ignore[import-untyped]

from ch3_7_comments import make_comments

texts, ratings = make_comments()
truth = ratings <= 2
n_pool = 20_000
vec = TfidfVectorizer(ngram_range=(1, 2)).fit(texts[:n_pool])  # needs no labels
X_pool, X_test = vec.transform(texts[:n_pool]), vec.transform(texts[n_pool:])
y_pool, y_test = truth[:n_pool], truth[n_pool:]
START, BATCH, BUDGET, SEEDS = 20, 20, 2000, 5
CHECKPOINTS = [20, *range(100, 2001, 100)]


def run(strategy: str, seed: int) -> dict[int, float]:
    """Label START random comments, then BATCH more per round until BUDGET; test AUC per size."""
    rng = np.random.default_rng(seed)
    labelled = list(rng.choice(n_pool, START, replace=False))
    scores = {}
    while True:
        model = LogisticRegression(max_iter=2000).fit(
            X_pool[labelled], y_pool[labelled]
        )
        scores[len(labelled)] = roc_auc_score(y_test, model.predict_proba(X_test)[:, 1])
        if len(labelled) >= BUDGET:
            return scores
        rest = np.setdiff1d(np.arange(n_pool), labelled)
        if strategy == "uncertainty":  # the comments the model is least sure about
            p = model.predict_proba(X_pool[rest])[:, 1]
            pick = rest[np.argsort(np.abs(p - 0.5))[:BATCH]]
        else:
            pick = rng.choice(rest, BATCH, replace=False)
        labelled += list(pick)


results = {
    s: [run(s, seed) for seed in range(SEEDS)] for s in ["random", "uncertainty"]
}
print(
    f"1. test AUC by number of labels, mean of {SEEDS} runs (pool {n_pool:,} comments):"
)
for s, runs in results.items():
    mean = [np.mean([r[c] for r in runs]) for c in CHECKPOINTS]
    pairs = [f"{c}:{m:.3f}" for c, m in zip(CHECKPOINTS, mean, strict=True)]
    print(f"   {s:<11} " + " ".join(pairs[:11]))
    print(f"   {'':<11} " + " ".join(pairs[11:]))
print("2. labels needed to reach a mean test AUC of:")
for target in [0.80, 0.83, 0.85]:
    needed = []
    for runs in results.values():
        sizes = sorted(runs[0])
        curve = [np.mean([r[c] for r in runs]) for c in sizes]
        needed.append(
            next((c for c, v in zip(sizes, curve, strict=True) if v >= target), None)
        )
    print(f"   {target:.2f}: random {needed[0]}, uncertainty {needed[1]}")
```

Output (`python3 ch3_7_active.py`):

```text
1. test AUC by number of labels, mean of 5 runs (pool 20,000 comments):
   random      20:0.556 100:0.624 200:0.671 300:0.723 400:0.756 500:0.775 600:0.789 700:0.801 800:0.813 900:0.824 1000:0.830
               1100:0.834 1200:0.839 1300:0.843 1400:0.846 1500:0.849 1600:0.853 1700:0.854 1800:0.855 1900:0.856 2000:0.857
   uncertainty 20:0.556 100:0.603 200:0.660 300:0.717 400:0.754 500:0.791 600:0.811 700:0.825 800:0.838 900:0.846 1000:0.850
               1100:0.853 1200:0.857 1300:0.859 1400:0.860 1500:0.862 1600:0.863 1700:0.864 1800:0.865 1900:0.865 2000:0.866
2. labels needed to reach a mean test AUC of:
   0.80: random 700, uncertainty 540
   0.83: random 1020, uncertainty 740
   0.85: random 1540, uncertainty 1020
```

![Choosing what to label reaches AUC 0.85 with 1,020 labels instead of 1,540. ch3_7_active.py, item 1 · a pool of 20,000 ride comments, tested on 13,987 others](images/07-2-choosing-what-to-label-reaches-auc.png)

*ch3\_7\_active.py, item 1 · a pool of 20,000 ride comments, tested on 13,987 others*

**Reading it.**

- **The model's choice saves about a third of the labels.** To reach a test AUC of 0.83, uncertainty sampling needs 740 labels against 1,020 at random; to reach 0.85, 1,020 against 1,540. At a fixed price per label, that is a third less to pay for the same model.
- **It starts slower.** At 100 labels, uncertainty sampling is behind (0.603 against 0.624). A model trained on 20 comments is a poor judge of what it does not know, so the comments it finds uncertain are not yet the useful ones. Starting with a random sample of a few hundred labels and switching to active rounds afterwards is common.
- **Its labels are a biased sample.** The chosen comments are the hard ones near the boundary, so the labelled set is not representative: its class balance and the model's accuracy on it differ from the population's. Evaluation still needs a separate random sample, and anything estimated from the actively labelled set, such as the share of complaints, is biased.
- **The saving is smaller in money than in counts.** Every round needs a retrained model and annotators waiting for the next batch, so real systems label in batches of hundreds, which blunts the choice. Hard items also take annotators longer and are disputed more often. Settles' survey covers other strategies, such as committees of models, expected error reduction and weighting by density, and the conditions in which active learning does no better than random.

## [L5] Synthetic data and labeling at scale

Synthetic data is made by a program instead of collected: rows sampled from a model fitted to real data, images rendered from 3D scenes, text written by a language model, simulations of events too rare to wait for. It promises labels for free, data free of the privacy constraints of the original (chapter [3.9](09-data-responsibility.md)), and examples of cases that are hard to collect. Every synthetic row is a statement by its generator, though, and whatever the generator does not know, the data does not contain. Two checks are standard. Train on synthetic, test on real (TSTR), proposed by Cristóbal Esteban, Stephanie Hyland and Gunnar Rätsch in 2017, asks whether a model trained only on synthetic rows works on real ones. A distance check asks whether synthetic rows lie suspiciously close to real training rows, which would mean the generator copied them.

The program fits four generators to the training penguins, per species and sex, and trains the sex classifier of chapter [3.6](06-splitting-and-validation.md) on their output: real rows drawn again at random (copies), each column drawn independently with the right mean and spread, a multivariate normal distribution that also keeps the correlations between columns, and a normal distribution that ignores species. Every model is tested on real penguins, and the results are averaged over 20 splits.

```python
"""Chapter 3.7, layer 5: synthetic data: train on synthetic, test on real, and check for copies."""

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.model_selection import train_test_split  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]
from sklearn.preprocessing import StandardScaler  # type: ignore[import-untyped]

COLS = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
penguins = pl.read_csv("data/penguins.csv").drop_nulls()
M = penguins.select(COLS).to_numpy()
species = penguins["species"].to_numpy()
male = (penguins["sex"] == "MALE").to_numpy()
SPECIES = sorted(set(species))
GROUPS = [(s, x) for s in SPECIES for x in (False, True)]  # species and sex


def features(m: np.ndarray, sp: np.ndarray) -> np.ndarray:
    return np.column_stack([m] + [sp == s for s in SPECIES[1:]])


def synthesize(
    m: np.ndarray,
    sp: np.ndarray,
    y: np.ndarray,
    how: str,
    rng: np.random.Generator,
    n: int = 0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """New rows per species and sex group: n each, or as many as the real group has."""
    out_m, out_sp, out_y = [], [], []
    for s, sex in GROUPS:
        g = m[(sp == s) & (y == sex)]
        k = n or len(g)
        if how == "copies":  # real rows drawn again, with replacement
            new = g[rng.integers(0, len(g), k)]
        elif how == "independent columns":  # right means and spreads, no correlations
            new = rng.normal(g.mean(axis=0), g.std(axis=0), size=(k, 4))
        elif how == "species ignored":  # one normal per sex, all species pooled
            pooled = m[y == sex]
            new = rng.multivariate_normal(pooled.mean(axis=0), np.cov(pooled.T), size=k)
        else:  # "correlated normal": the group's means, spreads and correlations
            new = rng.multivariate_normal(g.mean(axis=0), np.cov(g.T), size=k)
        out_m.append(new)
        out_sp += [s] * k
        out_y += [sex] * k
    return np.vstack(out_m), np.array(out_sp), np.array(out_y)


def within_corr(m: np.ndarray, sp: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.stack([np.corrcoef(m[(sp == s) & (y == x)].T) for s, x in GROUPS])


def nearest(a: np.ndarray, b: np.ndarray, scale: np.ndarray) -> np.ndarray:
    """Distance from each row of a to its nearest row of b, in standard deviations."""
    d = ((a[:, None, :] - b[None, :, :]) / scale) ** 2
    return np.sqrt(d.sum(axis=2)).min(axis=1)


model = make_pipeline(StandardScaler(), LogisticRegression())
HOWS = ["real", "copies", "independent columns", "correlated normal", "species ignored"]
acc: dict[str, list[float]] = {h: [] for h in HOWS}
corr_gap: dict[str, list[float]] = {h: [] for h in HOWS[1:]}
closeness: dict[str, list[float]] = {h: [] for h in ["real test rows", *HOWS[1:]]}
small: dict[str, list[float]] = {
    "60 real rows": [],
    "60 real rows + 1,200 synthetic": [],
}
for seed in range(20):
    rng = np.random.default_rng(seed)
    tr, te = train_test_split(
        np.arange(len(male)), test_size=0.3, random_state=seed, stratify=male
    )
    X_test, y_test = features(M[te], species[te]), male[te]
    scale = M[tr].std(axis=0)
    real_corr = within_corr(M[tr], species[tr], male[tr])
    # 1-2. Train on real or synthetic rows, always test on real penguins
    for how in HOWS:
        if how == "real":
            m, sp, y = M[tr], species[tr], male[tr]
        else:
            m, sp, y = synthesize(M[tr], species[tr], male[tr], how, rng)
            corr_gap[how].append(
                float(np.abs(within_corr(m, sp, y) - real_corr).mean())
            )
            closeness[how].append(float(np.median(nearest(m, M[tr], scale))))
        acc[how].append(model.fit(features(m, sp), y).score(X_test, y_test))
    closeness["real test rows"].append(float(np.median(nearest(M[te], M[tr], scale))))
    # 3. A generator fitted on 60 real penguins, against those 60 penguins alone
    few = rng.choice(tr, 60, replace=False)
    small["60 real rows"].append(
        model.fit(features(M[few], species[few]), male[few]).score(X_test, y_test)
    )
    gm, gs, gy = synthesize(
        M[few], species[few], male[few], "correlated normal", rng, n=200
    )
    both = features(np.vstack([M[few], gm]), np.concatenate([species[few], gs]))
    small["60 real rows + 1,200 synthetic"].append(
        model.fit(both, np.concatenate([male[few], gy])).score(X_test, y_test)
    )

print(
    f"1. predicting a penguin's sex, tested on {len(te)} real penguins; mean of 20 splits"
)
print("   trained on            accuracy   gap in within-group correlations")
for how in HOWS:
    gap = f"{np.mean(corr_gap[how]):.3f}" if how in corr_gap else "-"
    print(f"   {how:<21} {np.mean(acc[how]):8.3f}   {gap}")
print(
    "2. median distance to the nearest real training penguin, in standard deviations:"
)
for name, values in closeness.items():
    print(f"   {name:<21} {np.mean(values):.3f}")
print(
    "3. 60 real training penguins, with and without rows from a generator fitted on them:"
)
for name, values in small.items():
    print(f"   {name:<31} accuracy {np.mean(values):.3f}")
```

Output (`python3 ch3_7_synthetic.py`):

```text
1. predicting a penguin's sex, tested on 100 real penguins; mean of 20 splits
   trained on            accuracy   gap in within-group correlations
   real                     0.918   -
   copies                   0.915   0.088
   independent columns      0.911   0.234
   correlated normal        0.912   0.092
   species ignored          0.894   0.488
2. median distance to the nearest real training penguin, in standard deviations:
   real test rows        0.343
   copies                0.000
   independent columns   0.362
   correlated normal     0.330
   species ignored       0.579
3. 60 real training penguins, with and without rows from a generator fitted on them:
   60 real rows                    accuracy 0.908
   60 real rows + 1,200 synthetic  accuracy 0.909
```

**Reading it.**

- **TSTR passes easily, which proves less than it seems.** Models trained on copies (0.915), independent columns (0.911) or correlated normals (0.912) all come within a point of the model trained on real penguins (0.918). This task needs little more than the average measurements of each group, which every generator keeps. TSTR measures fitness for one task, not fidelity: a generator can pass it and be wrong about everything that task does not use.
- **Fidelity needs its own checks.** Drawing columns independently keeps each column's distribution and loses the relationships between columns: the average gap between real and synthetic correlations within each group is 0.234, against 0.092 for the correlated normal, which is close to the 0.088 that random resampling alone produces (the copies). Ignoring species gets the correlations badly wrong (0.488) and costs accuracy (0.894). Comparing distributions column by column, correlations, and the results of several models on several tasks is a minimum.
- **Copies look perfect and protect nothing.** Rows drawn again from the real ones are at distance 0 from a real training penguin. The other generators' rows are about as far from the nearest real penguin (0.330 to 0.362 standard deviations) as genuinely new penguins in the test set are (0.343). A generator that memorizes passes TSTR while leaking every real record: exercise L5.7 adds 1% noise to copies and gets an accuracy of 0.918 at a distance of 0.018. The distance to the closest record is a quick screen, not a guarantee of privacy, which needs formal methods such as differential privacy (chapter [3.9](09-data-responsibility.md)).
- **A generator cannot add information.** Sixty real penguins give 0.908; adding 1,200 synthetic penguins from a generator fitted on the same 60 gives 0.909. Synthetic rows carry the generator's assumptions, here that each group follows a normal distribution, and can act like regularization when those assumptions are right, but they contain nothing that was not in the 60 penguins. Synthetic data earns its place when the generator holds knowledge of its own, such as the physics in a simulator, an expert's rules, or a large model trained on other data, and then that knowledge's biases come with it.

The measurements of this chapter turn into decisions that are best taken before the first label is bought:

- **Guidelines and a pilot.** Write the definition with examples of the hard cases, label a pilot of a few hundred items with several annotators, measure kappa, and revise until agreement holds steady. The pilot also shows whether the task is well defined at all: if trained annotators cannot agree, a model cannot learn it reliably either.
- **Gold questions and audits.** Items with known answers, mixed into the work, measure each annotator continuously; Dawid-Skene does the same without them. Both catch the lazy and the random annotators of the many-annotators layer.
- **Redundancy where it pays.** One label for most items; several for a sample, to measure agreement, and for disputed or high-stakes items; the most care for the test set.
- **A mix of sources.** Rules and label models for volume, active learning to spend the hand-label budget, and model-assisted labeling, in which annotators confirm a pre-filled guess, for speed. Pre-filled guesses can pull labels towards the model's mistakes, so a sample is always labelled blind and compared.
- **Versions and lineage.** Every label is stored with who or what produced it, the guideline version and the time. Labels change when guidelines change, and any model must be traceable to the labels it learned from (chapter [3.8](08-data-at-scale.md)).
- **People.** Annotators are workers, often remote and paid per item. Fair pay, clear instructions and protection from harmful content are part of label quality as well as of ethics (chapter [3.9](09-data-responsibility.md)).

## Summary

- Labels are data too, and their mistakes reach both the model and the score that judges it. With 30% of labels flipped at random, a classifier was still right on 0.797 of comments, but noisy test labels reported 0.613. One-sided mistakes kept the ranking (AUC 0.870) and broke the threshold: only 10.1% of complaints found.
- Measure agreement with chance-corrected statistics: a random annotator agreed with the expert on 34.2% of comments, with a kappa of 0.014. Combine annotators with a model of each one's errors: Dawid-Skene reached 0.957 against 0.921 for a majority vote and 0.900 for the best single annotator, and estimated every annotator's accuracy to within 0.005 without seeing the truth.
- Out-of-fold predictions point to wrong labels: 72.8% of the 250 least-believed labels were wrong, against 10.1% overall. A flag is a reason to look, since many flagged labels are correct labels on hard items.
- Rules of thumb, weighed with 200 hand labels, produced training labels as good as 20,000 hand labels (AUC 0.874 against 0.875). Without any hand labels, the label model failed on rules that each vote for one class only.
- Letting the model choose what to label reached AUC 0.85 with 1,020 labels instead of 1,540, after a slower start; the chosen labels are a biased sample and do not replace a random one for evaluation.
- Synthetic data passes "train on synthetic, test on real" easily, adds no information beyond its generator, and can leak the records it was fitted on. Check its fidelity and its distance to real records, and treat it as a carrier of the generator's assumptions.

## Cheat sheet

| Task | Code |
| --- | --- |
| Cohen's kappa | `cohen_kappa_score(a, b)` |
| Fleiss' kappa (statsmodels) | `fleiss_kappa(aggregate_raters(labels)[0])` |
| Majority vote | `np.stack([(lab == k).sum(axis=1) for k in range(K)], axis=1).argmax(axis=1)` |
| Dawid-Skene | `dawid_skene(labels)` in `ch3_7_agreement.py`; `dawid_skene(&labels, k, 50)` in Rust |
| Out-of-fold probabilities | `cross_val_predict(pipe, X, y, cv=5, method="predict_proba")` |
| Least-believed labels first | `np.argsort(np.where(y, p, 1 - p))` |
| Confident-learning flags | `np.where(y, 1 - p >= t_neg, p >= t_pos)`, each threshold the mean self-confidence of its class |
| Label model from a small hand-labelled set | `label_model(L, dev, y_dev)` in `ch3_7_weak.py` |
| Train on labels with a confidence | `LogisticRegression().fit(X, y, sample_weight=confidence)` |
| Uncertainty sampling | `rest[np.argsort(np.abs(p - 0.5))[:batch]]` |
| Train on synthetic, test on real | fit on generated rows, then `model.score(X_real_test, y_real_test)` |
| Distance to the closest real record | `np.sqrt((((a[:, None] - b[None]) / sd) ** 2).sum(axis=2)).min(axis=1)` |

## Exercises

**L2.1.** A model's true accuracy is a, and the test labels are flipped at random at rate r. What accuracy will the noisy test set report? Check the formula against the output of the first layer.

**L2.2.** Train the classifier with 45% of complaints missed, as in the first layer, and try thresholds below 0.5. Which threshold brings the share of complaints found back above 80%, and what happens to accuracy?

**L3.3.** Two annotators each say "positive" for 90% of items, independently of each other. What are their raw agreement and their kappa?

**L3.4.** Combine different subsets of the five annotators with majority vote and with Dawid-Skene. Can three middling annotators beat the expert? What does adding the random annotator do?

**L4.5.** Run the label model with 50, 200 and 1,000 hand labels, with all seven rules and with the worst rules removed. Which matters more, the hand labels or the rules?

**L4.6.** Compare the Rust and Python results for Dawid-Skene and Fleiss' kappa, and time the Python version.

**L5.7.** Build a "generator" that copies the training penguins and adds noise of 1% of a standard deviation. How does it do on train-on-synthetic, test-on-real, and on the distance check?

**Answer sketches.** The numbers come from `ch3_7_exercise_check.py`, whose output is saved as `ch3_7_exercise_check.out`.

- **L2.1.** a(1 − r) + (1 − a)r: the model and the label are both right, or, with two classes, both wrong. The formula gives 0.760, 0.687, 0.619 and 0.542 for 10% to 40% flipped, against the measured 0.763, 0.688, 0.613 and 0.543. The small differences come from the random draw of which labels are flipped; the formula also assumes the flips have nothing to do with the model's own mistakes.
- **L2.2.** With a fresh draw of the same noise, the cut-off of 0.5 finds 10.9% of complaints. At 0.30: 73.2% found, accuracy 0.806; at 0.25: 81.7% and 0.825; at 0.20: 84.7% and 0.824. A threshold near 0.25 restores both, close to the 0.830 of clean labels: the ranking was intact, only the cut-off was wrong. In practice the cut-off is chosen on a small set of carefully checked labels.
- **L3.3.** Raw agreement 0.819, kappa −0.005. Chance alone gives 0.9² + 0.1² = 0.82, so all of the observed agreement is chance.
- **L3.4.** A alone: 0.900. B, C and D: vote 0.898, Dawid-Skene 0.913. A, B and C: 0.908 and 0.942. A to D: 0.925 and 0.958. All five: 0.921 and 0.957. Three middling annotators beat the expert only through Dawid-Skene, since the vote lets D's bias in. Adding the random annotator costs the vote 0.004 and Dawid-Skene 0.001: the model discounts noise, the vote cannot.
- **L4.5.** All seven rules: 80.3%, 81.6% and 82.2% with 50, 200 and 1,000 hand labels. Without "says late" and "says not": 81.9%, 82.2%, 82.2%. Without "says great" as well: 80.3%, 82.2%, 82.2%. The label model is already good with 50 hand labels and stops at 82.2%, the limit of what the rules can see. Removing bad rules helps when hand labels are few, because their weights are then poorly estimated. Better rules raise the ceiling; more hand labels only approach it.
- **L4.6.** The largest difference between the Rust and Python class probabilities is 9.4 × 10⁻¹⁶, and statsmodels gives a Fleiss' kappa of 0.231078. The Python version takes 65.1 to 79.2 ms over four runs, Rust 20.6 to 37.4 ms.
- **L5.7.** Accuracy 0.918, the same as with the real penguins, and a median distance to the nearest real penguin of 0.018 standard deviations, against 0.343 for genuinely new penguins. Train-on-synthetic cannot tell a copier from a good generator; the distance check can. Real generators that overfit leak in the same way, only less visibly.

## Interview questions

**L2. How do noisy labels affect a model and its evaluation?** Random noise in training labels often hurts less than expected, because mistakes in both directions partly cancel; in this chapter, 30% flipped labels cost 3 points of accuracy. Noise in the test labels is worse: it lowers the measured score of every model, by a(1 − r) + (1 − a)r in the binary case, and hides the differences between models. Systematic noise, such as missed positives, shifts the model's probabilities and breaks its threshold even when its ranking survives. Spend the most care on test labels.

**L2. What is Cohen's kappa, and why not use percent agreement?** Kappa is (pₒ − pₑ) / (1 − pₑ), the observed agreement corrected for the agreement expected by chance from each annotator's label frequencies. Percent agreement is inflated when one class dominates: two annotators who say "positive" 90% of the time at random agree on about 82% of items with a kappa of zero. Fleiss' kappa extends it to many raters; weighted kappa or Krippendorff's alpha suit ordered labels.

**L3. You have five crowd workers per item, of varying quality. How do you combine their labels?** Majority vote is the baseline. Better is a model of each worker's reliability, such as Dawid-Skene, which estimates every worker's confusion matrix and each item's class probabilities together by expectation-maximization, without ground truth; in this chapter it reached 0.957 against 0.921 for the vote. Gold questions with known answers help to check the estimates and to catch spammers. Keep the probabilities rather than only the winning label, and remember the model assumes workers err independently.

**L3. How would you find mislabeled examples in a large dataset?** Get out-of-fold predicted probabilities, so each example is scored by a model that never saw its label, then rank examples by the probability of their given label and review the lowest first, or flag them with confident learning's per-class thresholds. Review flagged examples rather than dropping them automatically: many are hard, correctly labelled cases, and dropping them removes information. Prioritize the test set.

**L4. What is weak supervision, and when does it fail?** Training labels come from heuristics (labeling functions such as keyword rules, patterns or existing databases) combined by a label model that estimates each source's accuracy and resolves their conflicts; a classifier is then trained on the result. It fails when the rules are correlated or one-sided in ways the label model cannot untangle, when they miss whole kinds of cases, or when nobody checks the label model's output. A small hand-labelled set to measure the rules and to validate the labels is cheap insurance; in this chapter, rules weighed with 200 hand labels matched 20,000 hand labels.

**L4. What is active learning, and what are its pitfalls?** The model chooses which items get labelled next, for example those it is least certain about, so that each label teaches it more; here it reached the target with a third fewer labels. Pitfalls: a cold start, where an early model chooses badly; a labelled set that is a biased sample and cannot serve for evaluation or for estimating rates; batches and delays that blunt the gains; and hard items that cost annotators more time.

**L5. A vendor offers synthetic data to replace customer data for training. How do you evaluate it?** Utility: train on synthetic and test on real, on several tasks and models, not only the one the vendor shows. Fidelity: compare distributions, correlations and rare segments with the real data. Privacy: check distances to the closest real records and ask for formal guarantees such as differential privacy, since a generator that copies passes every utility test. Also ask what the generator was trained on and how it treats rare cases, because synthetic data cannot contain what its generator did not learn.

**L5. Design a labeling pipeline for a new classifier with a budget of 10,000 labels.** Start with written guidelines and a pilot of a few hundred items labelled by several annotators; measure kappa and revise until it holds. Set aside a test set first, labelled with the most care. Use rules and a label model, measured on a small hand-labelled set, for volume; spend most hand labels through active learning after a random start; label a sample several times to monitor agreement, with gold questions to monitor annotators. Store every label with its source, guideline version and time, and plan for relabeling when the guidelines change.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2 | Curtis Northcutt, Anish Athalye and Jonas Mueller, "Pervasive label errors in test sets destabilize machine learning benchmarks", NeurIPS 2021 Datasets and Benchmarks track | Label errors in famous test sets and what they do to model rankings; the errors can be browsed at labelerrors.com |
| L3 | Jacob Cohen, "A coefficient of agreement for nominal scales", *Educational and Psychological Measurement* 20(1), 37–46 (1960) | The original kappa |
| L3 | Joseph Fleiss, "Measuring nominal scale agreement among many raters", *Psychological Bulletin* 76(5), 378–382 (1971) | Kappa for any number of raters |
| L3 | A. P. Dawid and A. M. Skene, "Maximum likelihood estimation of observer error-rates using the EM algorithm", *Applied Statistics* 28(1), 20–28 (1979) | The model behind most methods for combining crowd labels |
| L3 | Curtis Northcutt, Lu Jiang and Isaac Chuang, "Confident learning: estimating uncertainty in dataset labels", *Journal of Artificial Intelligence Research* 70, 1373–1411 (2021) | The theory behind finding label errors with a model; implemented in the cleanlab library |
| L4 | Alexander Ratner, Stephen Bach, Henry Ehrenberg, Jason Fries, Sen Wu and Christopher Ré, "Snorkel: rapid training data creation with weak supervision", *Proceedings of the VLDB Endowment* 11(3), 269–282 (2017) | Labeling functions and label models, from the team that built them |
| L4 | Burr Settles, "Active learning literature survey", Computer Sciences Technical Report 1648, University of Wisconsin–Madison (2009) | The standard overview of query strategies and of when they work |
| L5 | Cristóbal Esteban, Stephanie Hyland and Gunnar Rätsch, "Real-valued (medical) time series generation with recurrent conditional GANs", arXiv 1706.02633 (2017) | The origin of train-on-synthetic, test-on-real, with a discussion of privacy |

---

[Contents](../README.md) · [Part III](README.md) · [← 3.6 Splitting and validation](06-splitting-and-validation.md) · [3.8 Data at scale →](08-data-at-scale.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
