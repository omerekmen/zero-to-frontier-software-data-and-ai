//! Softmax regression on three Gaussian blobs, trained with the hand-derived backward pass.
//! Run with: cargo run --release

use linlayer::{Linear, cross_entropy, cross_entropy_backward};
use matrix::Matrix;

/// Standard normal samples from a small LCG plus the Box-Muller transform.
struct Normal(u64);
impl Normal {
    fn uniform(&mut self) -> f64 {
        self.0 = self
            .0
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        ((self.0 >> 11) as f64 + 0.5) / (1u64 << 53) as f64
    }
    fn sample(&mut self) -> f64 {
        let (u1, u2) = (self.uniform(), self.uniform());
        (-2.0 * u1.ln()).sqrt() * (2.0 * std::f64::consts::PI * u2).cos()
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let centers = [(0.0, 2.0), (-2.0, -1.0), (2.0, -1.0)];
    let per_class = 100;
    let n = per_class * centers.len();
    let mut rng = Normal(7);
    let mut data = Vec::with_capacity(n * 2);
    let mut labels = Vec::with_capacity(n);
    for (c, &(cx, cy)) in centers.iter().enumerate() {
        for _ in 0..per_class {
            data.push(cx + rng.sample());
            data.push(cy + rng.sample());
            labels.push(c);
        }
    }
    let x = Matrix::from_vec(n, 2, data)?;
    let mut layer = Linear::new(Matrix::zeros(2, 3), vec![0.0; 3])?;
    let lr = 0.5;
    for step in 0..=300 {
        let z = layer.forward(&x)?;
        if step % 50 == 0 {
            println!("step {step:3}: loss {:.4}", cross_entropy(&z, &labels));
        }
        let grads = layer.backward(&x, &cross_entropy_backward(&z, &labels))?;
        for i in 0..2 {
            for j in 0..3 {
                layer.w[(i, j)] -= lr * grads.dw[(i, j)];
            }
        }
        for (b, db) in layer.b.iter_mut().zip(&grads.db) {
            *b -= lr * db;
        }
    }
    let z = layer.forward(&x)?;
    let correct = (0..n)
        .filter(|&i| {
            let pred = (0..3)
                .max_by(|&a, &b| z[(i, a)].total_cmp(&z[(i, b)]))
                .unwrap();
            pred == labels[i]
        })
        .count();
    println!(
        "training accuracy: {correct}/{n} = {:.3}",
        correct as f64 / n as f64
    );
    Ok(())
}
