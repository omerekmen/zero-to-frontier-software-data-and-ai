use recipe_rs::{Huber, Linear, Momentum, Sgd, Squared, mean_loss, train};

fn main() {
    // DATA: y = 3x - 1 plus small noise; every 20th training point is a gross outlier.
    let mut state: u64 = 7;
    let mut uniform = move || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        (state >> 11) as f64 / (1u64 << 53) as f64 * 2.0 - 1.0 // in [-1, 1)
    };
    let make = |n: usize, outliers: bool, u: &mut dyn FnMut() -> f64| {
        let xs: Vec<Vec<f64>> = (0..n).map(|_| vec![u()]).collect();
        let ys: Vec<f64> = xs
            .iter()
            .enumerate()
            .map(|(i, x)| {
                3.0 * x[0] - 1.0 + 0.1 * u() + if outliers && i % 20 == 0 { 20.0 } else { 0.0 }
            })
            .collect();
        (xs, ys)
    };
    let (train_x, train_y) = make(200, true, &mut uniform);
    let (test_x, test_y) = make(200, false, &mut uniform);

    // MODEL + LOSS + OPTIMIZER: swap any part without touching the others.
    let mut a = Linear::new(1);
    train(
        &mut a,
        &Squared,
        &mut Sgd { lr: 0.1 },
        &train_x,
        &train_y,
        3_000,
    );
    let mut b = Linear::new(1);
    train(
        &mut b,
        &Huber { delta: 1.0 },
        &mut Sgd { lr: 0.5 },
        &train_x,
        &train_y,
        3_000,
    );
    let mut c = Linear::new(1);
    train(
        &mut c,
        &Huber { delta: 1.0 },
        &mut Momentum::new(0.1, 0.9),
        &train_x,
        &train_y,
        3_000,
    );

    // EVALUATION: squared error on clean test data.
    for (name, m) in [
        ("squared loss + SGD", &a),
        ("Huber loss + SGD", &b),
        ("Huber loss + momentum", &c),
    ] {
        println!(
            "{name:22} intercept = {:6.3}, slope = {:5.3}, test MSE = {:.4}",
            m.params[0],
            m.params[1],
            mean_loss(m, &Squared, &test_x, &test_y)
        );
    }
}
