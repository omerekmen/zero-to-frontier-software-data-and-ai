//! Chapter 2.9, layer 4: tensors, automatic differentiation and training with Candle.

use candle_core::{DType, Device, Tensor, Var};
use candle_nn::{AdamW, Linear, Module, Optimizer, ParamsAdamW, VarBuilder, VarMap, linear, loss};
use ch2_9::{FEATURES, SplitMix64, load_features, timed_ms};

/// The network of chapter 2.6: 8 inputs, two hidden layers of 32, one output.
/// The names "0", "2" and "4" match PyTorch's nn.Sequential, for the deployment layer.
struct Mlp {
    l1: Linear,
    l2: Linear,
    l3: Linear,
}

impl Mlp {
    fn new(vb: VarBuilder) -> candle_core::Result<Self> {
        Ok(Mlp {
            l1: linear(8, 32, vb.pp("0"))?,
            l2: linear(32, 32, vb.pp("2"))?,
            l3: linear(32, 1, vb.pp("4"))?,
        })
    }
}

impl Module for Mlp {
    fn forward(&self, x: &Tensor) -> candle_core::Result<Tensor> {
        let h = self.l1.forward(x)?.relu()?;
        let h = self.l2.forward(&h)?.relu()?;
        self.l3.forward(&h)
    }
}

fn rmse(model: &Mlp, x: &Tensor, y: &Tensor) -> candle_core::Result<f32> {
    loss::mse(&model.forward(x)?, y)?.sqrt()?.to_scalar::<f32>()
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let dev = Device::Cpu;

    // 1. Tensors: a shape, a dtype, a device; shape errors are values, not crashes.
    let a = Tensor::new(&[[1f32, 2., 3.], [4., 5., 6.]], &dev)?;
    let b = Tensor::new(&[10f32, 20., 30.], &dev)?;
    println!(
        "1. a: shape {:?}, dtype {:?}, device {:?}",
        a.dims(),
        a.dtype(),
        a.device()
    );
    println!("   a + b, broadcast:\n{}", a.broadcast_add(&b)?);
    println!("   a @ a.T:\n{}", a.matmul(&a.t()?)?);
    match a.matmul(&a) {
        Ok(_) => println!("   a @ a: no error?"),
        Err(e) => println!("   a @ a: Err({e})"),
    }

    // 2. Automatic differentiation: the gradient of sum(w^2) is 2w.
    let w = Var::new(&[1f32, -2., 3.], &dev)?;
    let grads = w.as_tensor().sqr()?.sum_all()?.backward()?;
    println!(
        "2. gradient of sum(w^2) at w = [1, -2, 3]: {}",
        grads.get(&w).unwrap()
    );

    // 3. Train chapter 2.6's network on the same features.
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
    let xtr = Tensor::from_vec(xtr, (ntr, 8), &dev)?;
    let ytr = Tensor::from_vec(ytr, (ntr, 1), &dev)?;
    let xva = Tensor::from_vec(xva, (nva, 8), &dev)?;
    let yva = Tensor::from_vec(yva, (nva, 1), &dev)?;

    // Candle cannot seed its CPU random generator (set_seed returns an error), so for a fair
    // comparison the network starts from the weights PyTorch drew with seed 0.
    let mut varmap = VarMap::new();
    let model = Mlp::new(VarBuilder::from_varmap(&varmap, DType::F32, &dev))?;
    varmap.load("../../python/models/fare_mlp_init.safetensors")?;
    let n_params: usize = varmap.all_vars().iter().map(|v| v.elem_count()).sum();
    println!("3. {ntr} training rows, {nva} validation rows, {n_params} parameters");
    println!(
        "   dev.set_seed(0) succeeded: {}; starting from PyTorch's seed-0 weights",
        dev.set_seed(0).is_ok()
    );
    // Candle's AdamW defaults match PyTorch's (weight decay 0.01); only the rate differs.
    let params = ParamsAdamW {
        lr: 3e-3,
        ..Default::default()
    };
    let mut opt = AdamW::new(varmap.all_vars(), params)?;
    let mut rng = SplitMix64::new(0);
    let mut order: Vec<u32> = (0..ntr as u32).collect();
    let mut train_ms = 0.0; // training only; the RMSE checks are not timed
    for epoch in 1..=20 {
        rng.shuffle(&mut order);
        let (ms, done) = timed_ms(|| -> candle_core::Result<()> {
            for batch in order.chunks(256) {
                let idx = Tensor::from_slice(batch, batch.len(), &dev)?;
                let pred = model.forward(&xtr.index_select(&idx, 0)?)?;
                let l = loss::mse(&pred, &ytr.index_select(&idx, 0)?)?;
                opt.backward_step(&l)?; // gradients, then one AdamW update
            }
            Ok(())
        });
        done?;
        train_ms += ms;
        if [1, 5, 10, 20].contains(&epoch) {
            println!(
                "   epoch {epoch:>2}: train RMSE {:.3}, validation RMSE {:.3} euros",
                rmse(&model, &xtr, &ytr)?,
                rmse(&model, &xva, &yva)?
            );
        }
    }
    println!("   training for 20 epochs took {:.2} s", train_ms / 1e3);
    Ok(())
}
