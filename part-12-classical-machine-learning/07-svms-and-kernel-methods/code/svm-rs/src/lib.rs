//! Support vector machines from scratch: the kernel SVM dual solved by SMO with libsvm's
//! second-order working-set selection and an LRU cache of kernel rows, and the linear SVM
//! solved by dual coordinate descent.

/// SplitMix64, a small and fast 64-bit generator (Steele, Lea and Flood, 2014).
pub struct SplitMix64(pub u64);

impl SplitMix64 {
    pub fn next_u64(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    /// Uniform on [0, 1) with 53 random bits.
    pub fn next_f64(&mut self) -> f64 {
        (self.next_u64() >> 11) as f64 * (1.0 / (1u64 << 53) as f64)
    }

    /// A random permutation of 0..n (Fisher-Yates).
    pub fn permutation(&mut self, n: usize) -> Vec<usize> {
        let mut p: Vec<usize> = (0..n).collect();
        for i in (1..n).rev() {
            let j = (self.next_u64() % (i as u64 + 1)) as usize;
            p.swap(i, j);
        }
        p
    }
}

/// Dot product with eight independent partial sums, which the compiler vectorizes.
pub fn dot(a: &[f64], b: &[f64]) -> f64 {
    let (ca, ra) = a.as_chunks::<8>();
    let (cb, rb) = b.as_chunks::<8>();
    let mut acc = [0.0f64; 8];
    for (x, y) in ca.iter().zip(cb) {
        for lane in 0..8 {
            acc[lane] += x[lane] * y[lane];
        }
    }
    let mut total: f64 = acc.iter().sum();
    for (x, y) in ra.iter().zip(rb) {
        total += x * y;
    }
    total
}

/// Points stored row by row, with their squared norms for fast RBF evaluations.
pub struct Data {
    pub x: Vec<f64>,
    pub dim: usize,
    norms: Vec<f64>,
}

impl Data {
    pub fn new(x: Vec<f64>, dim: usize) -> Self {
        let norms = x.chunks_exact(dim).map(|r| dot(r, r)).collect();
        Self { x, dim, norms }
    }

    pub fn len(&self) -> usize {
        self.norms.len()
    }

    pub fn is_empty(&self) -> bool {
        self.norms.is_empty()
    }

    pub fn row(&self, i: usize) -> &[f64] {
        &self.x[i * self.dim..(i + 1) * self.dim]
    }
}

#[derive(Clone, Copy, Debug)]
pub enum Kernel {
    Linear,
    /// exp(-gamma |a - b|^2)
    Rbf {
        gamma: f64,
    },
    /// (gamma a.b + coef0)^degree
    Poly {
        gamma: f64,
        coef0: f64,
        degree: i32,
    },
}

impl Kernel {
    pub fn eval(&self, a: &[f64], b: &[f64]) -> f64 {
        self.eval_with_norms(a, dot(a, a), b, dot(b, b))
    }

    /// |a - b|^2 = |a|^2 + |b|^2 - 2 a.b, so one dot product per pair.
    fn eval_with_norms(&self, a: &[f64], na: f64, b: &[f64], nb: f64) -> f64 {
        match *self {
            Kernel::Linear => dot(a, b),
            Kernel::Rbf { gamma } => (-gamma * (na + nb - 2.0 * dot(a, b)).max(0.0)).exp(),
            Kernel::Poly {
                gamma,
                coef0,
                degree,
            } => (gamma * dot(a, b) + coef0).powi(degree),
        }
    }

    pub fn between(&self, data: &Data, i: usize, q: &[f64], nq: f64) -> f64 {
        self.eval_with_norms(data.row(i), data.norms[i], q, nq)
    }
}

/// Rows of Q, Q_ij = y_i y_j K(x_i, x_j), computed on demand and kept in a least recently
/// used cache of fixed size, as libsvm does: the full matrix has n^2 entries.
pub struct QCache<'a> {
    data: &'a Data,
    y: &'a [f64],
    kernel: Kernel,
    capacity: usize,
    rows: Vec<Vec<f64>>,
    owner: Vec<usize>,
    slot_of: Vec<usize>,
    last_used: Vec<u64>,
    clock: u64,
    pub computed: u64,
}

const NONE: usize = usize::MAX;

impl<'a> QCache<'a> {
    pub fn new(data: &'a Data, y: &'a [f64], kernel: Kernel, cache_bytes: usize) -> Self {
        let n = data.len();
        let capacity = (cache_bytes / (8 * n.max(1))).max(2);
        Self {
            data,
            y,
            kernel,
            capacity,
            rows: Vec::new(),
            owner: Vec::new(),
            slot_of: vec![NONE; n],
            last_used: Vec::new(),
            clock: 0,
            computed: 0,
        }
    }

