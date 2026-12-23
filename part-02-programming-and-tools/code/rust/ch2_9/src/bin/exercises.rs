//! Chapter 2.9: checks for the exercises. Each numbered section prints what its answer sketch
//! quotes. Run it with RAYON_NUM_THREADS=1, so that Candle in section 5 uses one thread.

use candle_core::{DType, Device, Tensor, Var};
use candle_nn::{Linear, Module, VarBuilder, linear};
use ch2_9::{FEATURES, RIDES, load_features, load_rides, timed_ms};
use linfa::prelude::*;
use linfa_trees::DecisionTree;
use ndarray::{Array1, Array2, s};
use polars::prelude::*;
use std::collections::BTreeMap;
use std::error::Error;
use std::hint::black_box;
use tokenizers::Tokenizer;
use tokenizers::pre_tokenizers::byte_level::ByteLevel;

/// The error type of tokenizers, into which the other libraries' errors also convert.
type BoxError = Box<dyn Error + Send + Sync>;

const N_TRAIN: usize = 800_000;
const SAFETENSORS: &str = "../../python/models/fare_mlp.safetensors";
const TOKENIZER: &str = "../../python/models/tokenizer_python.json";

/// One fully connected layer on one input, with PyTorch's (out, in) row-major weights.
fn dense(x: &[f32], w: &[f32], b: &[f32], relu: bool) -> Vec<f32> {
    (0..b.len())
        .map(|o| {
            let row = &w[o * x.len()..(o + 1) * x.len()];
            let v = b[o] + x.iter().zip(row).map(|(a, c)| a * c).sum::<f32>();
            if relu { v.max(0.0) } else { v }
        })
        .collect()
}

