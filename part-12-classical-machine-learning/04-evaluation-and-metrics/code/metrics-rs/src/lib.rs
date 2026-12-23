//! Evaluation metrics for binary classifiers, with no dependencies.
//!
//! Counts at a threshold and the rates built from them; exact ROC AUC and average precision
//! from one sort; DeLong's covariance for comparing AUCs on the same cases; and a streaming,
//! mergeable histogram that approximates ROC AUC in one pass over data of any size.

/// The four cells of a binary confusion matrix.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct Counts {
    pub tp: u64,
    pub fp: u64,
    pub fn_: u64,
    pub tn: u64,
}

impl Counts {
    /// Counts for labels `y` and decisions `pred` (true = positive).
    pub fn new(y: &[bool], pred: &[bool]) -> Self {
        let mut c = Counts::default();
        for (&t, &p) in y.iter().zip(pred) {
            match (t, p) {
                (true, true) => c.tp += 1,
                (false, true) => c.fp += 1,
                (true, false) => c.fn_ += 1,
                (false, false) => c.tn += 1,
            }
        }
        c
    }

    fn total(&self) -> f64 {
        (self.tp + self.fp + self.fn_ + self.tn) as f64
    }

    pub fn accuracy(&self) -> f64 {
        (self.tp + self.tn) as f64 / self.total()
    }

    /// TP / (TP + FP): of the cases flagged, the share that are positive.
    pub fn precision(&self) -> f64 {
        self.tp as f64 / (self.tp + self.fp) as f64
    }

    /// TP / (TP + FN): of the positives, the share flagged.
    pub fn recall(&self) -> f64 {
        self.tp as f64 / (self.tp + self.fn_) as f64
    }

    pub fn f1(&self) -> f64 {
        2.0 * self.tp as f64 / (2 * self.tp + self.fp + self.fn_) as f64
    }

    pub fn mcc(&self) -> f64 {
        let (tp, fp, fn_, tn) = (
            self.tp as f64,
            self.fp as f64,
            self.fn_ as f64,
            self.tn as f64,
        );
        (tp * tn - fp * fn_) / ((tp + fp) * (tp + fn_) * (tn + fp) * (tn + fn_)).sqrt()
    }
}

/// Indices that sort `s` in increasing order.
fn order(s: &[f64]) -> Vec<usize> {
    let mut idx: Vec<usize> = (0..s.len()).collect();
    idx.sort_unstable_by(|&a, &b| s[a].total_cmp(&s[b]));
    idx
}

/// Exact ROC AUC: the share of (positive, negative) pairs ranked correctly, ties counting half.
/// One sort of (score, label) pairs, then one sweep from the lowest score up, a group of tied
/// scores at a time.
pub fn roc_auc(y: &[bool], s: &[f64]) -> f64 {
    let mut pairs: Vec<(f64, bool)> = s.iter().copied().zip(y.iter().copied()).collect();
    pairs.sort_unstable_by(|a, b| a.0.total_cmp(&b.0));
    let (mut neg_below, mut correct) = (0u64, 0.0f64);
    let mut i = 0;
    while i < pairs.len() {
        let (mut pos, mut neg) = (0u64, 0u64);
        let mut j = i;
        while j < pairs.len() && pairs[j].0 == pairs[i].0 {
            if pairs[j].1 {
                pos += 1
            } else {
                neg += 1
            }
            j += 1;
        }
        correct += pos as f64 * (neg_below as f64 + 0.5 * neg as f64);
        neg_below += neg;
        i = j;
    }
    let n_pos = y.iter().filter(|&&t| t).count() as f64;
    correct / (n_pos * (y.len() as f64 - n_pos))
}

/// Average precision: sum over thresholds of (recall step) x (precision there),
/// one threshold per distinct score, as in scikit-learn.
pub fn average_precision(y: &[bool], s: &[f64]) -> f64 {
    let mut pairs: Vec<(f64, bool)> = s.iter().copied().zip(y.iter().copied()).collect();
    pairs.sort_unstable_by(|a, b| b.0.total_cmp(&a.0)); // highest first
    let n_pos = y.iter().filter(|&&t| t).count() as f64;
    let (mut tp, mut fp, mut ap) = (0u64, 0u64, 0.0);
    let mut i = 0;
    while i < pairs.len() {
        let tp_before = tp;
        let mut j = i;
        while j < pairs.len() && pairs[j].0 == pairs[i].0 {
            if pairs[j].1 {
                tp += 1
            } else {
                fp += 1
            }
            j += 1;
        }
        ap += (tp - tp_before) as f64 / n_pos * (tp as f64 / (tp + fp) as f64);
        i = j;
    }
    ap
}