    pub fn row(&mut self, i: usize) -> &[f64] {
        self.clock += 1;
        let slot = self.slot_of[i];
        if slot != NONE {
            self.last_used[slot] = self.clock;
            return &self.rows[slot];
        }
        let slot = if self.rows.len() < self.capacity {
            self.rows.push(vec![0.0; self.data.len()]);
            self.owner.push(i);
            self.last_used.push(0);
            self.rows.len() - 1
        } else {
            // evict the least recently used row
            let (s, _) = self
                .last_used
                .iter()
                .enumerate()
                .min_by_key(|&(_, t)| *t)
                .expect("capacity is at least 2");
            self.slot_of[self.owner[s]] = NONE;
            self.owner[s] = i;
            s
        };
        let (d, y, kernel) = (self.data, self.y, self.kernel);
        let (xi, ni) = (d.row(i), d.norms[i]);
        for (j, q) in self.rows[slot].iter_mut().enumerate() {
            *q = y[i] * y[j] * kernel.between(d, j, xi, ni);
        }
        self.computed += 1;
        self.slot_of[i] = slot;
        self.last_used[slot] = self.clock;
        &self.rows[slot]
    }
}

pub struct SvmModel {
    pub alpha: Vec<f64>,
    pub b: f64,
    pub iterations: usize,
    pub objective: f64,
    pub violation: f64,
    pub rows_computed: u64,
}

const TAU: f64 = 1e-12;

/// C-SVC dual: minimize 1/2 a'Qa - sum(a) subject to 0 <= a <= C and y'a = 0, by SMO with
/// the second-order working-set selection of Fan, Chen and Lin (2005).
pub fn smo(
    data: &Data,
    y: &[f64],
    kernel: Kernel,
    c: f64,
    tol: f64,
    cache_bytes: usize,
) -> SvmModel {
    let n = data.len();
    let mut cache = QCache::new(data, y, kernel, cache_bytes);
    let qd: Vec<f64> = (0..n)
        .map(|t| kernel.eval(data.row(t), data.row(t)))
        .collect();
    let mut a = vec![0.0; n];
    let mut g = vec![-1.0; n]; // gradient Qa - e at a = 0
    let mut iterations = 0;
    let violation = loop {
        // i: the index that most wants to increase y_i a_i
        let (mut g_max, mut i) = (f64::NEG_INFINITY, NONE);
        for t in 0..n {
            let up = if y[t] > 0.0 { a[t] < c } else { a[t] > 0.0 };
            if up && -y[t] * g[t] > g_max {
                g_max = -y[t] * g[t];
                i = t;
            }
        }
        let qi = cache.row(i);
        // j: the partner that gives the largest decrease of the quadratic model
        let (mut g_max2, mut j, mut best) = (f64::NEG_INFINITY, NONE, f64::INFINITY);
        for t in 0..n {
            let low = if y[t] > 0.0 { a[t] > 0.0 } else { a[t] < c };
            if !low {
                continue;
            }
            let yg = y[t] * g[t];
            g_max2 = g_max2.max(yg);
            let grad_diff = g_max + yg;
            if grad_diff > 0.0 {
                let mut quad = qd[i] + qd[t] - 2.0 * y[i] * y[t] * qi[t];
                if quad <= 0.0 {
                    quad = TAU;
                }
                let gain = -grad_diff * grad_diff / quad;
                if gain < best {
                    best = gain;
                    j = t;
                }
            }
        }
        if g_max + g_max2 < tol || j == NONE {
            break g_max + g_max2;
        }
        let qij = qi[j];
        let (ai, aj) = (a[i], a[j]);
        if y[i] != y[j] {
            let delta = (-g[i] - g[j]) / (qd[i] + qd[j] + 2.0 * qij).max(TAU);
            let diff = ai - aj;
            a[i] += delta;
            a[j] += delta;
            if diff > 0.0 {
                if a[j] < 0.0 {
                    (a[j], a[i]) = (0.0, diff);
                }
            } else if a[i] < 0.0 {
                (a[i], a[j]) = (0.0, -diff);
            }
            if diff > 0.0 {
                if a[i] > c {
                    (a[i], a[j]) = (c, c - diff);
                }
            } else if a[j] > c {
                (a[j], a[i]) = (c, c + diff);
            }
        } else {
            let delta = (g[i] - g[j]) / (qd[i] + qd[j] - 2.0 * qij).max(TAU);
            let total = ai + aj;
            a[i] -= delta;
            a[j] += delta;
            if total > c {
                if a[i] > c {
                    (a[i], a[j]) = (c, total - c);
                }
            } else if a[j] < 0.0 {
                (a[j], a[i]) = (0.0, total);
            }
            if total > c {
                if a[j] > c {
                    (a[j], a[i]) = (c, total - c);
                }
            } else if a[i] < 0.0 {
                (a[i], a[j]) = (0.0, total);
            }
        }
        let (di, dj) = (a[i] - ai, a[j] - aj);
        let qi = cache.row(i);
        g.iter_mut().zip(qi).for_each(|(gt, q)| *gt += q * di);
        let qj = cache.row(j);
        g.iter_mut().zip(qj).for_each(|(gt, q)| *gt += q * dj);
        iterations += 1;
    };
    let objective = 0.5
        * a.iter()
            .zip(&g)
            .map(|(at, gt)| at * (gt - 1.0))
            .sum::<f64>();
    // b from the free support vectors, where y_t f(x_t) = 1 holds exactly
    let (mut sum_free, mut n_free) = (0.0, 0);
    let (mut ub, mut lb) = (f64::INFINITY, f64::NEG_INFINITY);
    for t in 0..n {
        let yg = y[t] * g[t];
        if a[t] > 0.0 && a[t] < c {
            sum_free += yg;
            n_free += 1;
        } else if (a[t] >= c && y[t] < 0.0) || (a[t] <= 0.0 && y[t] > 0.0) {
            ub = ub.min(yg);
        } else {
            lb = lb.max(yg);
        }
    }
    let rho = if n_free > 0 {
        sum_free / n_free as f64
    } else {
        (ub + lb) / 2.0
    };
    SvmModel {
        alpha: a,
        b: -rho,
        iterations,
        objective,
        violation,
        rows_computed: cache.computed,
    }
}

