//! How well a score separates the strange rows from the others.

/// The chance that a random strange row has a higher score than a random normal one.
pub fn auc(scores: &[f32], strange: &[bool]) -> f64 {
    let mut order: Vec<usize> = (0..scores.len()).collect();
    order.sort_unstable_by(|&a, &b| scores[a].total_cmp(&scores[b]));
    let (mut below, mut wins) = (0.0, 0.0);
    for equal in order.chunk_by(|&a, &b| scores[a] == scores[b]) {
        let hits = equal.iter().filter(|&&i| strange[i]).count() as f64;
        let normal = equal.len() as f64 - hits;
        wins += hits * (below + normal / 2.0);
        below += normal;
    }
    wins / (below * (scores.len() as f64 - below))
}

/// How many of the `count` highest scores belong to strange rows.
pub fn found(scores: &[f32], strange: &[bool], count: usize) -> usize {
    let mut order: Vec<usize> = (0..scores.len()).collect();
    if count < order.len() {
        order.select_nth_unstable_by(count, |&a, &b| scores[b].total_cmp(&scores[a]));
        order.truncate(count);
    }
    order.into_iter().filter(|&i| strange[i]).count()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn places_two_and_three_of_six() {
        let strange = [false, true, true, false, false, false];
        let scores = [6.0, 5.0, 4.0, 3.0, 2.0, 1.0];
        assert_eq!(auc(&scores, &strange), 0.75);
        assert_eq!(auc(&[1.0; 6], &strange), 0.5);
        assert_eq!(found(&scores, &strange, 2), 1);
        assert_eq!(found(&scores, &strange, 9), 2);
    }
}