fn main() -> Result<(), BoxError> {
    // 1. linfa: train and test accuracy of the decision tree of layer 2 as its depth grows.
    let r = load_rides(RIDES)?;
    let mut cities: Vec<&str> = Vec::new();
    for c in &r.city {
        if !cities.contains(&c.as_str()) {
            cities.push(c);
        }
    }
    let city: Vec<usize> = r
        .city
        .iter()
        .map(|c| cities.iter().position(|x| x == c).unwrap_or(0))
        .collect();
    let n = city.len();
    let x = Array2::from_shape_fn(
        (n, 2),
        |(i, j)| if j == 0 { r.distance[i] } else { r.fare[i] },
    );
    let y = Array1::from(city);
    let train = Dataset::new(
        x.slice(s![..N_TRAIN, ..]).to_owned(),
        y.slice(s![..N_TRAIN]).to_owned(),
    );
    let test = Dataset::new(
        x.slice(s![N_TRAIN.., ..]).to_owned(),
        y.slice(s![N_TRAIN..]).to_owned(),
    );
    let mut counts = vec![0usize; cities.len()];
    for &c in test.targets() {
        counts[c] += 1;
    }
    let majority = *counts.iter().max().unwrap_or(&0) as f64 / test.nsamples() as f64;
    println!(
        "1. decision tree, city from distance and fare; always guessing the commonest city: {majority:.4}"
    );
    for depth in [2, 4, 8, 12, 16, 24] {
        let (ms, tree) = timed_ms(|| DecisionTree::params().max_depth(Some(depth)).fit(&train));
        let tree = tree?;
        let acc_train = tree.predict(&train).confusion_matrix(&train)?.accuracy();
        let acc_test = tree.predict(&test).confusion_matrix(&test)?.accuracy();
        println!(
            "   depth {depth:>2}: train {acc_train:.4}, test {acc_test:.4}, fitted in {ms:.0} ms"
        );
    }

    // 2. Polars: rides, ratings and mean rating per payment method, against a hand loop.
    let df = LazyCsvReader::new(PlRefPath::from(RIDES))
        .finish()?
        .group_by([col("payment")])
        .agg([
            len().alias("rides"),
            col("rating").count().alias("ratings"),
            col("rating").mean().alias("mean_rating"),
        ])
        .sort(["payment"], Default::default())
        .collect()?;
    println!("2. Polars:\n{df}");
    let text = std::fs::read_to_string(RIDES)?;
    let mut by_pay: BTreeMap<&str, (u32, u32, f64)> = BTreeMap::new();
    for line in text.lines().skip(1) {
        let f: Vec<&str> = line.split(',').collect();
        let e = by_pay.entry(f[6]).or_default();
        e.0 += 1;
        if let Ok(v) = f[7].parse::<f64>() {
            e.1 += 1;
            e.2 += v;
        }
    }
    for (pay, (rides, ratings, sum)) in &by_pay {
        println!(
            "   by hand, {pay}: {rides} rides, {ratings} ratings, mean {:.4}; empty counted as 0: {:.4}",
            sum / f64::from(*ratings),
            sum / f64::from(*rides)
        );
    }

    // 3. Candle: the gradient of a mean squared error, against the formula (2/n) X^T (Xw + b - y).
    let dev = Device::Cpu;
    let feats = load_features(FEATURES)?;
    let n = 1000;
    let xs: Vec<f32> = feats.x[..n].iter().flatten().copied().collect();
    let w0: Vec<f32> = (0..8).map(|j| 0.1 * j as f32 - 0.3).collect();
    let b0 = 0.5f32;
    let x = Tensor::from_vec(xs.clone(), (n, 8), &dev)?;
    let y = Tensor::from_vec(feats.fare[..n].to_vec(), (n, 1), &dev)?;
    let w = Var::from_tensor(&Tensor::from_vec(w0.clone(), (8, 1), &dev)?)?;
    let b = Var::new(&[b0], &dev)?;
    let err = x.matmul(&w)?.broadcast_add(&b)?.sub(&y)?;
    let grads = err.sqr()?.mean_all()?.backward()?;
    let gw: Vec<f32> = grads
        .get(&w)
        .ok_or("no gradient for w")?
        .flatten_all()?
        .to_vec1()?;
    let gb = grads.get(&b).ok_or("no gradient for b")?.to_vec1::<f32>()?[0];
    let (mut hw, mut hb) = ([0f64; 8], 0f64);
    for (row, &yi) in feats.x[..n].iter().zip(&feats.fare[..n]) {
        let e = f64::from(b0)
            + row
                .iter()
                .zip(&w0)
                .map(|(a, c)| f64::from(*a) * f64::from(*c))
                .sum::<f64>()
            - f64::from(yi);
        for (h, a) in hw.iter_mut().zip(row) {
            *h += 2.0 * e * f64::from(*a) / n as f64;
        }
        hb += 2.0 * e / n as f64;
    }
    let rel = gw
        .iter()
        .zip(&hw)
        .chain(std::iter::once((&gb, &hb)))
        .map(|(g, h)| (f64::from(*g) - h).abs() / h.abs().max(1e-12))
        .fold(0.0, f64::max);
    println!(
        "3. Candle gradient for b {gb:.5}, by the formula {hb:.5}; largest relative gap over all 9: {rel:.1e}"
    );

    // 4. tokenizers: does decode(encode(s)) give s back?
    let samples = [
        "def fare(distance_km: float) -> float:",
        "Málaga → 12,50 €",
        "  two leading spaces",
    ];
    let mut tok = Tokenizer::from_file(TOKENIZER)?;
    for prefix in [true, false] {
        tok.with_pre_tokenizer(Some(ByteLevel::default().add_prefix_space(prefix)));
        println!("4. add_prefix_space({prefix}):");
        for s in samples {
            let enc = tok.encode(s, false)?;
            let back = tok.decode(enc.get_ids(), false)?;
            println!(
                "   {s:?}: {} bytes, {} characters, {} tokens, round trip {}",
                s.len(),
                s.chars().count(),
                enc.get_ids().len(),
                back == s
            );
        }
    }
    let enc = tok.encode(samples[1], false)?;
    println!("   tokens of {:?}: {:?}", samples[1], enc.get_tokens());

    // 5. Candle on one thread: time per ride as the batch grows.
    // SAFETY: the file is memory-mapped; nothing else modifies it while this program runs.
    let vb = unsafe { VarBuilder::from_mmaped_safetensors(&[SAFETENSORS], DType::F32, &dev)? };
    let layers: [Linear; 3] = [
        linear(8, 32, vb.pp("0"))?,
        linear(32, 32, vb.pp("2"))?,
        linear(32, 1, vb.pp("4"))?,
    ];
    let forward = |x: &Tensor| -> candle_core::Result<Tensor> {
        let h = layers[0].forward(x)?.relu()?;
        layers[2].forward(&layers[1].forward(&h)?.relu()?)
    };
    let all: Vec<f32> = feats.x.iter().flatten().copied().collect();
    println!("5. threads: {}", candle_core::utils::get_num_threads());
    for batch in [1usize, 8, 64, 512, 4096] {
        let xb = Tensor::from_vec(all[..batch * 8].to_vec(), (batch, 8), &dev)?;
        let reps = (200_000 / batch).max(20);
        for _ in 0..reps / 10 {
            black_box(forward(&xb)?);
        }
        let (ms, done) = timed_ms(|| -> candle_core::Result<()> {
            for _ in 0..reps {
                black_box(forward(&xb)?);
            }
            Ok(())
        });
        done?;
        let call_us = ms * 1e3 / reps as f64;
        println!(
            "   batch {batch:>4}: {call_us:>8.1} us per call, {:>6.3} us per ride",
            call_us / batch as f64
        );
    }

    // 6. safetensors by hand: an 8-byte length, a JSON header, then the raw numbers.
    let bytes = std::fs::read(SAFETENSORS)?;
    let len = u64::from_le_bytes(bytes[..8].try_into()?) as usize;
    let header: serde_json::Value = serde_json::from_slice(&bytes[8..8 + len])?;
    let data = &bytes[8 + len..];
    println!(
        "6. file {} bytes = 8 + header {len} + data {}",
        bytes.len(),
        data.len()
    );
    let table = header.as_object().ok_or("header is not a JSON object")?;
    let mut names: Vec<&String> = table.keys().filter(|k| *k != "__metadata__").collect();
    names.sort();
    let mut covered = 0;
    for name in &names {
        let t = &table[name.as_str()];
        let (a, z) = (t["data_offsets"][0].as_u64(), t["data_offsets"][1].as_u64());
        let (a, z) = (
            a.ok_or("bad offset")? as usize,
            z.ok_or("bad offset")? as usize,
        );
        covered += z - a;
        println!(
            "   {name:<9} {} shape {} bytes {a}..{z}",
            t["dtype"], t["shape"]
        );
    }
    println!("   tensors cover all data bytes: {}", covered == data.len());
    let get = |name: &str| -> Result<Vec<f32>, BoxError> {
        let o = &table[name]["data_offsets"];
        let (a, z) = (
            o[0].as_u64().ok_or("bad offset")?,
            o[1].as_u64().ok_or("bad offset")?,
        );
        Ok(data[a as usize..z as usize]
            .as_chunks::<4>()
            .0
            .iter()
            .map(|&c| f32::from_le_bytes(c))
            .collect())
    };
    let first = feats
        .train
        .iter()
        .position(|t| !t)
        .ok_or("no validation ride")?;
    let h = dense(&feats.x[first], &get("0.weight")?, &get("0.bias")?, true);
    let h = dense(&h, &get("2.weight")?, &get("2.bias")?, true);
    let out = dense(&h, &get("4.weight")?, &get("4.bias")?, false);
    println!(
        "   first validation ride, by hand from the raw bytes: {:?}",
        out[0]
    );
    Ok(())
}