/// f(q) = sum over support vectors of alpha_i y_i K(x_i, q) + b.
pub fn decision(model: &SvmModel, data: &Data, y: &[f64], kernel: Kernel, q: &[f64]) -> f64 {
    let nq = dot(q, q);
    let mut f = model.b;
    for (i, &ai) in model.alpha.iter().enumerate() {
        if ai > 0.0 {
            f += ai * y[i] * kernel.between(data, i, q, nq);
        }
    }
    f
}

/// Linear SVM with the hinge loss: minimize 1/2 |w|^2 + C sum max(0, 1 - y_i w.x_i) by dual
/// coordinate descent (Hsieh et al., 2008). A constant feature 1 is appended, so the last
/// weight is the intercept and is penalized, as in liblinear. Returns (w, dual alphas, epochs).
pub fn dcd_hinge(
    x: &[f64],
    dim: usize,
    y: &[f64],
    c: f64,
    tol: f64,
    max_epochs: usize,
    seed: u64,
) -> (Vec<f64>, Vec<f64>, usize) {
    let n = y.len();
    let row = |i: usize| &x[i * dim..(i + 1) * dim];
    let qd: Vec<f64> = (0..n).map(|i| dot(row(i), row(i)) + 1.0).collect();
    let mut a = vec![0.0; n];
    let mut w = vec![0.0; dim + 1];
    let mut rng = SplitMix64(seed);
    for epoch in 1..=max_epochs {
        let (mut pg_max, mut pg_min) = (f64::NEG_INFINITY, f64::INFINITY);
        for i in rng.permutation(n) {
            let xi = row(i);
            let g = y[i] * (dot(&w[..dim], xi) + w[dim]) - 1.0;
            let pg = if a[i] == 0.0 {
                g.min(0.0)
            } else if a[i] == c {
                g.max(0.0)
            } else {
                g
            };
            pg_max = pg_max.max(pg);
            pg_min = pg_min.min(pg);
            if pg != 0.0 {
                let new = (a[i] - g / qd[i]).clamp(0.0, c);
                let step = (new - a[i]) * y[i];
                w[..dim]
                    .iter_mut()
                    .zip(xi)
                    .for_each(|(wk, xk)| *wk += step * xk);
                w[dim] += step;
                a[i] = new;
            }
        }
        if pg_max - pg_min < tol {
            return (w, a, epoch);
        }
    }
    (w, a, max_epochs)
}

/// 1/2 |w|^2 + C sum max(0, 1 - y_i (w.x_i + b)), with the intercept in the penalty.
pub fn primal_hinge(w: &[f64], x: &[f64], dim: usize, y: &[f64], c: f64) -> f64 {
    let loss: f64 = x
        .chunks_exact(dim)
        .zip(y)
        .map(|(xi, yi)| (1.0 - yi * (dot(&w[..dim], xi) + w[dim])).max(0.0))
        .sum();
    0.5 * dot(w, w) + c * loss
}

#[cfg(test)]
mod tests {
    use super::*;

