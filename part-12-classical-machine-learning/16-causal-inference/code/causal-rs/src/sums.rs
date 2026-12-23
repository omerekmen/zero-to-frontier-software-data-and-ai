//! What an experiment has to remember about a group: six numbers. `y` is what counts. `x` is
//! what was known before (for CUPED), or the lower part of a ratio.

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Sums {
    pub count: f64,
    pub x: f64, // means
    pub y: f64,
    xx: f64, // squares and products around the means
    xy: f64,
    yy: f64,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Effect {
    pub value: f64,
    pub error: f64,
}

impl Sums {
    /// One more customer (Welford's method).
    pub fn add(&mut self, x: f64, y: f64) {
        self.count += 1.0;
        let (dx, dy) = (x - self.x, y - self.y);
        self.x += dx / self.count;
        self.y += dy / self.count;
        self.xx += dx * (x - self.x);
        self.xy += dx * (y - self.y);
        self.yy += dy * (y - self.y);
    }

    /// Two parts of a group together, for example from two servers.
    pub fn merge(self, other: Self) -> Self {
        let count = self.count + other.count;
        let part = if count > 0.0 { other.count / count } else { 0.0 };
        let (dx, dy) = (other.x - self.x, other.y - self.y);
        let weight = self.count * part;
        Self {
            count,
            x: self.x + dx * part,
            y: self.y + dy * part,
            xx: self.xx + other.xx + dx * dx * weight,
            xy: self.xy + other.xy + dx * dy * weight,
            yy: self.yy + other.yy + dy * dy * weight,
        }
    }

    /// The variance of the mean of y - slope · x.
    fn variance(&self, slope: f64) -> f64 {
        let squares = self.yy - 2.0 * slope * self.xy + slope * slope * self.xx;
        squares / (self.count - 1.0) / self.count
    }
}

fn difference(a: &Sums, b: &Sums, slope: f64) -> Effect {
    let value = a.y - b.y - slope * (a.x - b.x);
    Effect { value, error: (a.variance(slope) + b.variance(slope)).sqrt() }
}

/// The difference of the means.
pub fn plain(a: &Sums, b: &Sums) -> Effect {
    difference(a, b, 0.0)
}

/// The same without what the past explains (CUPED).
pub fn without_past(a: &Sums, b: &Sums) -> Effect {
    let all = a.merge(*b);
    difference(a, b, if all.xx > 0.0 { all.xy / all.xx } else { 0.0 })
}

/// The difference of two ratios such as revenue per order (delta method).
pub fn ratio(a: &Sums, b: &Sums) -> Effect {
    let [p, q] = [a, b].map(|group| group.y / group.x);
    let variance = a.variance(p) / a.x.powi(2) + b.variance(q) / b.x.powi(2);
    Effect { value: p - q, error: variance.sqrt() }
}

/// Half the width of an interval that is right at all looks together.
pub fn anytime(effect: Effect, people: f64, planned: f64, alpha: f64) -> f64 {
    let start = planned / 8.2;
    let looks = (1.0 + start / people) * ((1.0 + people / start) / (alpha * alpha)).ln();
    effect.error * looks.sqrt()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn collect(rows: &[(f64, f64)]) -> Sums {
        let mut sums = Sums::default();
        rows.iter().for_each(|&(x, y)| sums.add(x, y));
        sums
    }

    fn close(a: f64, b: f64) -> bool {
        (a - b).abs() < 1e-12
    }

    #[test]
    fn the_worked_example() {
        let a = collect(&[(2.0, 5.0), (4.0, 6.0), (6.0, 9.0), (8.0, 10.0)]);
        let b = collect(&[(2.0, 2.0), (4.0, 5.0), (6.0, 6.0), (8.0, 9.0)]);
        let (before, after) = (plain(&a, &b), without_past(&a, &b));
        assert!(close(before.value, 2.0) && (before.error - 1.87).abs() < 0.01);
        assert!(close(after.value, 2.0) && (after.error - 0.41).abs() < 0.01);
    }

    #[test]
    fn two_servers_are_as_good_as_one() {
        let rows: Vec<_> = (0..50).map(|i| (f64::from(i % 7), f64::from(i * i % 11))).collect();
        let whole = collect(&rows);
        let parts = collect(&rows[..13]).merge(collect(&rows[13..]));
        for (a, b) in [(whole.y, parts.y), (whole.xx, parts.xx), (whole.xy, parts.xy)] {
            assert!((a - b).abs() < 1e-9);
        }
        assert_eq!(whole.merge(Sums::default()), whole);
        assert_eq!(Sums::default().merge(whole), whole);
    }

    #[test]
    fn one_order_per_customer_makes_the_ratio_a_mean() {
        let a = collect(&[(1.0, 3.0), (1.0, 5.0), (1.0, 10.0)]);
        let b = collect(&[(1.0, 2.0), (1.0, 2.0), (1.0, 5.0)]);
        assert_eq!(ratio(&a, &b), plain(&a, &b));
    }
}