/// Mean log loss, probabilities clipped to [eps, 1 - eps].
pub fn log_loss(y: &[bool], p: &[f64]) -> f64 {
    let eps = f64::EPSILON;
    let total: f64 = y
        .iter()
        .zip(p)
        .map(|(&t, &q)| {
            let q = q.clamp(eps, 1.0 - eps);
            if t { -q.ln() } else { -(1.0 - q).ln() }
        })
        .sum();
    total / y.len() as f64
}

pub fn brier(y: &[bool], p: &[f64]) -> f64 {
    let total: f64 = y
        .iter()
        .zip(p)
        .map(|(&t, &q)| (q - f64::from(u8::from(t))).powi(2))
        .sum();
    total / y.len() as f64
}

/// Ranks 1..n of `s`, ties sharing their average rank.
fn midranks(s: &[f64]) -> Vec<f64> {
    let idx = order(s);
    let mut r = vec![0.0; s.len()];
    let mut i = 0;
    while i < idx.len() {
        let mut j = i;
        while j < idx.len() && s[idx[j]] == s[idx[i]] {
            j += 1;
        }
        let avg = (i + 1 + j) as f64 / 2.0; // ranks i+1 ..= j
        for &k in &idx[i..j] {
            r[k] = avg;
        }
        i = j;
    }
    r
}

/// DeLong (1988): AUCs of several score vectors on the same cases, and their covariance matrix.
pub fn delong(y: &[bool], scores: &[&[f64]]) -> (Vec<f64>, Vec<Vec<f64>>) {
    let m = y.iter().filter(|&&t| t).count();
    let n = y.len() - m;
    let mut v10 = Vec::new(); // per score vector: for each positive, the share of negatives below it
    let mut v01 = Vec::new(); // for each negative, the share of positives above it
    for s in scores {
        let all = midranks(s);
        let pos: Vec<f64> = s
            .iter()
            .zip(y)
            .filter(|(_, t)| **t)
            .map(|(v, _)| *v)
            .collect();
        let neg: Vec<f64> = s
            .iter()
            .zip(y)
            .filter(|(_, t)| !**t)
            .map(|(v, _)| *v)
            .collect();
        let (r_pos, r_neg) = (midranks(&pos), midranks(&neg));
        let (mut a, mut b) = (Vec::with_capacity(m), Vec::with_capacity(n));
        let (mut ip, mut ineg) = (0, 0);
        for (k, &t) in y.iter().enumerate() {
            if t {
                a.push((all[k] - r_pos[ip]) / n as f64);
                ip += 1;
            } else {
                b.push(1.0 - (all[k] - r_neg[ineg]) / m as f64);
                ineg += 1;
            }
        }
        v10.push(a);
        v01.push(b);
    }
    let mean = |v: &[f64]| v.iter().sum::<f64>() / v.len() as f64;
    let cov = |a: &[f64], b: &[f64]| {
        let (ma, mb) = (mean(a), mean(b));
        a.iter()
            .zip(b)
            .map(|(x, z)| (x - ma) * (z - mb))
            .sum::<f64>()
            / (a.len() - 1) as f64
    };
    let aucs: Vec<f64> = v10.iter().map(|v| mean(v)).collect();
    let k = scores.len();
    let c = (0..k)
        .map(|i| {
            (0..k)
                .map(|j| cov(&v10[i], &v10[j]) / m as f64 + cov(&v01[i], &v01[j]) / n as f64)
                .collect()
        })
        .collect();
    (aucs, c)
}

/// A one-pass, mergeable approximation of ROC AUC: per-class histograms of scores in [0, 1].
/// Two histograms built on different shards add up to the histogram of the whole data.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct BinnedAuc {
    pos: Vec<u64>,
    neg: Vec<u64>,
}

impl BinnedAuc {
    pub fn new(bins: usize) -> Self {
        BinnedAuc {
            pos: vec![0; bins],
            neg: vec![0; bins],
        }
    }

    pub fn update(&mut self, label: bool, score: f64) {
        let bins = self.pos.len();
        let b = ((score * bins as f64) as usize).min(bins - 1);
        if label {
            self.pos[b] += 1
        } else {
            self.neg[b] += 1
        }
    }