    fn eight_points() -> (Data, Vec<f64>) {
        let pts = [
            3.0, 1.0, 3.0, -1.0, 6.0, 1.0, 6.0, -1.0, 1.0, 0.0, 0.0, 1.0, 0.0, -1.0, -1.0, 0.0,
        ];
        (
            Data::new(pts.to_vec(), 2),
            vec![1.0, 1.0, 1.0, 1.0, -1.0, -1.0, -1.0, -1.0],
        )
    }

    #[test]
    fn hard_margin_matches_the_hand_solution() {
        let (d, y) = eight_points();
        let m = smo(&d, &y, Kernel::Linear, 1e6, 1e-10, 1 << 20);
        let expected = [0.25, 0.25, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0];
        for (a, e) in m.alpha.iter().zip(expected) {
            assert!((a - e).abs() < 1e-9, "alpha {a} against {e}");
        }
        assert!((m.b + 2.0).abs() < 1e-9);
        assert!((m.objective + 0.5).abs() < 1e-9); // dual = -(primal) = -1/2 |w|^2
    }

    #[test]
    fn a_kernel_separates_what_a_line_cannot() {
        // labels +, -, -, + at x = -2, -1, 1, 2; with k = (x z)^2 the boundary is x^2 = 5/2
        let d = Data::new(vec![-2.0, -1.0, 1.0, 2.0], 1);
        let y = [1.0, -1.0, -1.0, 1.0];
        let k = Kernel::Poly {
            gamma: 1.0,
            coef0: 0.0,
            degree: 2,
        };
        let m = smo(&d, &y, k, 1e6, 1e-10, 1 << 20);
        assert!((m.b + 5.0 / 3.0).abs() < 1e-8);
        for (x, f) in [(0.0, -5.0 / 3.0), (1.5, -1.0 / 6.0), (3.0, 13.0 / 3.0)] {
            assert!((decision(&m, &d, &y, k, &[x]) - f).abs() < 1e-8);
        }
    }

    fn random_problem(n: usize, seed: u64) -> (Data, Vec<f64>) {
        let mut rng = SplitMix64(seed);
        let x: Vec<f64> = (0..n * 3).map(|_| rng.next_f64() * 4.0 - 2.0).collect();
        let y = x
            .as_chunks::<3>()
            .0
            .iter()
            .map(|p| {
                if p[0] * p[0] + p[1] * p[1] + 0.3 * rng.next_f64() > 1.5 {
                    1.0
                } else {
                    -1.0
                }
            })
            .collect();
        (Data::new(x, 3), y)
    }

    #[test]
    fn the_solution_satisfies_the_constraints_and_kkt() {
        let (d, y) = random_problem(300, 1);
        let c = 5.0;
        let m = smo(&d, &y, Kernel::Rbf { gamma: 0.5 }, c, 1e-6, 1 << 20);
        assert!(m.violation < 1e-6);
        assert!(m.alpha.iter().all(|&a| (0.0..=c).contains(&a)));
        let ya: f64 = m.alpha.iter().zip(&y).map(|(a, yi)| a * yi).sum();
        assert!(ya.abs() < 1e-9);
    }

    #[test]
    fn a_tiny_cache_gives_identical_answers() {
        let (d, y) = random_problem(200, 2);
        let k = Kernel::Rbf { gamma: 1.0 };
        let big = smo(&d, &y, k, 1.0, 1e-3, 1 << 24);
        let tiny = smo(&d, &y, k, 1.0, 1e-3, 0); // two rows only
        assert_eq!(big.alpha, tiny.alpha);
        assert_eq!(big.iterations, tiny.iterations);
        assert!(tiny.rows_computed > big.rows_computed);
    }

    #[test]
    fn the_rbf_shortcut_matches_the_definition() {
        let (d, _) = random_problem(20, 3);
        let k = Kernel::Rbf { gamma: 0.7 };
        for i in 0..20 {
            for j in 0..20 {
                let (a, b) = (d.row(i), d.row(j));
                let direct =
                    (-0.7 * a.iter().zip(b).map(|(p, q)| (p - q).powi(2)).sum::<f64>()).exp();
                assert!((k.eval(a, b) - direct).abs() < 1e-12);
            }
        }
    }

    #[test]
    fn dual_coordinate_descent_closes_the_duality_gap() {
        let (d, y) = random_problem(300, 4);
        let (w, a, _) = dcd_hinge(&d.x, 3, &y, 1.0, 1e-8, 100_000, 0);
        let dual = a.iter().sum::<f64>() - 0.5 * dot(&w, &w);
        let primal = primal_hinge(&w, &d.x, 3, &y, 1.0);
        assert!(primal - dual >= -1e-9);
        assert!((primal - dual) / primal < 1e-6, "gap {}", primal - dual);
    }
}
