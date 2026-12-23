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
