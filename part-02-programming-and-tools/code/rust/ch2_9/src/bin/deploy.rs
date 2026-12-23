//! Chapter 2.9, layer 7: train in Python, serve in Rust. The fare network trained by PyTorch in
//! chapter 2.6 runs here twice: its weights loaded into Candle from safetensors, and the whole
//! network loaded into tract from ONNX.

use candle_core::{DType, Device, Tensor};
use candle_nn::{Linear, Module, VarBuilder, linear};
use ch2_9::{FEATURES, load_features, timed_ms};
use std::hint::black_box;
use std::sync::Arc;
use tract_onnx::prelude::{Framework, InferenceModelExt, IntoRunnable, IntoTensor};
use tract_onnx::prelude::{TypedRunnableModel, tvec};

const SAFETENSORS: &str = "../../python/models/fare_mlp.safetensors";
const ONNX: &str = "../../python/models/fare_mlp.onnx";

struct Mlp {
    l1: Linear,
    l2: Linear,
    l3: Linear,
}

impl Module for Mlp {
    fn forward(&self, x: &Tensor) -> candle_core::Result<Tensor> {
        let h = self.l1.forward(x)?.relu()?;
        self.l3.forward(&self.l2.forward(&h)?.relu()?)
    }
}

type Tract = Arc<TypedRunnableModel>;

/// The ONNX network, optimized by tract. The batch size stays a symbol, `batch`, as PyTorch
/// exported it, and takes its value from each input.
fn tract_model() -> tract_onnx::prelude::TractResult<Tract> {
    tract_onnx::onnx()
        .model_for_path(ONNX)?
        .into_optimized()?
        .into_runnable()
}

fn run_tract(m: &Tract, x: &[f32], rows: usize) -> tract_onnx::prelude::TractResult<Vec<f32>> {
    let input = tract_onnx::prelude::tract_ndarray::Array2::from_shape_vec((rows, 8), x.to_vec())?;
    let out = m.run(tvec!(input.into_tensor().into()))?;
    Ok(out[0]
        .to_plain_array_view::<f32>()?
        .iter()
        .copied()
        .collect())
}

/// Mean microseconds per call over `reps` calls, after 100 warm-up calls.
fn per_call_us(reps: usize, mut f: impl FnMut()) -> f64 {
    for _ in 0..100 {
        f();
    }
    let (ms, ()) = timed_ms(|| (0..reps).for_each(|_| f()));
    ms * 1e3 / reps as f64
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let f = load_features(FEATURES)?;
    let (mut x, mut y) = (Vec::new(), Vec::new());
    for ((row, &fare), &train) in f.x.iter().zip(&f.fare).zip(&f.train) {
        if !train {
            x.extend_from_slice(row);
            y.push(fare);
        }
    }
    let n = y.len();
    let rmse = |p: &[f32]| {
        (p.iter()
            .zip(&y)
            .map(|(a, b)| ((a - b) as f64).powi(2))
            .sum::<f64>()
            / n as f64)
            .sqrt()
    };

    // 1. Candle: build the same layers, taking the weights from the safetensors file by name.
    let dev = Device::Cpu;
    // SAFETY: the file is memory-mapped; nothing else modifies it while this program runs.
    let vb = unsafe { VarBuilder::from_mmaped_safetensors(&[SAFETENSORS], DType::F32, &dev)? };
    let mlp = Mlp {
        l1: linear(8, 32, vb.pp("0"))?,
        l2: linear(32, 32, vb.pp("2"))?,
        l3: linear(32, 1, vb.pp("4"))?,
    };
    let xt = Tensor::from_vec(x.clone(), (n, 8), &dev)?;
    let candle_pred: Vec<f32> = mlp.forward(&xt)?.flatten_all()?.to_vec1()?;
    println!(
        "1. Candle: first predictions {:?}, validation RMSE {:.4}",
        &candle_pred[..3],
        rmse(&candle_pred)
    );

    // 2. tract: load and optimize the ONNX graph, then run it.
    let (load_ms, tract) = timed_ms(tract_model);
    let tract = tract?;
    let tract_pred = run_tract(&tract, &x, n)?;
    let gap = candle_pred
        .iter()
        .zip(&tract_pred)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0f32, f32::max);
    println!(
        "2. tract: loaded and optimized in {load_ms:.0} ms, first predictions {:?}, RMSE {:.4}, largest gap to Candle {gap:.1e}",
        &tract_pred[..3],
        rmse(&tract_pred)
    );

    // 3. Speed: one ride at a time, and all validation rides at once.
    let x1 = Tensor::from_vec(x[..8].to_vec(), (1, 8), &dev)?;
    let c1 = per_call_us(20_000, || {
        black_box(mlp.forward(&x1).unwrap());
    });
    let t1 = per_call_us(20_000, || {
        black_box(run_tract(&tract, &x[..8], 1).unwrap());
    });
    let cb = per_call_us(20, || {
        black_box(mlp.forward(&xt).unwrap());
    });
    let tb = per_call_us(20, || {
        black_box(run_tract(&tract, &x, n).unwrap());
    });
    println!(
        "3. one ride: Candle {c1:.1} us, tract {t1:.1} us; {n} rides: Candle {:.2} ms, tract {:.2} ms",
        cb / 1e3,
        tb / 1e3
    );
    Ok(())
}
