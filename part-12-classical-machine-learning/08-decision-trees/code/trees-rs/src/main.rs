use std::error::Error;
use std::time::Instant;
use trees_rs::{Criterion, Data, LEAF, Params, Tree, bin, fit_exact, fit_histogram};

/// Comma-separated rows; the last column is the class label.
fn load_csv(path: &str) -> Result<Data, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let (mut x, mut y, mut dim) = (Vec::new(), Vec::new(), 0);
    for line in text.lines().filter(|l| !l.is_empty()) {
        let row: Vec<f64> = line.split(',').map(str::parse).collect::<Result<_, _>>()?;
        dim = row.len() - 1;
        x.extend(row[..dim].iter().map(|&v| v as f32));
        y.push(row[dim] as u8);
    }
    Ok(Data::new(x, dim, y))
}

/// The synthetic data of timings.py: raw little-endian f32 features and u8 labels.
fn load_raw(n: usize, dim: usize) -> Result<Data, Box<dyn Error>> {
    let xb = std::fs::read("../python/syn_x.f32")?;
    let y = std::fs::read("../python/syn_y.u8")?;
    let x: Vec<f32> = xb
        .as_chunks::<4>()
        .0
        .iter()
        .map(|b| f32::from_le_bytes(*b))
        .collect();
    assert_eq!((x.len(), y.len()), (n * dim, n));
    Ok(Data::new(x, dim, y))
}

fn subset(d: &Data, from: usize, to: usize) -> Data {
    Data::new(
        d.x[from * d.dim..to * d.dim].to_vec(),
        d.dim,
        d.y[from..to].to_vec(),
    )
}

/// Fastest of three runs in seconds, and the last run's result.
fn best_of<T>(mut f: impl FnMut() -> T) -> (f64, T) {
    let mut best = f64::INFINITY;
    let mut out = None;
    for _ in 0..3 {
        let t0 = Instant::now();
        out = Some(f());
        best = best.min(t0.elapsed().as_secs_f64());
    }
    (best, out.expect("ran at least once"))
}

fn print_tree(t: &Tree, k: usize, names: &[&str], indent: usize) {
    let node = &t.nodes[k];
    let pad = "|   ".repeat(indent);
    if node.feature == LEAF {
        println!("  {pad}|--- counts {:?}", node.counts);
        return;
    }
    println!("  {pad}|--- {} <= {}", names[node.feature], node.threshold);
    print_tree(t, node.left, names, indent + 1);
    println!("  {pad}|--- {} >  {}", names[node.feature], node.threshold);
    print_tree(t, node.right, names, indent + 1);
}

fn worked_example() {
    println!("worked example: 14 students (hours studied, hours slept)");
    let rows: [(f32, f32, u8); 14] = [
        (1.0, 6.0, 0),
        (2.0, 8.0, 0),
        (2.0, 4.0, 0),
        (3.0, 7.0, 0),
        (4.0, 5.0, 0),
        (4.0, 9.0, 1),
        (5.0, 8.0, 1),
        (6.0, 4.0, 0),
        (6.0, 7.0, 1),
        (7.0, 6.0, 1),
        (8.0, 5.0, 0),
        (9.0, 8.0, 1),
        (9.0, 5.0, 1),
        (1.0, 9.0, 0),
    ];
    let x = rows.iter().flat_map(|r| [r.0, r.1]).collect();
    let d = Data::new(x, 2, rows.iter().map(|r| r.2).collect());
    let tree = fit_exact(&d, &Params::default());
    print_tree(&tree, 0, &["studied", "slept"], 0);
}

fn against_sklearn() -> Result<(), Box<dyn Error>> {
    println!("\nagainst scikit-learn (files written by export_for_rust.py)");
    let train = load_csv("../python/bc_train.csv")?;
    let test = load_csv("../python/bc_test.csv")?;
    for (name, criterion) in [("gini", Criterion::Gini), ("entropy", Criterion::Entropy)] {
        let sk = std::fs::read_to_string(format!("../python/bc_sklearn_{name}_pred.csv"))?;
        let sk: Vec<u8> = sk.lines().map(str::parse).collect::<Result<_, _>>()?;
        let p = Params {
            criterion,
            ..Params::default()
        };
        let tree = fit_exact(&train, &p);
        let agree = (0..test.len())
            .filter(|&i| tree.predict(test.row(i)) == sk[i])
            .count();
        println!(
            "  breast cancer, {name:7}: {} nodes, {} leaves, depth {}, test accuracy {:.4};\
             \x20predictions agree with sklearn on {agree}/{}",
            tree.nodes.len(),
            tree.n_leaves(),
            tree.depth(),
            tree.accuracy(&test),
            test.len()
        );
    }
    let digits = load_csv("../python/digits.csv")?;
    let tree = fit_exact(&digits, &Params::default());
    println!(
        "  digits, fully grown: {} leaves, training accuracy {:.4}",
        tree.n_leaves(),
        tree.accuracy(&digits)
    );
    Ok(())
}

fn timings() -> Result<(), Box<dyn Error>> {
    let all = load_raw(1_100_000, 20)?;
    let test = subset(&all, 1_000_000, 1_100_000);
    println!(
        "\nDepth-10 trees, Gini, one thread; synthetic data of timings.py, 100,000 test points;\
         \x20seconds, best of 3"
    );
    println!(
        "        n   exact: fit  predict  leaves     acc   bin: fit  histogram: fit  predict  leaves     acc"
    );
    let depth10 = Params {
        max_depth: Some(10),
        ..Params::default()
    };
    for n in [10_000, 30_000, 100_000, 300_000, 1_000_000] {
        let d = subset(&all, 0, n);
        let (t_ex, ex) = best_of(|| fit_exact(&d, &depth10));
        let (t_exp, acc_ex) = best_of(|| ex.accuracy(&test));
        let (t_bin, b) = best_of(|| bin(&d, 256));
        let (t_hi, hi) = best_of(|| fit_histogram(&d, &b, &depth10));
        let (t_hip, acc_hi) = best_of(|| hi.accuracy(&test));
        println!(
            "  {n:7}   {t_ex:10.3}  {t_exp:7.3}  {:6}  {acc_ex:.4}   {t_bin:8.3}  {t_hi:14.3}\
             \x20 {t_hip:7.3}  {:6}  {acc_hi:.4}",
            ex.n_leaves(),
            hi.n_leaves()
        );
    }
    println!("\nFully grown exact trees; seconds, best of 3");
    println!("        n        fit   predict   leaves    depth     acc");
    for n in [10_000, 30_000, 100_000, 300_000] {
        let d = subset(&all, 0, n);
        let (t_ex, ex) = best_of(|| fit_exact(&d, &Params::default()));
        let (t_exp, acc) = best_of(|| ex.accuracy(&test));
        println!(
            "  {n:7}   {t_ex:8.3}   {t_exp:7.3}   {:6}   {:6}  {acc:.4}",
            ex.n_leaves(),
            ex.depth()
        );
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    worked_example();
    against_sklearn()?;
    timings()?;
    Ok(())
}
