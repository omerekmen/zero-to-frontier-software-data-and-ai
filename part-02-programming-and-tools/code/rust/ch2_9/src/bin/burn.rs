//! Chapter 2.9, layer 5: tensors, autodiff and the same network in Burn.

use burn::nn::{Linear, LinearConfig, Relu};
use burn::optim::{AdamWConfig, GradientsParams};
use burn::prelude::*;
use burn::tensor::{Int, TensorData};
use ch2_9::{FEATURES, SplitMix64, load_features, timed_ms};

/// The network of chapter 2.6. Deriving `Module` makes its parameters visible to the
/// optimizer, to saving and loading, and to moving between devices.
#[derive(Module, Debug)]
struct Mlp {
    l1: Linear,
    l2: Linear,
    l3: Linear,
    act: Relu,
}

impl Mlp {
    fn new(device: &Device) -> Self {
        Mlp {
            l1: LinearConfig::new(8, 32).init(device),
            l2: LinearConfig::new(32, 32).init(device),
            l3: LinearConfig::new(32, 1).init(device),
            act: Relu::new(),
        }
    }

    fn forward(&self, x: Tensor<2>) -> Tensor<2> {
        let h = self.act.forward(self.l1.forward(x));
        let h = self.act.forward(self.l2.forward(h));
        self.l3.forward(h)
    }
}

fn rmse(model: &Mlp, x: &Tensor<2>, y: &Tensor<2>) -> f32 {
    let mse = (model.forward(x.clone()) - y.clone()).powi_scalar(2).mean();
    mse.sqrt().into_data().as_slice::<f32>().expect("f32 data")[0]
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // The pure-Rust CPU backend, with gradients recorded for tensors made on it.
    let device = Device::flex().autodiff();
    device.seed(0);

    // 1. Tensors: the rank is part of the type, Tensor<2>; shapes are checked when it runs.
    let a = Tensor::<2>::from_floats([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]], &device);
    println!(
        "1. a: shape {:?}\n{}",
        a.dims(),
        a.clone().matmul(a.clone().transpose())
    );
    let bad = std::panic::catch_unwind(|| a.clone().matmul(a.clone()));
    println!(
        "   a @ a with shapes [2, 3] and [2, 3] panicked: {}",
        bad.is_err()
    );

    // 2. Automatic differentiation: the gradient of sum(w^2) is 2w.
    let w = Tensor::<1>::from_floats([1.0, -2.0, 3.0], &device).require_grad();
    let grads = w.clone().powi_scalar(2).sum().backward();
    println!(
        "2. gradient of sum(w^2) at w = [1, -2, 3]: {}",
        w.grad(&grads).expect("gradient")
    );

    // 3. Train the network on the features of chapter 2.6.
    let f = load_features(FEATURES)?;
    let (mut xtr, mut ytr, mut xva, mut yva) = (vec![], vec![], vec![], vec![]);
    for ((x, &y), &t) in f.x.iter().zip(&f.fare).zip(&f.train) {
        if t {
            xtr.extend_from_slice(x);
            ytr.push(y);
        } else {
            xva.extend_from_slice(x);
            yva.push(y);
        }
    }
    let (ntr, nva) = (ytr.len(), yva.len());
    let xtr = Tensor::<2>::from_data(TensorData::new(xtr, [ntr, 8]), &device);
    let ytr = Tensor::<2>::from_data(TensorData::new(ytr, [ntr, 1]), &device);
    let xva = Tensor::<2>::from_data(TensorData::new(xva, [nva, 8]), &device);
    let yva = Tensor::<2>::from_data(TensorData::new(yva, [nva, 1]), &device);

    let mut model = Mlp::new(&device);
    println!(
        "3. {ntr} training rows, {nva} validation rows, {} parameters",
        model.num_params()
    );
    // Burn's AdamW defaults differ from PyTorch's (epsilon 1e-5, weight decay 1e-4); match them.
    let mut opt = AdamWConfig::new()
        .with_epsilon(1e-8)
        .with_weight_decay(0.01)
        .init();
    let mut rng = SplitMix64::new(0);
    let mut order: Vec<i64> = (0..ntr as i64).collect();
    let mut train_ms = 0.0; // training only; the RMSE checks are not timed
    for epoch in 1..=20 {
        rng.shuffle(&mut order);
        let (ms, ()) = timed_ms(|| {
            for batch in order.chunks(256) {
                let idx = Tensor::<1, Int>::from_data(
                    TensorData::new(batch.to_vec(), [batch.len()]),
                    &device,
                );
                let pred = model.forward(xtr.clone().select(0, idx.clone()));
                let loss = (pred - ytr.clone().select(0, idx)).powi_scalar(2).mean();
                let grads = GradientsParams::from_grads(loss.backward(), &model);
                model = opt.step(3e-3, model.clone(), grads);
            }
        });
        train_ms += ms;
        if [1, 5, 10, 20].contains(&epoch) {
            println!(
                "   epoch {epoch:>2}: train RMSE {:.3}, validation RMSE {:.3} euros",
                rmse(&model, &xtr, &ytr),
                rmse(&model, &xva, &yva)
            );
        }
    }
    println!("   training for 20 epochs took {:.2} s", train_ms / 1e3);
    Ok(())
}