    pub fn merge(&mut self, other: &BinnedAuc) {
        for (a, b) in self.pos.iter_mut().zip(&other.pos) {
            *a += b;
        }
        for (a, b) in self.neg.iter_mut().zip(&other.neg) {
            *a += b;
        }
    }

    /// Pairs in different bins count by bin order; pairs in the same bin count half.
    pub fn auc(&self) -> f64 {
        let (mut neg_below, mut pairs) = (0u64, 0.0f64);
        for (&p, &n) in self.pos.iter().zip(&self.neg) {
            pairs += p as f64 * (neg_below as f64 + 0.5 * n as f64);
            neg_below += n;
        }
        let n_pos: u64 = self.pos.iter().sum();
        pairs / (n_pos as f64 * neg_below as f64)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    // the worked example of chapter 12.4: ten emails, four of them spam
    const S: [f64; 10] = [0.95, 0.85, 0.80, 0.70, 0.55, 0.45, 0.40, 0.30, 0.20, 0.10];
    const Y: [bool; 10] = [
        true, true, false, true, false, true, false, false, false, false,
    ];

    fn close(a: f64, b: f64) -> bool {
        (a - b).abs() < 1e-12
    }

    #[test]
    fn rates_at_threshold() {
        let pred: Vec<bool> = S.iter().map(|&s| s >= 0.5).collect();
        let c = Counts::new(&Y, &pred);
        assert_eq!((c.tp, c.fp, c.fn_, c.tn), (3, 2, 1, 4));
        assert!(close(c.precision(), 0.6) && close(c.recall(), 0.75));
        assert!(close(c.f1(), 2.0 / 3.0) && close(c.accuracy(), 0.7));
        assert!(close(c.mcc(), 10.0 / 600f64.sqrt()));
    }

    #[test]
    fn auc_counts_pairs() {
        assert!(close(roc_auc(&Y, &S), 21.0 / 24.0));
        // ties count half: all scores equal gives 0.5
        assert!(close(roc_auc(&Y, &[0.3; 10]), 0.5));
    }

    #[test]
    fn auc_ignores_monotone_transforms() {
        let logits: Vec<f64> = S.iter().map(|p| (p / (1.0 - p)).ln()).collect();
        assert!(close(roc_auc(&Y, &logits), roc_auc(&Y, &S)));
    }

    #[test]
    fn average_precision_by_hand() {
        let expected = (1.0 + 1.0 + 0.75 + 4.0 / 6.0) / 4.0;
        assert!(close(average_precision(&Y, &S), expected));
    }

    #[test]
    fn delong_variance_by_hand() {
        let (aucs, cov) = delong(&Y, &[&S]);
        assert!(close(aucs[0], 0.875));
        // positives beat 1, 1, 5/6, 2/3 of the negatives; negatives sit below 1/2, 3/4, 1, 1, 1, 1
        let var_pos = (2.0 * 0.125f64.powi(2)
            + (5.0 / 6.0 - 0.875f64).powi(2)
            + (2.0 / 3.0 - 0.875f64).powi(2))
            / 3.0;
        let var_neg = (0.375f64.powi(2) + 0.125f64.powi(2) + 4.0 * 0.125f64.powi(2)) / 5.0;
        assert!(close(cov[0][0], var_pos / 4.0 + var_neg / 6.0));
    }

    #[test]
    fn binned_auc_merges_and_converges() {
        let mut whole = BinnedAuc::new(1000);
        let (mut a, mut b) = (BinnedAuc::new(1000), BinnedAuc::new(1000));
        for (k, (&t, &s)) in Y.iter().zip(&S).enumerate() {
            whole.update(t, s);
            if k % 2 == 0 {
                a.update(t, s)
            } else {
                b.update(t, s)
            }
        }
        a.merge(&b);
        assert_eq!(a, whole);
        // with every score in its own bin the binned AUC is exact
        assert!(close(whole.auc(), roc_auc(&Y, &S)));
    }

    #[test]
    fn log_loss_and_brier() {
        let p: Vec<f64> = S.to_vec();
        let ll = log_loss(&Y, &p);
        let br = brier(&Y, &p);
        assert!((ll - 0.4973).abs() < 1e-4 && (br - 0.1660).abs() < 1e-12);
    }
}
