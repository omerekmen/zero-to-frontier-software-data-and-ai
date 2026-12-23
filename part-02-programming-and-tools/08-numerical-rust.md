# 2.8 Numerical Rust

[Contents](../README.md) · [Part II](README.md) · [← 2.7 Rust from zero](07-rust-from-zero.md) · [2.9 The Rust ML ecosystem →](09-the-rust-ml-ecosystem.md) · [Code](code/)

This chapter puts the Rust of chapter [2.7](07-rust-from-zero.md) to work on numbers: n-dimensional arrays, linear algebra, parallel loops, SIMD, and the benchmarking that tells you whether any of it helped. The last two layers go below the libraries, to the memory hierarchy and to the matrix multiplication at the heart of machine learning, and explain why a tuned library is ten times faster than the obvious three loops. Every program was run on the test machine and every number comes from a saved run. Timings vary from run to run on a shared machine, so they are given as the range over four runs.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L3 | Arrays with ndarray, linear algebra with nalgebra, iterators and floating-point accuracy | Port NumPy code to Rust, fit models with matrix decompositions, and write numerical loops that give accurate answers |
| L4 | Data parallelism with rayon, SIMD, benchmarking with criterion | Use every core and every vector lane safely, and measure the result without fooling yourself |
| L5 | The memory hierarchy, matrix multiplication | Explain a kernel's speed from the caches it uses, and know what a BLAS library does that the obvious code does not |

**Prerequisites.** Chapter [2.7](07-rust-from-zero.md) (Rust), chapter [2.3](03-numpy-and-vectorization.md) (NumPy arrays and memory layout), and the ride data of chapter [2.4](04-tabular-data-tools.md). Part I's chapters on linear algebra and numerical computing help with the second and third layers.

The environment: Rust 1.100.1 with the 2024 edition; ndarray 0.17.2, nalgebra 0.35.0, rayon 1.12.0, criterion 0.8.2 and matrixmultiply 0.3.11 from crates.io; Python 3.15 with NumPy 2.5.5 and OpenBLAS 0.3.34 for comparisons. The test machine is a virtual machine with two cores of an Intel Xeon that supports AVX-512, with a 48 KiB level-1 data cache and a 2 MiB level-2 cache per core, and a level-3 cache shared with other virtual machines. The code is one cargo package, `rust/ch2_8`: a small library in `src/` (data loading, kernels, matrix multiplication and a random number generator), one program per layer in `src/bin/`, a benchmark in `benches/`, and three programs in `errors/` that must not compile.

## [L3] Arrays with ndarray

The ndarray crate is Rust's counterpart to NumPy's array. Underneath it is the same idea as in chapter [2.3](03-numpy-and-vectorization.md): one flat buffer of numbers, a *shape* that says how many elements lie along each axis, and *strides* that say how far apart in the buffer neighbouring elements are along each axis. Views, transposes and slices change the shape and strides, not the data. Three kinds of value carry an array:

- `Array2<f64>` owns its buffer, as a `Vec` does. The `2` is the number of axes, which is part of the type; the length of each axis is known only at run time.
- `ArrayView2<'a, f64>` and `ArrayViewMut2<'a, f64>` borrow someone else's buffer, like `&[f64]` and `&mut [f64]`, so the borrow checker of chapter [2.7](07-rust-from-zero.md) keeps them from outliving it.
- `&ArrayRef2<f64>` is what a function should take since ndarray 0.17: an owned array and a view both turn into one, so the function accepts either. Code written for older versions takes a generic `&ArrayBase<S, Ix2>` instead.

Most NumPy operations have a direct translation:

| NumPy | ndarray |
| --- | --- |
| `a.shape`, `a.strides` | `a.shape()`, `a.strides()` (in elements, not bytes) |
| `a.T` | `a.t()`, a view |
| `a[:, 1]`, `a[:, ::2]`, `a[-1]` | `a.column(1)`, `a.slice(s![.., ..;2])`, `a.slice(s![-1, ..])` |
| `a.mean(axis=0)` | `a.mean_axis(Axis(0))` |
| `a @ b` | `a.dot(&b)` |
| `a.reshape(4, 2)` | `a.into_shape_with_order((4, 2))`, which returns a `Result` |
| `a[[0, 2]]` | `a.select(Axis(0), &[0, 2])`, a copy |

The program `src/bin/arrays.rs` tries these on a small array and then loads the million rides of chapter [2.4](04-tabular-data-tools.md) into a 1,000,000 by 3 matrix. The loader in `src/data.rs` splits each line of the CSV file as in chapter [2.7](07-rust-from-zero.md) and collects the three numeric columns into one `Vec`, which `Array2::from_shape_vec` turns into a matrix without copying.

```rust
//! Chapter 2.8, layer 1: n-dimensional arrays with ndarray, on the ride data.

use ch2_8::{best_ms, data};
use ndarray::prelude::*;

/// Takes any 2-D array of f64, owned or a view, and returns each column rescaled
/// to mean 0 and standard deviation 1.
fn standardize(x: &ArrayRef2<f64>) -> Array2<f64> {
    let mean = x.mean_axis(Axis(0)).expect("at least one row");
    let std = x.std_axis(Axis(0), 0.0);
    (x - mean) / std // shapes (n, 3) and (3,): broadcast along the rows
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let a = array![[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]];
    println!("1. a = {a}");
    println!("   shape {:?}, strides {:?}", a.shape(), a.strides());

    let t = a.t(); // a view: same buffer, strides swapped
    println!(
        "2. a.t(): shape {:?}, strides {:?}, same buffer: {}, standard layout: {}",
        t.shape(),
        t.strides(),
        t.as_ptr() == a.as_ptr(),
        t.is_standard_layout()
    );

    println!(
        "3. a[:, 1] = {}   a[:, ::2] = {}",
        a.column(1),
        a.slice(s![.., ..;2])
    );
    println!("   a[-1, ..] = {}", a.slice(s![-1, ..]));

    let mut b = a.clone();
    b.slice_mut(s![.., 0]).fill(0.0); // writes through the view into b
    b.row_mut(1).mapv_inplace(|v| v * 10.0);
    println!("4. b after b[:, 0] = 0 and b[1] *= 10: {b}");

    let row = array![10.0, 20.0, 30.0];
    let col = array![[100.0], [200.0]];
    println!("5. a + row = {}", &a + &row);
    println!("   a + col = {}", &a + &col);
    println!(
        "   [1, 2] broadcast to a's shape: {:?}",
        array![1.0, 2.0].broadcast(a.dim())
    );
    println!(
        "   reshape 6 values to (4, 2): {:?}",
        a.clone().into_shape_with_order((4, 2))
    );

    let (load_ms, rides) = best_ms(1, || data::load(data::RIDES));
    let rides = rides?;
    let x = &rides.x;
    println!(
        "6. loaded {} rides into a {:?} array, {:.0} MB, in {load_ms:.0} ms",
        x.nrows(),
        x.dim(),
        (x.len() * 8) as f64 / 1e6
    );
    println!("   columns {:?}", data::COLUMNS);
    println!("   mean {:.4}", x.mean_axis(Axis(0)).unwrap());
    println!("   std  {:.4}", x.std_axis(Axis(0), 0.0));

    let (std_ms, z) = best_ms(5, || standardize(x));
    println!(
        "7. standardized in {std_ms:.1} ms: max |mean| {:.1e}, std {:.4}",
        z.mean_axis(Axis(0))
            .unwrap()
            .iter()
            .fold(0.0f64, |m, v| m.max(v.abs())),
        z.std_axis(Axis(0), 0.0)
    );

    // The same values stored column by column: copy the transpose in standard layout, then
    // view it the other way round. Each column is now contiguous in memory.
    let xf = x.t().as_standard_layout().into_owned().reversed_axes();
    let (f_ms, zf) = best_ms(5, || standardize(&xf));
    println!(
        "   column-major copy: strides {:?}, standardized in {f_ms:.1} ms, max difference {:.0e}",
        xf.strides(),
        (&zf - &z).iter().fold(0.0f64, |m, v| m.max(v.abs()))
    );

    let n = z.nrows() as f64;
    let (corr_ms, corr) = best_ms(5, || z.t().dot(&z) / n);
    println!("8. correlation matrix (z.T @ z / n) in {corr_ms:.1} ms:\n{corr:.4}");

    let madrid = rides.cities.iter().position(|c| c == "Madrid").unwrap();
    let rows: Vec<usize> = (0..x.nrows())
        .filter(|&i| rides.city[i] == madrid)
        .collect();
    let fares = x.select(Axis(0), &rows); // copies the selected rows
    println!(
        "9. Madrid: {} rides, mean fare {:.4}, mean of fare per km {:.4}",
        fares.nrows(),
        fares.column(2).mean().unwrap(),
        (&fares.column(2) / &fares.column(0)).mean().unwrap()
    );
    Ok(())
}
```

`best_ms`, in `src/lib.rs`, runs a closure several times and returns the fastest time with the last result. Output of `cargo run --release --bin arrays` (run 4 of 4):

```text
1. a = [[1, 2, 3],
 [4, 5, 6]]
   shape [2, 3], strides [3, 1]
2. a.t(): shape [3, 2], strides [1, 3], same buffer: true, standard layout: false
3. a[:, 1] = [2, 5]   a[:, ::2] = [[1, 3],
 [4, 6]]
   a[-1, ..] = [4, 5, 6]
4. b after b[:, 0] = 0 and b[1] *= 10: [[0, 2, 3],
 [0, 50, 60]]
5. a + row = [[11, 22, 33],
 [14, 25, 36]]
   a + col = [[101, 102, 103],
 [204, 205, 206]]
   [1, 2] broadcast to a's shape: None
   reshape 6 values to (4, 2): Err(ShapeError/IncompatibleShape: incompatible shapes)
6. loaded 1000000 rides into a (1000000, 3) array, 24 MB, in 147 ms
   columns ["distance_km", "duration_min", "fare_eur"]
   mean [3.2553, 13.7635, 6.4467]
   std  [2.1451, 6.9107, 2.2310]
7. standardized in 29.3 ms: max |mean| 7.2e-14, std [1.0000, 1.0000, 1.0000]
   column-major copy: strides [1, 1000000], standardized in 19.2 ms, max difference 8e-14
8. correlation matrix (z.T @ z / n) in 7.5 ms:
[[1.0000, 0.9306, 0.9435],
 [0.9306, 1.0000, 0.8779],
 [0.9435, 0.8779, 1.0000]]
9. Madrid: 349767 rides, mean fare 7.0808, mean of fare per km 2.6401
```

The same steps in NumPy, `ch2_8_arrays_numpy.py`, check the numbers:

```python
"""Chapter 2.8, layer 1: the NumPy version of src/bin/arrays.rs, to check the numbers."""

import time
from collections.abc import Callable
from typing import Any

import numpy as np
import polars as pl


def best_ms(reps: int, f: Callable[[], Any]) -> tuple[float, Any]:
    best, out = float("inf"), None
    for _ in range(reps):
        t = time.perf_counter()
        out = f()
        best = min(best, (time.perf_counter() - t) * 1e3)
    return best, out


def standardize(x: np.ndarray) -> np.ndarray:
    return (x - x.mean(axis=0)) / x.std(axis=0)


df = pl.read_csv(
    "data/rides.csv", columns=["city", "distance_km", "duration_min", "fare_eur"]
)
x = df.select("distance_km", "duration_min", "fare_eur").to_numpy()
print(f"6. {x.shape} array, C-contiguous: {x.flags.c_contiguous}")
print(f"   mean {np.round(x.mean(axis=0), 4)}")
print(f"   std  {np.round(x.std(axis=0), 4)}")
ms, z = best_ms(5, lambda: standardize(x))
print(f"7. standardized in {ms:.1f} ms (the column-major array Polars returned)")
xc = np.ascontiguousarray(x)
ms, zc = best_ms(5, lambda: standardize(xc))
print(
    f"   row-major copy: standardized in {ms:.1f} ms, max difference {abs(zc - z).max():.0e}"
)
n = len(z)
ms, corr = best_ms(5, lambda: z.T @ z / n)
print(f"8. correlation matrix in {ms:.1f} ms:\n{np.round(corr, 4)}")
madrid = x[df["city"].to_numpy() == "Madrid"]
print(f"9. Madrid: {len(madrid)} rides, mean fare {madrid[:, 2].mean():.4f}")
```

Output (with `OPENBLAS_NUM_THREADS=1`, so both sides use one core):

```text
6. (1000000, 3) array, C-contiguous: False
   mean [ 3.2553 13.7635  6.4467]
   std  [2.1451 6.9107 2.231 ]
7. standardized in 12.9 ms (the column-major array Polars returned)
   row-major copy: standardized in 62.4 ms, max difference 2e-11
8. correlation matrix in 5.7 ms:
[[1.     0.9306 0.9435]
 [0.9306 1.     0.8779]
 [0.9435 0.8779 1.    ]]
9. Madrid: 349767 rides, mean fare 7.0808
```

**Reading it.** The 2 by 3 array is stored row by row, so stepping along a row moves 1 element and stepping down a column moves 3: strides `[3, 1]` (NumPy would report 24 and 8 bytes). The transpose is a view on the same buffer with the strides swapped, which is why it is no longer in *standard layout*, ndarray's name for C order. Slices are views too, and `slice_mut` wrote zeros through one into `b`. The printer shows `1` for `1.0`; the values are floats. Broadcasting follows NumPy's rule, matching shapes from the last axis and stretching axes of length 1: a row of 3 was added to every row and a column of 2 to every column. Where shapes cannot match, `broadcast` returned `None` and the reshape returned an error rather than guessing; adding the two arrays with `+` would have panicked with the same message.

The number of axes, unlike their lengths, is checked before the program runs. Passing a 3-D array to a function that takes `&ArrayRef2<f64>`, in `errors/e1_wrong_ndim.rs`:

```rust
use ndarray::{Array3, ArrayRef2};

fn overall_mean(x: &ArrayRef2<f64>) -> f64 {
    x.mean().unwrap()
}

fn main() {
    let cube = Array3::<f64>::zeros((2, 3, 4));
    println!("{}", overall_mean(&cube));
}
```

```text
error[E0308]: mismatched types
 --> errors/e1_wrong_ndim.rs:9:33
  |
9 |     println!("{}", overall_mean(&cube));
  |                    ------------ ^^^^^ expected `&ArrayRef<f64, Dim<[usize; 2]>>`, found `&ArrayBase<_, Dim<[usize; 3]>, f64>`
  |                    |
  |                    arguments to this function are incorrect
  |
  = note: expected reference `&ArrayRef<f64, Dim<[usize; 2]>>`
             found reference `&ArrayBase<OwnedRepr<f64>, Dim<[usize; 3]>, f64>`
```

(The script `errors/check.sh` compiles each file in `errors/` against the package's dependencies.) One more detail of the types shows in `standardize`: in ndarray 0.17.2, arithmetic between a `&ArrayRef2` and a borrowed owned array, `x - &mean`, does not compile, because the operators are defined for a `&ArrayRef` with either another `&ArrayRef` or an array passed by value. Passing `mean` and `std` by value, as the listing does, is the simple fix; they are not needed afterwards.

On the rides, the means and standard deviations agree with NumPy to the four decimals printed, and so do the correlations. Distance and fare are correlated at 0.94 because fares were generated as a linear function of distance. Speed depends on memory layout more than on the language. Over four runs, standardizing the row-major matrix took 21.8 to 32.5 ms and a column-major copy 17.8 to 22.3 ms in Rust. Polars hands NumPy a column-major array, on which NumPy took 12.9 to 20.8 ms; on a row-major copy it took 62.4 to 72.6 ms, three to five times longer. Reducing along axis 0 visits a column, and in a column-major matrix each column is one contiguous run of a million numbers, which suits NumPy's vectorized C loops; in a row-major matrix with three columns the inner loop is three elements long. ndarray's generic Rust loops depend less on the layout, and on the best layout for each NumPy was faster in three of the four runs. The correlation matrix, a matrix product, took 7.5 to 11.6 ms with ndarray and 5.7 to 5.9 ms with NumPy's OpenBLAS.

The two layouts gave answers that differ by 8e-14 in Rust and 2e-11 in NumPy. The arithmetic is the same; only the order of the additions differs. NumPy sums in a more accurate pairwise order, which its documentation says it uses *"when the summation is along the fast axis in memory"*, so the row-major copy was summed the less accurate way. The third layer measures how much the order of additions matters. Finally, `select` copied the 349,767 Madrid rows, as NumPy's boolean indexing does, and their mean fare, 7.0808 euros, is the one chapter [2.7](07-rust-from-zero.md) found.

## [L3] Linear algebra with nalgebra

ndarray does arrays of any number of axes; nalgebra does vectors and matrices, with the decompositions of Part I: Cholesky, QR, the SVD, eigenvalues. Its distinctive feature is that a matrix's size can be part of its type. `Matrix3<f64>` is always 3 by 3: its nine numbers live inline, on the stack, and the compiler checks the sizes of every product. `DMatrix<f64>` has sizes chosen at run time and keeps its numbers on the heap, like a `Vec`. Both are stored column by column (column-major), the convention of Fortran and LAPACK, where ndarray and NumPy default to row by row.

The ride data was generated from a table of tariffs, `cities.csv`: each city has a base fare and a price per kilometre, and each fare is base + per\_km × distance plus noise. Least squares should recover the table. The program `src/bin/linalg.rs` does it three ways. First, as five separate problems with two unknowns each: one pass over the rides accumulates each city's 2 by 2 matrix XᵀX and vector Xᵀy (the normal equations of Part I), and a Cholesky factorization solves each. Second, as one model with ten columns, a 0/1 indicator per city and distance times that indicator, solved by the normal equations, by QR and by the SVD. Third, it compares fixed and dynamic sizes on a small product, and shows where each kind catches a size mismatch.

```rust
//! Chapter 2.8, layer 2: linear algebra with nalgebra. Recovering the tariffs from the rides.

use ch2_8::{best_ms, data};
use nalgebra::{DMatrix, DVector, Matrix2, Matrix3, Vector2, Vector3};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let rides = data::load(data::RIDES)?;
    let tariffs = data::tariffs(data::CITIES_CSV)?;
    let k = rides.cities.len();

    // 1. One small least-squares problem per city: fare = base + per_km * distance.
    //    Accumulate the 2x2 normal equations (X^T X) b = X^T y in one pass, on the stack.
    let (one_pass_ms, fits) = best_ms(5, || {
        let mut xtx = vec![Matrix2::<f64>::zeros(); k];
        let mut xty = vec![Vector2::<f64>::zeros(); k];
        for (row, &c) in rides.x.rows().into_iter().zip(&rides.city) {
            let v = Vector2::new(1.0, row[0]);
            xtx[c] += v * v.transpose();
            xty[c] += v * row[2];
        }
        xtx.iter()
            .zip(&xty)
            .map(|(a, b)| a.cholesky().expect("positive definite").solve(b))
            .collect::<Vec<_>>()
    });
    println!("1. per-city fits from 2x2 normal equations, in {one_pass_ms:.1} ms");
    println!("   city       base  (true)  per km (true)");
    for (name, base, per_km) in &tariffs {
        let c = rides
            .cities
            .iter()
            .position(|x| x == name)
            .expect("city in rides");
        let b = fits[c];
        println!(
            "   {name:<9} {:.3} ({base:.2})   {:.4} ({per_km:.2})",
            b[0], b[1]
        );
    }

    // 2. All cities in one model: 2k columns (a 0/1 indicator per city, and distance
    //    times that indicator). A 1,000,000 x 10 dynamic matrix, stored column by column.
    let n = rides.x.nrows();
    let (build_ms, xd) = best_ms(1, || {
        DMatrix::from_fn(n, 2 * k, |i, j| {
            let on = rides.city[i] == j % k;
            match (on, j < k) {
                (false, _) => 0.0,
                (true, true) => 1.0,
                (true, false) => rides.x[[i, 0]],
            }
        })
    });
    let y = DVector::from_iterator(n, rides.x.column(2).iter().copied());
    println!(
        "2. design matrix {} x {} built in {build_ms:.0} ms",
        xd.nrows(),
        xd.ncols()
    );

    let (normal_ms, b_normal) = best_ms(3, || {
        let xtx = xd.tr_mul(&xd); // X^T X without forming X^T
        xtx.cholesky()
            .expect("positive definite")
            .solve(&xd.tr_mul(&y))
    });
    let (qr_ms, b_qr) = best_ms(3, || {
        let qr = xd.clone().qr();
        let qty = qr.q().tr_mul(&y);
        qr.r().solve_upper_triangular(&qty).expect("full rank")
    });
    let (svd_ms, (b_svd, sv)) = best_ms(1, || {
        let svd = xd.clone().svd(true, true);
        let b = svd.solve(&y, 1e-12).expect("solvable");
        (b, svd.singular_values)
    });
    println!("   normal equations + Cholesky: {normal_ms:.0} ms");
    println!("   QR (Householder):            {qr_ms:.0} ms");
    println!("   SVD:                         {svd_ms:.0} ms");
    println!(
        "   largest gap between solutions: normal vs QR {:.1e}, QR vs SVD {:.1e}",
        (&b_normal - &b_qr).amax(),
        (&b_qr - &b_svd).amax()
    );
    let base_madrid = rides.cities.iter().position(|x| x == "Madrid").unwrap();
    println!(
        "   Madrid from the joint model: base {:.3}, per km {:.4} (same as the per-city fit: {})",
        b_qr[base_madrid],
        b_qr[k + base_madrid],
        (b_qr[base_madrid] - fits[base_madrid][0]).abs() < 1e-9
    );
    let cond = sv.max() / sv.min();
    println!(
        "   condition number of X: {cond:.1}, of X^T X: {:.1}",
        cond * cond
    );

    // 3. Static sizes (known at compile time, on the stack) against dynamic ones (heap).
    let m3 = Matrix3::<f64>::new(0.9, 0.1, 0.0, 0.0, 0.8, 0.2, 0.1, 0.0, 0.9);
    let md = DMatrix::from_row_slice(3, 3, m3.transpose().as_slice());
    let (static_ms, s) = best_ms(5, || {
        let mut v = Vector3::new(1.0, 2.0, 3.0);
        for _ in 0..1_000_000 {
            v = m3 * v;
        }
        v.sum()
    });
    let (dynamic_ms, d) = best_ms(5, || {
        let mut v = DVector::from_vec(vec![1.0, 2.0, 3.0]);
        for _ in 0..1_000_000 {
            v = &md * &v; // allocates a new vector on the heap every time
        }
        v.sum()
    });
    println!(
        "3. a million 3x3 products: Matrix3 {static_ms:.1} ms, DMatrix {dynamic_ms:.1} ms, same result: {}",
        (s - d).abs() < 1e-12
    );

    // 4. Memory order: nalgebra stores matrices column by column.
    let m = DMatrix::from_vec(2, 3, vec![1.0, 2.0, 3.0, 4.0, 5.0, 6.0]);
    let r = DMatrix::from_row_slice(2, 3, &[1.0, 2.0, 3.0, 4.0, 5.0, 6.0]);
    println!(
        "4. from_vec fills columns: first row {:?}",
        m.row(0).iter().collect::<Vec<_>>()
    );
    println!(
        "   from_row_slice fills rows: first row {:?}",
        r.row(0).iter().collect::<Vec<_>>()
    );

    let result = std::panic::catch_unwind(|| &md * DVector::from_vec(vec![1.0, 2.0]));
    println!(
        "5. 3x3 DMatrix times a 2-vector panicked at run time: {}",
        result.is_err()
    );
    Ok(())
}
```

Output of `RUST_BACKTRACE=0 cargo run --release --bin linalg` (run 4 of 4; the panic message goes to the error stream):

```text
1. per-city fits from 2x2 normal equations, in 1.9 ms
   city       base  (true)  per km (true)
   Lisbon    3.250 (3.25)   0.9499 (0.95)
   Porto     3.002 (3.00)   0.8992 (0.90)
   Madrid    3.500 (3.50)   1.1006 (1.10)
   Seville   2.895 (2.90)   0.8509 (0.85)
   Valencia  3.103 (3.10)   0.9196 (0.92)
2. design matrix 1000000 x 10 built in 76 ms
   normal equations + Cholesky: 83 ms
   QR (Householder):            286 ms
   SVD:                         557 ms
   largest gap between solutions: normal vs QR 6.4e-12, QR vs SVD 5.3e-12
   Madrid from the joint model: base 3.500, per km 1.1006 (same as the per-city fit: true)
   condition number of X: 13.8, of X^T X: 190.6
3. a million 3x3 products: Matrix3 3.2 ms, DMatrix 16.1 ms, same result: true
4. from_vec fills columns: first row [1.0, 3.0, 5.0]
   from_row_slice fills rows: first row [1.0, 2.0, 3.0]

thread 'main' (8316) panicked at /root/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/nalgebra-0.35.0/src/base/blas_uninit.rs:147:9:
Gemv: dimensions mismatch.
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
5. 3x3 DMatrix times a 2-vector panicked at run time: true
```

The same joint model in NumPy, `ch2_8_linalg_numpy.py`:

```python
"""Chapter 2.8, layer 2: the NumPy version of the joint tariff model in src/bin/linalg.rs."""

import time

import numpy as np
import polars as pl

df = pl.read_csv("data/rides.csv", columns=["city", "distance_km", "fare_eur"])
# The cities in the order they first appear in the file, as in the Rust program.
cities = ["Madrid", "Porto", "Seville", "Lisbon", "Valencia"]
city = df["city"].to_numpy()
d = df["distance_km"].to_numpy()
y = df["fare_eur"].to_numpy()
onehot = np.stack([(city == c).astype(float) for c in cities], axis=1)
x = np.hstack([onehot, onehot * d[:, None]])
print(f"2. design matrix {x.shape}")

for name, solve in [
    ("normal equations", lambda: np.linalg.solve(x.T @ x, x.T @ y)),
    ("lstsq (SVD)", lambda: np.linalg.lstsq(x, y, rcond=None)[0]),
]:
    best = float("inf")
    for _ in range(3):
        t = time.perf_counter()
        b = solve()
        best = min(best, time.perf_counter() - t)
    print(
        f"   {name:<17} {best * 1e3:4.0f} ms  Madrid base {b[0]:.3f}, per km {b[5]:.4f}"
    )
s = np.linalg.svd(x, compute_uv=False)
print(f"   condition number of X: {s.max() / s.min():.1f}")
```

Output (one OpenBLAS thread):

```text
2. design matrix (1000000, 10)
   normal equations    25 ms  Madrid base 3.500, per km 1.1006
   lstsq (SVD)        186 ms  Madrid base 3.500, per km 1.1006
   condition number of X: 13.8
```

Finally, `errors/e2_static_dims.rs` multiplies a 2 by 2 matrix by a vector of 3:

```rust
use nalgebra::{Matrix2, Vector3};

fn main() {
    let m = Matrix2::<f64>::identity();
    let v = Vector3::new(1.0, 2.0, 3.0);
    println!("{}", m * v);
}
```

```text
error[E0277]: the trait bound `ShapeConstraint: DimEq<nalgebra::Const<2>, nalgebra::Const<3>>` is not satisfied
  --> errors/e2_static_dims.rs:6:22
   |
 6 |     println!("{}", m * v);
   |                      ^ the trait `DimEq<nalgebra::Const<2>, nalgebra::Const<3>>` is not implemented for `ShapeConstraint`
```

(The compiler goes on to list the `DimEq` implementations that do exist; the full message is in `errors.out`.)

**Reading it.** Every fit recovered the tariff table, to within 0.01 euros of base fare and 0.001 euros per kilometre. The one-pass per-city fit is the fastest way here: the 2 by 2 matrices and 2-vectors are `Copy` values on the stack, updating them costs a few multiplications per ride, and it took 1.7 to 2.3 ms over four runs for the million rides. Solving five 2 by 2 systems at the end costs nothing measurable.

The joint ten-column model gives exactly the same coefficients, because its columns for different cities never overlap: XᵀX is block diagonal, one 2 by 2 block per city. Over four runs, the normal equations took 60 to 107 ms, QR 277 to 334 ms and the SVD 402 to 557 ms, and the three solutions agree to 6e-12. Part I's warning about the normal equations is that forming XᵀX squares the condition number. Here that turns 13.8 into 190.6, which costs about two of the sixteen digits a double holds, so the fast method is safe. With a condition number of 10⁸, squaring would leave no correct digits, and QR or the SVD would be the choice. NumPy's OpenBLAS, on one thread, did the same work in 24 to 30 ms (normal equations) and 179 to 263 ms (SVD). nalgebra's decompositions are written in Rust; for LAPACK-level speed the `nalgebra-lapack` crate calls an installed LAPACK instead. Building the 80 MB design matrix took 72 to 83 ms, about as long as solving with the normal equations.

Fixed sizes pay off on small matrices. A million 3 by 3 matrix-vector products took 3.2 to 3.8 ms with `Matrix3` and 16.1 to 19.4 ms with `DMatrix`, which allocates every result on the heap and loops over sizes it does not know. The same distinction decides when a size mismatch is caught: for fixed sizes, the compiler refused `m * v` (the error names the two sizes, `Const<2>` and `Const<3>`); for dynamic sizes the product panicked while running with *dimensions mismatch*. Finally, `from_vec` reads its numbers column by column, so the first row of the 2 by 3 matrix is 1, 3, 5. `from_row_slice` is the constructor to use with row-major data from ndarray or a file, and it is how the per-layer programs convert between the two crates.

## [L3] Iterators and floating-point accuracy

Chapter [2.7](07-rust-from-zero.md) showed that iterator chains such as `map(...).sum()` compile to plain loops. Numerical code adds a question the compiler will not answer for you: in what order are the numbers combined? Floating-point addition is not associative, (a + b) + c can differ from a + (b + c), so a different order gives a different answer. Rust never reorders floating-point arithmetic on its own (there is no equivalent of C's `-ffast-math`), so a sum is computed in exactly the order the code states. That makes results reproducible, and it makes the choice of order, and its accuracy, the programmer's job. Four classic cases:

- **Summing many numbers.** A running sum adds each number to a total that keeps growing, and every addition rounds to the precision of the total. *Pairwise* summation adds the two halves of the data separately and then adds the results, so each number passes through only about log₂ n additions. *Kahan* (compensated) summation keeps a second variable with the rounding error of the last addition and feeds it back into the next one.
- **Variance.** The one-pass shortcut E\[x²\] − E\[x\]² subtracts two large, nearly equal numbers, which cancels most of their correct digits. Welford's method (1962) updates the mean and the sum of squared deviations from it, one value at a time.
- **log-sum-exp.** log(Σ exp xᵢ) appears in every softmax and every log-likelihood. exp(1000) overflows a double, so the stable form subtracts the largest xᵢ first.
- **Rolling sums.** A mean over a sliding window can re-add the whole window at each step, or keep a running sum: add the value entering the window, subtract the one leaving.

The three sums are in the library, `src/kernels.rs`:

```rust
/// One running sum, added to in order. This is what `iter().sum()` does.
pub fn sum_naive(x: &[f32]) -> f32 {
    x.iter().sum()
}

/// Pairwise summation: split in half, sum each half, add. The error grows like log n, not n.
pub fn sum_pairwise(x: &[f32]) -> f32 {
    if x.len() <= 128 {
        return x.iter().sum();
    }
    let (left, right) = x.split_at(x.len() / 2);
    sum_pairwise(left) + sum_pairwise(right)
}

/// Kahan summation: carry the rounding error of each addition into the next one.
pub fn sum_kahan(x: &[f32]) -> f32 {
    let mut sum = 0.0f32;
    let mut lost = 0.0f32; // what rounding threw away so far
    for &v in x {
        let y = v - lost;
        let t = sum + y;
        lost = (t - sum) - y;
        sum = t;
    }
    sum
}
```

The program `src/bin/accuracy.rs` tests them, along with the other three cases on the ride fares:

```rust
//! Chapter 2.8, layer 3: numerical kernels written with iterators, and how accurate they are.

use ch2_8::kernels::{sum_kahan, sum_naive, sum_pairwise};
use ch2_8::{best_ms, data};

/// One pass over the data with `fold`: Welford's running mean and sum of squared deviations.
fn welford(x: impl Iterator<Item = f64>) -> (f64, f64) {
    let (n, mean, m2) = x.fold((0.0, 0.0, 0.0), |(n, mean, m2), v| {
        let n = n + 1.0;
        let d = v - mean;
        let mean = mean + d / n;
        (n, mean, m2 + d * (v - mean))
    });
    (mean, m2 / n)
}

/// The textbook shortcut var = E[x^2] - E[x]^2, also one pass, and fragile.
fn shortcut(x: impl Iterator<Item = f64>) -> f64 {
    let (n, s, s2) = x.fold((0.0, 0.0, 0.0), |(n, s, s2), v| {
        (n + 1.0, s + v, s2 + v * v)
    });
    s2 / n - (s / n) * (s / n)
}

fn logsumexp_naive(x: &[f64]) -> f64 {
    x.iter().map(|v| v.exp()).sum::<f64>().ln()
}

/// Subtract the largest value first, so the biggest exponential is exp(0) = 1.
fn logsumexp(x: &[f64]) -> f64 {
    let m = x.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    m + x.iter().map(|v| (v - m).exp()).sum::<f64>().ln()
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // 1. Ten million copies of 0.1 in f32. The exact sum of the stored value is known.
    let x = vec![0.1f32; 10_000_000];
    let exact = 0.1f32 as f64 * 1e7;
    println!("1. sum of 10,000,000 x 0.1f32; exact {exact:.4}");
    let (t, s) = best_ms(5, || sum_naive(&x));
    println!(
        "   naive running sum   {s:>14.4}  error {:>9.2e}  {t:5.1} ms",
        s as f64 - exact
    );
    let (t, s) = best_ms(5, || sum_pairwise(&x));
    println!(
        "   pairwise            {s:>14.4}  error {:>9.2e}  {t:5.1} ms",
        s as f64 - exact
    );
    let (t, s) = best_ms(5, || sum_kahan(&x));
    println!(
        "   Kahan               {s:>14.4}  error {:>9.2e}  {t:5.1} ms",
        s as f64 - exact
    );
    let (t, s) = best_ms(5, || x.iter().map(|&v| v as f64).sum::<f64>());
    println!(
        "   f64 running sum     {s:>14.4}  error {:>9.2e}  {t:5.1} ms",
        s - exact
    );

    // 2. Variance of the fares, then of the same fares shifted by a large constant.
    //    Shifting changes the mean but must not change the variance.
    let rides = data::load(data::RIDES)?;
    let fares = rides.x.column(2);
    for shift in [0.0, 1e6, 1e9] {
        let (_, var_w) = welford(fares.iter().map(|f| f + shift));
        let var_s = shortcut(fares.iter().map(|f| f + shift));
        println!("2. shift {shift:>8.0e}: Welford variance {var_w:.6}, E[x^2]-E[x]^2 {var_s:.6}");
    }

    // 3. log(sum(exp(x))) for large x, as in a softmax over large scores.
    let scores = [1000.0, 1001.0, 1002.0];
    println!(
        "3. logsumexp {scores:?}: naive {}, stable {:.4}",
        logsumexp_naive(&scores),
        logsumexp(&scores)
    );
    let lse = logsumexp(&scores);
    let softmax: Vec<f64> = scores.iter().map(|s| (s - lse).exp()).collect();
    println!(
        "   softmax {softmax:.4?}, sums to {:.4}",
        softmax.iter().sum::<f64>()
    );

    // 4. A rolling mean over 1,000 rides: re-summing each window, or a running sum.
    let f: Vec<f64> = fares.iter().copied().collect();
    let w = 1000;
    let (t_win, by_window) = best_ms(3, || {
        f.windows(w)
            .map(|win| win.iter().sum::<f64>() / w as f64)
            .collect::<Vec<_>>()
    });
    let (t_run, running) = best_ms(3, || {
        let mut out = Vec::with_capacity(f.len() - w + 1);
        let mut s: f64 = f[..w].iter().sum();
        out.push(s / w as f64);
        for (new, old) in f[w..].iter().zip(&f) {
            s += new - old; // add the ride entering the window, drop the one leaving
            out.push(s / w as f64);
        }
        out
    });
    let drift = by_window
        .iter()
        .zip(&running)
        .fold(0.0f64, |m, (a, b)| m.max((a - b).abs()));
    println!(
        "4. rolling mean, window {w}: windows() {t_win:.0} ms, running sum {t_run:.1} ms, largest difference {drift:.1e}"
    );
    Ok(())
}
```

Output of `cargo run --release --bin accuracy` (run 4 of 4):

```text
1. sum of 10,000,000 x 0.1f32; exact 1000000.0149
   naive running sum     1087937.0000  error    8.79e4    9.1 ms
   pairwise               999999.3750  error  -6.40e-1    5.6 ms
   Kahan                 1000000.0000  error  -1.49e-2   25.0 ms
   f64 running sum       1000000.0149  error    0.00e0   17.2 ms
2. shift      0e0: Welford variance 4.977475, E[x^2]-E[x]^2 4.977475
2. shift      1e6: Welford variance 4.977475, E[x^2]-E[x]^2 4.444580
2. shift      1e9: Welford variance 4.977475, E[x^2]-E[x]^2 -111616.000000
3. logsumexp [1000.0, 1001.0, 1002.0]: naive inf, stable 1002.4076
   softmax [0.0900, 0.2447, 0.6652], sums to 1.0000
4. rolling mean, window 1000: windows() 478 ms, running sum 2.7 ms, largest difference 3.5e-13
```

NumPy's answers to the first two questions, from `ch2_8_sums_numpy.py`:

```python
"""Chapter 2.8, layer 3: NumPy's answers to the same sums as src/bin/accuracy.rs."""

import math

import numpy as np
import polars as pl

x = np.full(10_000_000, 0.1, dtype=np.float32)
exact = float(np.float32(0.1)) * 1e7
s = float(x.sum())
print(f"1. np.sum, float32:  {s:.4f}  error {s - exact:.2e}")
s = math.fsum(x.tolist())
print(f"   math.fsum:        {s:.4f}  error {s - exact:.2e}")
fares = pl.read_csv("data/rides.csv", columns=["fare_eur"])["fare_eur"].to_numpy()
for shift in [0.0, 1e6, 1e9]:
    print(f"2. shift {shift:.0e}: np.var {np.var(fares + shift):.6f}")
```

```text
1. np.sum, float32:  1000000.1250  error 1.10e-01
   math.fsum:        1000000.0149  error 0.00e+00
2. shift 0e+00: np.var 4.977475
2. shift 1e+06: np.var 4.977475
2. shift 1e+09: np.var 4.977475
```

**Reading it.** The naive f32 sum is wrong by 87,937, almost 9 percent, and the reason is visible in the number. An f32 holds 24 significant bits, so between 524,288 and 1,048,576 neighbouring f32 values are 0.0625 apart. Once the total passes 524,288, adding 0.1 must land on a multiple of 0.0625, and the nearest one is 0.125 more than before: every addition then adds a quarter too much. Pairwise summation was off by 0.64, and NumPy's sum, which is pairwise in blocks, by 0.11. Kahan's result is 1,000,000 exactly, the f32 nearest the true sum, as good as an f32 answer can be. Accumulating in f64 gave the exact answer here, because each partial sum needs at most 48 significant bits and a double has 53; on general data it would be very accurate but not exact. `math.fsum`, which tracks the lost digits exactly, agrees.

Accuracy and speed do not trade off the way one might guess. Over four runs, the naive sum took 6.5 to 11.3 ms, pairwise 3.2 to 8.3 ms and Kahan 25.0 to 30.1 ms. A running sum is one long chain: each addition must wait for the previous result, so the loop runs at the speed of one addition at a time. Pairwise summation splits the work into independent chains of 128 numbers, which the processor can overlap, so it was both faster and more accurate. Kahan's four dependent operations per number make its chain four times longer. The SIMD layer turns this observation into a factor of ten.

Shifting every fare by a constant must leave the variance unchanged. Welford's method gave 4.977475 at every shift, as did NumPy, which computes the mean first and then the squared deviations from it. The shortcut formula was already 11 percent off at a shift of a million and gave a negative variance at a billion. With a shift of 10⁹, x² is about 10¹⁸ and a double resolves it only to the nearest 128 or so, so the difference of two such numbers carries no correct digits. Real data is not centred, timestamps for example, which is why numerical libraries use a two-pass or Welford-style method.

The naive log-sum-exp returned infinity, because exp(1000) is beyond the largest double, about 1.8 × 10³⁰⁸. Subtracting the maximum gives 1002.4076, and the softmax computed from it sums to 1. The rolling mean shows the other side of order: re-summing every window of 1,000 took 463 to 480 ms, and the running sum 2.6 to 2.9 ms, more than 150 times faster. The running sum does accumulate rounding error as values enter and leave, but after a million steps the two methods differed by only 3.5e-13. For windows over very long series, recomputing the sum exactly every few thousand steps keeps that drift bounded.

## [L4] Data parallelism with rayon

Chapter [2.7](07-rust-from-zero.md) split work between threads by hand with `thread::scope`. The rayon crate does the splitting for you: change `iter()` to `par_iter()` and the work is shared out among a pool of threads, one per core by default. Underneath is a single operation, `rayon::join(a, b)`, which runs two closures, possibly at the same time. A parallel iterator splits its data in half, `join`s the two halves, and keeps splitting while there are idle threads. An idle thread *steals* half of another thread's remaining work, which keeps every core busy even when some pieces take longer than others.

The borrow checker is what makes this safe. The closure given to a parallel iterator may run on several threads at once, so it must be `Fn` (it may not mutate what it captures) and `Sync` (it may be shared between threads). Adding to a captured total, in `errors/e3_parallel_mutation.rs`, is a data race, and it does not compile:

```rust
use rayon::prelude::*;

fn main() {
    let v = vec![1.0f64; 1000];
    let mut total = 0.0;
    v.par_iter().for_each(|x| total += x);
    println!("{total}");
}
```

```text
error[E0596]: cannot borrow `total` as mutable, as it is a captured variable in a `Fn` closure
 --> errors/e3_parallel_mutation.rs:6:31
  |
5 |     let mut total = 0.0;
  |         --------- `total` declared here, outside the closure
6 |     v.par_iter().for_each(|x| total += x);
  |                  -------------^^^^^------
  |                  |        |   |
  |                  |        |   cannot borrow as mutable
  |                  |        in this closure
  |                  expects `Fn` instead of `FnMut`
```

The fix is to let each thread keep its own total and combine the totals at the end. `sum()` does that for one number. For anything else there is `fold`, which gives each piece of work its own accumulator, and `reduce`, which combines two accumulators into one. The k-means step below is written that way.

The program `src/bin/parallel.rs` times five workloads with one thread and with two. The test machine has only two cores, so two is the most to expect. `ThreadPoolBuilder` makes a pool with a chosen number of threads, and `install` runs code inside it; without it, rayon uses a global pool sized to the machine, which the `RAYON_NUM_THREADS` environment variable can override.

```rust
//! Chapter 2.8, layer 4: data parallelism with rayon, on two cores.

use ch2_8::rng::SplitMix64;
use ch2_8::{best_ms, data};
use ndarray::{Array1, Zip};
use rayon::ThreadPoolBuilder;
use rayon::prelude::*;

/// Times `f` inside a rayon pool with exactly `threads` worker threads.
fn in_pool<T: Send>(threads: usize, reps: usize, f: impl Fn() -> T + Sync) -> (f64, T) {
    let pool = ThreadPoolBuilder::new()
        .num_threads(threads)
        .build()
        .expect("thread pool");
    pool.install(|| best_ms(reps, &f))
}

/// One k-means step: assign each point to its nearest centre, then move each centre to the
/// mean of its points. Each thread folds its share of the points into its own partial sums;
/// `reduce` adds the partial sums of different threads together.
fn kmeans_step(pts: &[[f64; 2]], centres: &[[f64; 2]]) -> (Vec<[f64; 2]>, f64) {
    let k = centres.len();
    let zero = || (vec![[0.0f64; 3]; k], 0.0f64); // per centre: sum x, sum y, count; inertia
    let (sums, inertia) = pts
        .par_iter()
        .fold(zero, |(mut s, mut inertia), p| {
            let (best, d2) = centres
                .iter()
                .map(|c| (p[0] - c[0]).powi(2) + (p[1] - c[1]).powi(2))
                .enumerate()
                .fold(
                    (0, f64::INFINITY),
                    |b, (j, d)| if d < b.1 { (j, d) } else { b },
                );
            s[best][0] += p[0];
            s[best][1] += p[1];
            s[best][2] += 1.0;
            inertia += d2;
            (s, inertia)
        })
        .reduce(zero, |(mut a, ia), (b, ib)| {
            for (x, y) in a.iter_mut().zip(&b) {
                x[0] += y[0];
                x[1] += y[1];
                x[2] += y[2];
            }
            (a, ia + ib)
        });
    let moved = sums.iter().map(|s| [s[0] / s[2], s[1] / s[2]]).collect();
    (moved, inertia)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    println!(
        "1. rayon sees {} threads by default",
        rayon::current_num_threads()
    );
    let mut rng = SplitMix64::new(7);

    // 2. Memory-bound: sum of squares of 2^25 doubles (268 MB), a few operations per element.
    let big = rng.vec_f64(1 << 25);
    let (t_seq, s_seq) = best_ms(5, || big.iter().map(|v| v * v).sum::<f64>());
    let (t1, _) = in_pool(1, 5, || big.par_iter().map(|v| v * v).sum::<f64>());
    let (t2, s_par) = in_pool(2, 5, || big.par_iter().map(|v| v * v).sum::<f64>());
    println!(
        "2. sum of squares, 2^25 values: iter {t_seq:.1} ms, par_iter 1 thread {t1:.1} ms, 2 threads {t2:.1} ms"
    );
    println!("   sequential {s_seq:.6}, parallel {s_par:.6}");

    // 3. Compute-bound: sin then exp of every element of a 10-million-element ndarray.
    let x = Array1::from_vec(rng.vec_f64(10_000_000));
    let mut out = Array1::<f64>::zeros(x.len());
    let (t_seq, _) = best_ms(3, || {
        Zip::from(&mut out)
            .and(&x)
            .for_each(|o, &v| *o = v.sin().exp());
    });
    let mut out2 = Array1::<f64>::zeros(x.len());
    let pool = ThreadPoolBuilder::new().num_threads(2).build()?;
    let (t2, _) = pool.install(|| {
        best_ms(3, || {
            Zip::from(&mut out2)
                .and(&x)
                .par_for_each(|o, &v| *o = v.sin().exp())
        })
    });
    println!(
        "3. exp(sin(x)), 10^7 values: Zip::for_each {t_seq:.1} ms, par_for_each 2 threads {t2:.1} ms, same: {}",
        out == out2
    );

    // 4. Sorting 10^7 doubles.
    let v = rng.vec_f64(10_000_000);
    let (t_seq, _) = best_ms(3, || {
        let mut w = v.clone();
        w.sort_unstable_by(f64::total_cmp);
        w
    });
    let (t2, _) = in_pool(2, 3, || {
        let mut w = v.clone();
        w.par_sort_unstable_by(f64::total_cmp);
        w
    });
    println!(
        "4. sort 10^7 values: sort_unstable {t_seq:.0} ms, par_sort_unstable 2 threads {t2:.0} ms"
    );

    // 5. k-means on the rides: standardized distance and duration, k = 6, 10 steps.
    let rides = data::load(data::RIDES)?;
    let cols = [rides.x.column(0), rides.x.column(1)];
    let (mu, sd): (Vec<f64>, Vec<f64>) =
        cols.iter().map(|c| (c.mean().unwrap(), c.std(0.0))).unzip();
    let pts: Vec<[f64; 2]> = (0..rides.x.nrows())
        .map(|i| [(cols[0][i] - mu[0]) / sd[0], (cols[1][i] - mu[1]) / sd[1]])
        .collect();
    let k = 6;
    let start: Vec<[f64; 2]> = (0..k).map(|j| pts[j * 1000]).collect();
    let run = |threads: usize| {
        in_pool(threads, 3, || {
            let mut c = start.clone();
            let mut inertia = 0.0;
            for _ in 0..10 {
                (c, inertia) = kmeans_step(&pts, &c);
            }
            (c, inertia)
        })
    };
    let (t1, (c1, i1)) = run(1);
    let (t2, (c2, i2)) = run(2);
    println!(
        "5. k-means, 10^6 points, k = {k}, 10 steps: 1 thread {t1:.0} ms, 2 threads {t2:.0} ms"
    );
    println!("   inertia 1 thread {i1:.6}, 2 threads {i2:.6}");
    let mut centres: Vec<(f64, f64)> = c2
        .iter()
        .map(|c| (c[0] * sd[0] + mu[0], c[1] * sd[1] + mu[1]))
        .collect();
    centres.sort_by(|a, b| a.0.total_cmp(&b.0));
    let shown: Vec<String> = centres
        .iter()
        .map(|(d, t)| format!("{d:.1} km/{t:.1} min"))
        .collect();
    println!("   centres: {}", shown.join(", "));
    let same = c1.iter().zip(&c2).all(|(a, b)| a == b);
    println!("   centres bit-identical across thread counts: {same}");

    // 6. Reproducibility: a parallel float sum depends on how the work was split.
    let v32 = rng.vec_f32(10_000_000);
    let seq: f32 = v32.iter().sum();
    let mut seen = Vec::new();
    for threads in [1, 2] {
        for _ in 0..3 {
            let (_, s) = in_pool(threads, 1, || v32.par_iter().sum::<f32>());
            seen.push(format!("{threads}t {s:.4}"));
        }
    }
    let exact: f64 = v32.iter().map(|&v| v as f64).sum();
    println!("6. f32 sum of 10^7 values: f64 reference {exact:.4}, sequential {seq:.4}");
    println!("   par_iter: {}", seen.join(", "));
    let fixed = |threads| {
        in_pool(threads, 1, || {
            let parts: Vec<f32> = v32.par_chunks(1 << 16).map(|c| c.iter().sum()).collect();
            parts.iter().sum::<f32>()
        })
        .1
    };
    println!(
        "   fixed 65,536-value chunks: 1 thread {:.4}, 2 threads {:.4}",
        fixed(1),
        fixed(2)
    );
    Ok(())
}
```

Output of `cargo run --release --bin parallel` (run 4 of 4):

```text
1. rayon sees 2 threads by default
2. sum of squares, 2^25 values: iter 50.2 ms, par_iter 1 thread 47.6 ms, 2 threads 24.0 ms
   sequential 11186456.190117, parallel 11186456.190116
3. exp(sin(x)), 10^7 values: Zip::for_each 112.1 ms, par_for_each 2 threads 61.7 ms, same: true
4. sort 10^7 values: sort_unstable 343 ms, par_sort_unstable 2 threads 228 ms
5. k-means, 10^6 points, k = 6, 10 steps: 1 thread 61 ms, 2 threads 29 ms
   inertia 1 thread 244358.102807, 2 threads 244358.102807
   centres: 1.5 km/8.1 min, 2.7 km/12.1 min, 4.1 km/18.4 min, 4.7 km/15.4 min, 6.8 km/25.2 min, 11.6 km/40.9 min
   centres bit-identical across thread counts: false
6. f32 sum of 10^7 values: f64 reference 1103.4506, sequential 1103.5166
   par_iter: 1t 1103.4956, 1t 1103.4956, 1t 1103.4956, 2t 1103.4462, 2t 1103.4462, 2t 1103.4462
   fixed 65,536-value chunks: 1 thread 1103.4574, 2 threads 1103.4574
```

**Reading it.** Over four runs, the speed-ups from a second thread were:

| Workload | 1 thread | 2 threads | Speed-up |
| --- | --- | --- | --- |
| Sum of squares, 268 MB | 40.8–47.7 ms | 24.0–24.7 ms | 1.7–2.0× |
| exp(sin(x)), 10⁷ values | 110–118 ms | 59–65 ms | 1.8–1.9× |
| Sort, 10⁷ values | 334–361 ms | 216–228 ms | 1.5–1.6× |
| k-means, 10 steps | 50–61 ms | 26–32 ms | 1.7–2.1× |

The sum of squares reads 268 MB from main memory and does one multiply and one add per 8 bytes, a textbook memory-bound loop, yet a second thread almost halved its time. One core can keep only a limited number of cache misses in flight, so on this machine a single core cannot use all of the memory bandwidth; the memory hierarchy layer measures that limit. A parallel iterator in a one-thread pool cost nothing over the plain iterator. The compute-bound `exp(sin(x))` scaled almost by two, as expected, and `par_for_each` on an ndarray `Zip` gave bit-identical results, since each element is computed independently.

The sort gained less because of Amdahl's law: the part that runs on one core limits the whole (chapter [4.2](../part-04-how-software-works/02-how-a-computer-runs-a-program.md)). Rayon's parallel quicksort partitions the whole slice around a pivot on one thread before it can `join` the two halves, so the first pass over all ten million values runs on one core. k-means ran much faster than when this chapter was first run with Rust 1.97, 50 to 61 ms on one thread instead of 134 to 139, and gained 1.7 to 2.1 times from the second thread. Its work per point is small (six distances), and the fold allocates a fresh accumulator for each piece that rayon splits off; the exercises show a faster way to split this kind of loop. Its six centres are typical ride types, from short hops of 1.5 km to long trips of 11.6 km.

The last lines show what parallelism costs in reproducibility. A float sum depends on the order of additions (the previous layer), and rayon's order depends on how the work was split. With one thread the splits were always the same, so the result was always 1103.4956, though it differed from the sequential 1103.5166 because the parallel iterator still splits the data. With two threads, work stealing makes the splits depend on timing. When this chapter was first run, three runs in one program gave three different sums, and across four program runs the two-thread results ranged from 1103.4324 to 1103.4490; in the four refreshed runs every two-thread sum happened to be 1103.4462. Nothing guarantees either outcome. The k-means inertia agreed to the printed six decimals but the centres were not bit-identical. Summing fixed chunks of 65,536 values in parallel and then adding the chunk sums in order gave the same result, 1103.4574, with any number of threads, because `collect` keeps the chunks in order whichever thread computed them. Use that pattern when results must be reproducible, for tests, for debugging or for audits. Reproducible is not the same as accurate: against the f64 reference, 1103.4506, every order of additions was off, by between 0.004 and 0.07, and the sequential sum was the furthest off.

## [L4] SIMD

A modern core does arithmetic on short vectors: one instruction multiplies or adds several numbers at once. This is SIMD, *single instruction, multiple data*. On x86 processors the vectors live in registers of three widths: 128-bit `xmm` registers (SSE, four f32 values), 256-bit `ymm` (AVX and AVX2, eight) and 512-bit `zmm` (AVX-512, sixteen). A *fused multiply-add* (FMA) instruction computes a × b + c for a whole vector in one step, with one rounding instead of two. NumPy's speed in chapter [2.3](03-numpy-and-vectorization.md) came largely from loops written to use these instructions.

Rust reaches SIMD in three ways, from least to most effort:

- **Autovectorization.** The compiler turns an ordinary loop into vector instructions when it can prove the result is unchanged. A running float sum is the case where it cannot: vectorizing would add the numbers in a different order, which the previous layer showed changes the answer. Writing the reduction with several independent accumulators, as `dot_lanes` below does, states an order the vector unit can follow, and the compiler takes it.
- **Target features.** By default `rustc` compiles for the oldest x86-64 processors, whose only vector instructions are SSE2's 128-bit ones. `-C target-cpu=native` lets it use everything the build machine has, at the price that the binary may crash with an illegal instruction on an older processor. `-C target-cpu=x86-64-v3` (AVX2 and FMA) is a common middle ground for code that has to run on many machines.
- **Intrinsics.** `std::arch` exposes the processor's instructions as functions, such as `_mm256_fmadd_ps`. A function marked `#[target_feature(enable = "avx2,fma")]` is compiled for those features whatever the rest of the program targets; since Rust 1.86 it can be a safe function, but calling it from code without those features is `unsafe`, because on the wrong processor it would crash. `is_x86_feature_detected!` checks the processor at run time, so one binary can carry a fast path and a fallback. The portable `std::simd` module, which would write vector code once for all processors, was still nightly-only when this was written (tracking issue 86656); on stable Rust, crates such as `wide` fill that gap.

The kernels in `src/kernels.rs`, after `dot_naive` (`a.iter().zip(b).map(|(x, y)| x * y).sum()`):

```rust
/// `L` independent running sums. The compiler maps them onto SIMD registers.
pub fn dot_lanes<const L: usize>(a: &[f32], b: &[f32]) -> f32 {
    assert_eq!(a.len(), b.len(), "dot of slices of different lengths");
    let (ca, ra) = a.as_chunks::<L>();
    let (cb, rb) = b.as_chunks::<L>();
    let mut acc = [0.0f32; L];
    for (x, y) in ca.iter().zip(cb) {
        for ((s, p), q) in acc.iter_mut().zip(x).zip(y) {
            *s += p * q;
        }
    }
    acc.iter().sum::<f32>() + dot_naive(ra, rb)
}

/// The fastest kernel this CPU supports, chosen at run time.
pub fn dot_best(a: &[f32], b: &[f32]) -> f32 {
    #[cfg(target_arch = "x86_64")]
    {
        if is_x86_feature_detected!("avx512f") {
            // SAFETY: the CPU supports AVX-512F, checked on the line above.
            return unsafe { x86::dot_avx512(a, b) };
        }
        if is_x86_feature_detected!("avx2") && is_x86_feature_detected!("fma") {
            // SAFETY: the CPU supports AVX2 and FMA, checked on the line above.
            return unsafe { x86::dot_avx2(a, b) };
        }
    }
    dot_lanes::<16>(a, b)
}

#[cfg(target_arch = "x86_64")]
pub mod x86 {
    //! Explicit SIMD with Intel's intrinsics. Each function may only run on a CPU
    //! with the named features, so calling one is `unsafe` unless the caller has them too.
    use std::arch::x86_64::*;

    /// 4 accumulators of 8 floats each, combined with fused multiply-add.
    ///
    /// # Safety
    /// Calling it from code compiled without AVX2 and FMA is `unsafe`: the caller must
    /// first check that the CPU has both, for example with `is_x86_feature_detected!`.
    #[target_feature(enable = "avx2,fma")]
    pub fn dot_avx2(a: &[f32], b: &[f32]) -> f32 {
        assert_eq!(a.len(), b.len(), "dot of slices of different lengths");
        let (ca, ra) = a.as_chunks::<32>();
        let (cb, rb) = b.as_chunks::<32>();
        let mut acc = [_mm256_setzero_ps(); 4];
        for (x, y) in ca.iter().zip(cb) {
            for (k, s) in acc.iter_mut().enumerate() {
                // SAFETY: each chunk holds 32 floats, so offsets 0, 8, 16 and 24 leave 8 to read.
                let (vx, vy) = unsafe {
                    (
                        _mm256_loadu_ps(x.as_ptr().add(8 * k)),
                        _mm256_loadu_ps(y.as_ptr().add(8 * k)),
                    )
                };
                *s = _mm256_fmadd_ps(vx, vy, *s);
            }
        }
        let v = _mm256_add_ps(_mm256_add_ps(acc[0], acc[1]), _mm256_add_ps(acc[2], acc[3]));
        let mut lanes = [0.0f32; 8];
        // SAFETY: `lanes` has room for 8 floats.
        unsafe { _mm256_storeu_ps(lanes.as_mut_ptr(), v) };
        lanes.iter().sum::<f32>() + super::dot_naive(ra, rb)
    }

    /// 4 accumulators of 16 floats each.
    ///
    /// # Safety
    /// As for `dot_avx2`, with AVX-512F.
    #[target_feature(enable = "avx512f")]
    pub fn dot_avx512(a: &[f32], b: &[f32]) -> f32 {
        assert_eq!(a.len(), b.len(), "dot of slices of different lengths");
        let (ca, ra) = a.as_chunks::<64>();
        let (cb, rb) = b.as_chunks::<64>();
        let mut acc = [_mm512_setzero_ps(); 4];
        for (x, y) in ca.iter().zip(cb) {
            for (k, s) in acc.iter_mut().enumerate() {
                // SAFETY: each chunk holds 64 floats, so each offset leaves 16 to read.
                let (vx, vy) = unsafe {
                    (
                        _mm512_loadu_ps(x.as_ptr().add(16 * k)),
                        _mm512_loadu_ps(y.as_ptr().add(16 * k)),
                    )
                };
                *s = _mm512_fmadd_ps(vx, vy, *s);
            }
        }
        let v = _mm512_add_ps(_mm512_add_ps(acc[0], acc[1]), _mm512_add_ps(acc[2], acc[3]));
        _mm512_reduce_add_ps(v) + super::dot_naive(ra, rb)
    }
}
```

`as_chunks::<L>()` splits a slice into arrays of exactly `L` elements plus a shorter remainder, so inside the loop the compiler knows the length of every chunk. In the intrinsic kernels, the arithmetic intrinsics need no `unsafe` inside a function compiled with the matching features; only the loads, which read through raw pointers, do. The library also has a small type, `Aligned`, that copies a slice into a buffer starting a chosen number of bytes past a 64-byte boundary, the start of a cache line, because a plain `Vec<f32>` promises only 4-byte alignment.

The program `src/bin/simd.rs` times six kernels at three sizes: 2¹² values per vector (two vectors of 16 KiB, which fit in the 48 KiB level-1 cache), 2¹⁶ (512 KiB in all, inside the 2 MiB level-2 cache) and 2²⁶ (512 MB, from main memory). It prints nanoseconds per dot product and GFLOP/s, billions of floating-point operations per second, counting one multiply and one add per element.

```rust
//! Chapter 2.8, layer 5: SIMD. The same f32 dot product written six ways, at three sizes.

use ch2_8::kernels::{Aligned, dot_lanes, dot_naive, x86};
use ch2_8::rng::SplitMix64;
use ndarray::ArrayView1;
use std::hint::black_box;
use std::time::Instant;

// One non-inlined wrapper per kernel, so each has its own symbol to disassemble.
#[inline(never)]
fn naive(a: &[f32], b: &[f32]) -> f32 {
    dot_naive(a, b)
}
#[inline(never)]
fn lanes8(a: &[f32], b: &[f32]) -> f32 {
    dot_lanes::<8>(a, b)
}
#[inline(never)]
fn lanes32(a: &[f32], b: &[f32]) -> f32 {
    dot_lanes::<32>(a, b)
}
#[inline(never)]
fn ndarray_dot(a: &[f32], b: &[f32]) -> f32 {
    ArrayView1::from(a).dot(&ArrayView1::from(b))
}
#[inline(never)]
fn avx2(a: &[f32], b: &[f32]) -> f32 {
    // SAFETY: main checks that the CPU has AVX2 and FMA before calling this.
    unsafe { x86::dot_avx2(a, b) }
}
#[inline(never)]
fn avx512(a: &[f32], b: &[f32]) -> f32 {
    // SAFETY: main checks that the CPU has AVX-512F before calling this.
    unsafe { x86::dot_avx512(a, b) }
}

type Kernel = fn(&[f32], &[f32]) -> f32;

fn main() {
    assert!(is_x86_feature_detected!("avx2") && is_x86_feature_detected!("fma"));
    assert!(is_x86_feature_detected!("avx512f"));
    let kernels: [(&str, Kernel); 6] = [
        ("naive", naive),
        ("lanes::<8>", lanes8),
        ("lanes::<32>", lanes32),
        ("ndarray dot", ndarray_dot),
        ("avx2 + fma", avx2),
        ("avx-512", avx512),
    ];
    let target = if cfg!(target_feature = "avx512f") {
        "native"
    } else {
        "x86-64 baseline"
    };
    println!("compiled for: {target}");
    println!(
        "{:<12} {:>22} {:>22} {:>22}",
        "kernel", "n = 2^12 (in L1)", "2^16 (in L2)", "2^26 (512 MB)"
    );
    let mut rng = SplitMix64::new(3);
    let sizes = [(1usize << 12, 50_000usize), (1 << 16, 3_000), (1 << 26, 2)];
    // Both inputs start on a 64-byte boundary (see the alignment table below).
    let data: Vec<(Aligned, Aligned)> = sizes
        .iter()
        .map(|&(n, _)| {
            (
                Aligned::new(&rng.vec_f32(n), 0),
                Aligned::new(&rng.vec_f32(n), 0),
            )
        })
        .collect();
    for (name, f) in kernels {
        let mut cells = Vec::new();
        for (&(n, reps), (a, b)) in sizes.iter().zip(&data) {
            let ns = time_ns(f, a.as_slice(), b.as_slice(), reps);
            cells.push(format!("{ns:>9.0} ns {:>6.1} GF/s", 2.0 * n as f64 / ns));
        }
        println!("{name:<12} {}", cells.join(" "));
    }
    let (a, b) = (data[1].0.as_slice(), data[1].1.as_slice());
    let exact: f64 = a.iter().zip(b).map(|(x, y)| *x as f64 * *y as f64).sum();
    let results: Vec<String> = kernels
        .iter()
        .map(|(_, f)| format!("{:.4}", f(a, b)))
        .collect();
    println!(
        "results at 2^16: exact {exact:.4}, kernels {}",
        results.join(" ")
    );

    // The same 2^16 inputs, shifted so they start 0, 4, 16 or 32 bytes past a cache line.
    println!("alignment at 2^16, ns per dot:   0 B     4 B    16 B    32 B");
    for (name, f) in [kernels[2], kernels[4], kernels[5]] {
        let cells: Vec<String> = [0, 4, 16, 32]
            .iter()
            .map(|&off| {
                let (x, y) = (Aligned::new(a, off), Aligned::new(b, off));
                format!("{:>7.0}", time_ns(f, x.as_slice(), y.as_slice(), 3_000))
            })
            .collect();
        println!("  {name:<29} {}", cells.join(" "));
    }
}

/// Best of 5 timings of `reps` calls, in nanoseconds per call.
fn time_ns(f: Kernel, a: &[f32], b: &[f32], reps: usize) -> f64 {
    let mut best = f64::INFINITY;
    for _ in 0..5 {
        let t = Instant::now();
        for _ in 0..reps {
            black_box(f(black_box(a), black_box(b)));
        }
        best = best.min(t.elapsed().as_secs_f64() / reps as f64);
    }
    best * 1e9
}
```

Output of `cargo run --release --bin simd` (run 4 of 4):

```text
compiled for: x86-64 baseline
kernel             n = 2^12 (in L1)           2^16 (in L2)          2^26 (512 MB)
naive             2120 ns    3.9 GF/s     34187 ns    3.8 GF/s  74756050 ns    1.8 GF/s
lanes::<8>         271 ns   30.2 GF/s      6041 ns   21.7 GF/s  50233864 ns    2.7 GF/s
lanes::<32>        227 ns   36.1 GF/s      6013 ns   21.8 GF/s  49503838 ns    2.7 GF/s
ndarray dot        274 ns   29.9 GF/s      6063 ns   21.6 GF/s  49493037 ns    2.7 GF/s
avx2 + fma         135 ns   60.8 GF/s      3325 ns   39.4 GF/s  39928453 ns    3.4 GF/s
avx-512             92 ns   89.1 GF/s      3126 ns   41.9 GF/s  38908521 ns    3.4 GF/s
results at 2^16: exact 183.9826, kernels 183.9835 183.9826 183.9826 183.9826 183.9826 183.9826
alignment at 2^16, ns per dot:   0 B     4 B    16 B    32 B
  lanes::<32>                      6020    7235    6025    5914
  avx2 + fma                       3244    6341    6628    3305
  avx-512                          3065    5595    5543    5579
```

The same program built with `RUSTFLAGS="-C target-cpu=native" cargo build --release --target-dir target-native` (run 4 of 4):

```text
compiled for: native
kernel             n = 2^12 (in L1)           2^16 (in L2)          2^26 (512 MB)
naive             2127 ns    3.9 GF/s     34171 ns    3.8 GF/s  70719666 ns    1.9 GF/s
lanes::<8>         254 ns   32.3 GF/s      4296 ns   30.5 GF/s  29479515 ns    4.6 GF/s
lanes::<32>        160 ns   51.3 GF/s      3095 ns   42.4 GF/s  32512866 ns    4.1 GF/s
ndarray dot        242 ns   33.9 GF/s      4271 ns   30.7 GF/s  30053300 ns    4.5 GF/s
avx2 + fma         130 ns   63.2 GF/s      3351 ns   39.1 GF/s  28694482 ns    4.7 GF/s
avx-512             89 ns   91.7 GF/s      3117 ns   42.1 GF/s  31944752 ns    4.2 GF/s
results at 2^16: exact 183.9826, kernels 183.9835 183.9826 183.9826 183.9826 183.9826 183.9826
alignment at 2^16, ns per dot:   0 B     4 B    16 B    32 B
  lanes::<32>                      3079    5136    5135    5133
  avx2 + fma                       3342    4782    4781    3338
  avx-512                          3095    4901    4900    4896
```

To see what the compiler produced, the script `asm.sh` disassembles each kernel with `objdump` and counts its floating-point instructions and the registers they use. In the `ps` (packed single) instructions every lane does work; `ss` (scalar single) instructions handle one number, here mostly the remainder and the final additions of the lanes. For the default build, then the native one:

```text
naive        addss 5, mulss 5, | registers: xmm 23, 
lanes8       addps 6, addss 8, mulps 6, | registers: xmm 91, 
lanes32      addps 8, addss 32, mulps 8, | registers: xmm 211, 
avx2         vaddps 3, vaddss 13, vfmadd231ps 4, vmulss 5, | registers: xmm 89, ymm 22, 
avx512       vaddps 6, vaddss 7, vfmadd231ps 4, vmulss 5, | registers: xmm 66, ymm 5, zmm 22, 
naive        vaddss 9, vmulss 9, | registers: xmm 57, 
lanes8       vaddps 9, vaddss 8, vmulps 9, | registers: xmm 50, ymm 55, 
lanes32      vaddps 10, vaddss 32, vmulps 10, | registers: xmm 181, ymm 2, zmm 64, 
avx2         vaddps 3, vaddss 17, vfmadd132ps 12, vfmadd231ps 8, vmulss 9, | registers: xmm 125, ymm 70, 
avx512       vaddps 6, vaddss 11, vfmadd132ps 12, vfmadd231ps 8, vmulss 9, | registers: xmm 102, ymm 5, zmm 70, 
```

NumPy's `np.dot` on float32 vectors of the same sizes, which calls OpenBLAS, from `ch2_8_dot_numpy.py`:

```text
n = 2^12:        562 ns   14.6 GF/s
n = 2^16:       5992 ns   21.9 GF/s
n = 2^26:   32369822 ns    4.1 GF/s
```

![Explicit SIMD: 23× the naive loop in cache, 2× from main memory. ch2_8_simd.csv · simd.out and ch2_8_dot_numpy.out, run 4 of 4, default build](images/08-1-explicit-simd-23x-the-naive-loop.png)

*ch2\_8\_simd.csv · simd.out and ch2\_8\_dot\_numpy.out, run 4 of 4, default build*

**Reading it.** The chart above collects the default build's run and NumPy's. The naive loop ran at about 3.5 GFLOP/s at every size that fits in cache, 3.2 to 3.9 over four runs, because it is one long chain of dependent additions, and its machine code confirms it: only scalar `addss` and `mulss`. Splitting the sum into 8 lanes gave 30.2 to 32.5 GFLOP/s in level 1, eight to ten times faster, with no unsafe code and no change of build settings: the compiler mapped the lanes onto packed `addps` and `mulps` instructions in `xmm` registers. In the default build that is where autovectorization stops, since SSE2 has nothing wider. With `target-cpu=native` the same source used `ymm` registers for 8 lanes and `zmm` registers for 32, and `lanes::<32>` rose from 35.8–36.6 to 50.0–51.3 GFLOP/s. The hand-written AVX-512 kernel was fastest in either build, 72.3 to 89.4 GFLOP/s in level 1 in the default build, about 22 times the naive loop, because the run-time check let it use the processor's widest instructions in a binary built for any x86-64.

Notice what the native build did not do. It still used separate `vmulps` and `vaddps` for the lanes kernels: Rust does not fuse a multiply and an add into an FMA unless you ask, because the fused result is rounded once and can differ in the last bit. `f32::mul_add` asks for it, and the exercises measure what that costs in a default build. The ndarray dot product reached 25.4 to 30.3 GFLOP/s in the default build, close to `lanes::<8>`; with Rust 1.97, when this chapter was first written, the same generic unrolled loop managed only 7.6 to 14.8, a reminder that autovectorization changes from one compiler release to the next. NumPy's OpenBLAS, on one thread, reached 21.9 to 22.0 GFLOP/s in level 2 but only 14.4 to 14.9 at 2¹², where the 562 ns per call is mostly the cost of calling from Python. More lanes also helped accuracy: every kernel with lanes printed the exact 183.9826, while the naive running sum was off in the fourth decimal.

The bigger the data, the less any of this matters. At 2¹⁶ the vectors come from level 2, and the best kernel fell to 35.7–42.1 GFLOP/s; at 2²⁶ they come from main memory, and every vectorized kernel, NumPy's included, ran at 2.6 to 4.7 GFLOP/s. A dot product does one multiply-add per 8 bytes loaded, so from memory its speed is the memory's speed, 10 to 19 GB/s here: the next two layers come back to this limit.

The alignment table is the warning. The same 2¹⁶ vectors, placed 4, 16 or 32 bytes past a cache line instead of on one, slowed the AVX-512 kernel from 3,047–3,609 ns to 5,387–6,792 ns, a little over half the speed, in the default build. A 64-byte load that starts off a 64-byte boundary straddles two cache lines, and every one of this kernel's loads did. The AVX2 kernel, with 32-byte loads, was fast at offsets 0 and 32 and slow at 4 and 16. Where a buffer starts is up to the memory allocator, so without aligning it the timing of a SIMD kernel depends on luck. The benchmarking layer shows that luck at work.

## [L4] Benchmarking with criterion

Every layer so far timed code with a small `best_ms` helper: run it a few times, keep the fastest. That is enough to see a factor of ten, and not enough to trust a difference of ten percent. A benchmark harness has four jobs. It warms the code up, so caches and the processor's clock settle. It runs the code many times, because one run on a shared machine is noise. It stops the optimizer from deleting work whose result is unused, the job of `std::hint::black_box`. And it does statistics, so that "faster" means more than a lucky run.

Criterion is Rust's standard tool for this. It warms up for 3 seconds by default, then takes 100 samples over about 5 seconds, sample *k* running the code about *k* times as many times as the first. It fits a straight line to total time against number of runs, and the line's slope is the headline time per run, with a 95% confidence interval from 100,000 bootstrap resamples. Results are saved under `target/criterion/`, and each later run is compared with the last: a t-test on the mean time decides whether there was any change (p < 0.05), and if so, whether it is larger than the 1% noise threshold. The verdict is one of *No change in performance detected*, *Change within noise threshold*, *Performance has improved* or *Performance has regressed*.

A benchmark is a file in `benches/`, declared in `Cargo.toml` with criterion's own harness in place of the built-in test runner:

```toml
[package]
name = "ch2_8"
version = "0.1.0"
edition = "2024"

[dependencies]
nalgebra = "0.35.0"
ndarray = { version = "0.17.2", features = ["rayon", "matrixmultiply-threading"] }
rayon = "1.12.0"

[dev-dependencies]
criterion = "0.8.2"

[[bench]]
name = "dot"
harness = false

[profile.release]
debug = 1 # line tables, so profilers and objdump can name the source lines
```

The benchmark `benches/dot.rs` measures three of the SIMD layer's kernels at three sizes. An environment variable swaps a deliberately slower kernel in under one name, to see whether criterion catches it:

```rust
//! Chapter 2.8, layer 6: benchmarking the dot kernels with criterion.
//! Run with `cargo bench --bench dot`. Setting CH2_8_SLOW=1 swaps a slower kernel
//! in under the name "lanes16", to show how criterion reports a regression.

use ch2_8::kernels::{Aligned, dot_best, dot_lanes, dot_naive};
use ch2_8::rng::SplitMix64;
use criterion::{BenchmarkId, Criterion, Throughput, criterion_group, criterion_main};
use std::hint::black_box;

fn dots(c: &mut Criterion) {
    let slow = std::env::var_os("CH2_8_SLOW").is_some();
    let mut group = c.benchmark_group("dot");
    for n in [1 << 10, 1 << 16, 1 << 22] {
        let mut rng = SplitMix64::new(n as u64);
        // Cache-line-aligned inputs: otherwise the speed depends on where malloc put them.
        let (a, b) = (
            Aligned::new(&rng.vec_f32(n), 0),
            Aligned::new(&rng.vec_f32(n), 0),
        );
        let (a, b) = (a.as_slice(), b.as_slice());
        group.throughput(Throughput::Elements(n as u64));
        group.bench_with_input(BenchmarkId::new("naive", n), &n, |bench, _| {
            bench.iter(|| dot_naive(black_box(a), black_box(b)))
        });
        group.bench_with_input(BenchmarkId::new("lanes16", n), &n, |bench, _| {
            if slow {
                bench.iter(|| dot_lanes::<2>(black_box(a), black_box(b)))
            } else {
                bench.iter(|| dot_lanes::<16>(black_box(a), black_box(b)))
            }
        });
        group.bench_with_input(BenchmarkId::new("best", n), &n, |bench, _| {
            bench.iter(|| dot_best(black_box(a), black_box(b)))
        });
    }
    group.finish();
}

criterion_group!(benches, dots);
criterion_main!(benches);
```

It was run three times, with shorter warm-up and measurement times than the defaults to keep each run under a minute: twice with the code unchanged, then with `CH2_8_SLOW=1` for the `lanes16` benchmarks only.

```text
cargo bench --bench dot -- --warm-up-time 1 --measurement-time 3 --noplot
cargo bench --bench dot -- --warm-up-time 1 --measurement-time 3 --noplot
CH2_8_SLOW=1 cargo bench --bench dot -- --warm-up-time 1 --measurement-time 3 --noplot lanes16
```

The size-65,536 results of the first run (the full logs are in `bench_logs/`):

```text
dot/naive/65536         time:   [34.699 µs 35.065 µs 35.500 µs]
                        thrpt:  [1.8461 Gelem/s 1.8690 Gelem/s 1.8887 Gelem/s]
Found 19 outliers among 100 measurements (19.00%)
dot/lanes16/65536       time:   [6.1232 µs 6.2294 µs 6.3559 µs]
                        thrpt:  [10.311 Gelem/s 10.520 Gelem/s 10.703 Gelem/s]
Found 14 outliers among 100 measurements (14.00%)
dot/best/65536          time:   [3.0824 µs 3.1006 µs 3.1224 µs]
                        thrpt:  [20.989 Gelem/s 21.136 Gelem/s 21.261 Gelem/s]
Found 11 outliers among 100 measurements (11.00%)
```

The verdicts of the second run, on unchanged code, for all nine benchmarks:

```text
dot/naive/1024          time:   [516.18 ns 517.33 ns 518.45 ns]
                        time:   [−3.0967% −1.7930% −0.7584%] (p = 0.00 < 0.05)
                        Change within noise threshold.
dot/lanes16/1024        time:   [63.541 ns 64.092 ns 64.745 ns]
                        time:   [−1.8961% −0.9634% −0.0867%] (p = 0.04 < 0.05)
                        Change within noise threshold.
dot/best/1024           time:   [26.972 ns 27.085 ns 27.207 ns]
                        time:   [−3.7234% −2.1658% −0.6875%] (p = 0.00 < 0.05)
                        Change within noise threshold.
dot/naive/65536         time:   [34.297 µs 34.345 µs 34.404 µs]
                        time:   [−1.0316% −0.0543% +0.8291%] (p = 0.91 > 0.05)
                        No change in performance detected.
dot/lanes16/65536       time:   [6.1301 µs 6.2037 µs 6.2942 µs]
                        time:   [−0.7563% +0.5720% +1.8498%] (p = 0.40 > 0.05)
                        No change in performance detected.
dot/best/65536          time:   [3.1144 µs 3.1322 µs 3.1532 µs]
                        time:   [+0.7200% +1.3627% +1.9627%] (p = 0.00 < 0.05)
                        Change within noise threshold.
dot/naive/4194304       time:   [2.3240 ms 2.3295 ms 2.3357 ms]
                        time:   [+0.6948% +1.0427% +1.3983%] (p = 0.00 < 0.05)
                        Change within noise threshold.
dot/lanes16/4194304     time:   [1.2767 ms 1.3299 ms 1.3874 ms]
                        time:   [+12.968% +15.968% +18.915%] (p = 0.00 < 0.05)
                        Performance has regressed.
dot/best/4194304        time:   [1.5254 ms 1.5574 ms 1.5886 ms]
                        time:   [+31.975% +35.205% +38.114%] (p = 0.00 < 0.05)
                        Performance has regressed.
```

And the third run, with the 2-lane kernel standing in for the 16-lane one:

```text
dot/lanes16/1024        time:   [255.69 ns 256.31 ns 257.07 ns]
                        time:   [+297.66% +300.68% +303.56%] (p = 0.00 < 0.05)
                        Performance has regressed.
dot/lanes16/65536       time:   [17.089 µs 17.162 µs 17.239 µs]
                        time:   [+173.79% +176.74% +179.25%] (p = 0.00 < 0.05)
                        Performance has regressed.
dot/lanes16/4194304     time:   [1.5999 ms 1.6343 ms 1.6689 ms]
                        time:   [+16.331% +20.206% +24.064%] (p = 0.00 < 0.05)
                        Performance has regressed.
```

**Reading it.** Each `time` line gives the lower end of the confidence interval, the estimate and the upper end: the AVX-512 kernel took between 3.08 and 3.12 µs at size 65,536 in the first run, and the `thrpt` line turns that into 21.1 billion elements a second. The real regression was caught without doubt: replacing 16 lanes by 2 made the kernel 177 to 301 percent slower in cache, and 20 percent slower at 4 million values, where memory limits both versions.

The second run is the one to remember. Nothing changed between the runs, yet seven of the nine benchmarks differed from the first run with p below 0.05. Criterion called five of them within its noise threshold, because the confidence interval of each change reached into the ±1% it treats as noise by default, but it reported the two memory-bound benchmarks at 4 million values as regressed, by 16 and 35 percent. The statistics were not wrong: the machine was slower in the second run when the data came from memory, and the test answers whether this run differs from the last, not whether the code did. On a shared virtual machine a few percent is weather, and sometimes a third.

Noise can also be much larger. Before the inputs were aligned (`bench_logs/unaligned_*.out`), rerunning only the `best` benchmarks on unchanged code reported the 65,536-element case 34 percent faster, 7.13 µs down to 4.86 µs, with a noise threshold raised to 10%. The likeliest cause is that running fewer benchmarks changed where the allocator placed the vectors, and the alignment table of the previous layer shows what that does to an AVX-512 kernel; after the inputs were aligned, the same kernel took 3.1 to 3.2 µs in both runs on unchanged code here. (The unaligned logs come from Rust 1.97, when this chapter was first written.) A change in the benchmark's surroundings is reported exactly like a change in the code.

The practical rules follow. Fix what you can: aligned or freshly allocated inputs, the same build flags, nothing else running. Rerun a surprising result before believing it, and compare against a baseline measured in the same session (`--save-baseline before`, then `--baseline before`). Treat a change of a few percent on a shared machine as unproven unless it repeats. For continuous integration, where machines vary even more, benchmarks that count instructions under Valgrind's Callgrind instead of measuring time give stable numbers, at the cost of measuring a simulation rather than the machine.

## [L5] The memory hierarchy, measured

The last two layers ended on the same limit: once the data no longer fits in a cache, the arithmetic stops mattering. A processor keeps recently used memory in a ladder of caches, each larger and slower than the one before: a level-1 cache per core (48 KiB of data here), a level-2 cache per core (2 MiB), a level-3 cache shared by all cores, and then main memory. Data moves between them in *cache lines* of 64 bytes. Two numbers describe each level. *Latency* is how long one access takes when nothing else can proceed until it returns. *Bandwidth* is how many bytes per second arrive when the program asks for many independent addresses, so that the accesses overlap.

One more structure matters. Programs use virtual addresses, which the processor translates to physical ones page by page, normally 4 KiB at a time. The *TLB* (translation lookaside buffer) caches recent translations. When it misses, the processor walks the page table, which is itself in memory, before it can even start the access. A TLB with a few thousand entries covers only a few MiB of 4 KiB pages.

The program `src/bin/memory.rs` measures both numbers for working sets from 4 KiB to 512 MiB. For latency it builds one random cycle through an array of indices and follows it, `p = next[p]`: each load needs the result of the one before, and the random order defeats the hardware's prefetchers, which guess the next address from a regular pattern. For bandwidth it sums an array of the same size many times over with eight independent accumulators, so many loads are in flight at once.

```rust
//! Chapter 2.8, layer 7: the memory hierarchy, measured. Latency by pointer chasing,
//! bandwidth by streaming, for working sets from 4 KiB to 512 MiB.

use ch2_8::rng::SplitMix64;
use std::fs::File;
use std::hint::black_box;
use std::io::Write;
use std::time::Instant;

/// A single random cycle through all `n` slots (Sattolo's algorithm): following
/// `next[i]` from any start visits every slot once before coming back.
fn random_cycle(n: usize, rng: &mut SplitMix64) -> Vec<usize> {
    let mut next: Vec<usize> = (0..n).collect();
    for i in (1..n).rev() {
        let j = rng.below(i); // j < i, which is what makes it one cycle
        next.swap(i, j);
    }
    next
}

/// Nanoseconds per step of `p = next[p]`. Each load needs the previous one's result,
/// so nothing overlaps: this is the latency of one access.
fn chase_ns(next: &[usize], steps: usize) -> f64 {
    let mut p = 0;
    let t = Instant::now();
    for _ in 0..steps {
        p = next[p];
    }
    black_box(p);
    t.elapsed().as_secs_f64() * 1e9 / steps as f64
}

/// Gigabytes per second for summing `x` again and again, `bytes_total` in all.
/// Eight independent sums, so the loads can overlap: this is bandwidth.
fn stream_gbs(x: &[f64], bytes_total: usize) -> f64 {
    let reps = (bytes_total / (x.len() * 8)).max(1);
    let mut best = f64::INFINITY;
    for _ in 0..3 {
        let t = Instant::now();
        for _ in 0..reps {
            let (chunks, _) = black_box(x).as_chunks::<8>();
            let mut acc = [0.0f64; 8];
            for c in chunks {
                for (s, v) in acc.iter_mut().zip(c) {
                    *s += v;
                }
            }
            black_box(acc);
        }
        best = best.min(t.elapsed().as_secs_f64());
    }
    (reps * x.len() * 8) as f64 / best / 1e9
}

fn main() -> std::io::Result<()> {
    let mut rng = SplitMix64::new(11);
    let mut csv = File::create("ch2_8_memory.csv")?;
    writeln!(csv, "size_kib,latency_ns,bandwidth_gbs")?;
    println!(
        "{:>10} {:>12} {:>12}",
        "working set", "latency", "bandwidth"
    );
    for log2 in 12..=29 {
        let bytes = 1usize << log2;
        let n = bytes / 8;
        let next = random_cycle(n, &mut rng);
        chase_ns(&next, n.min(1 << 20)); // warm up: bring the data into cache once
        let lat = (0..3)
            .map(|_| chase_ns(&next, 1 << 23))
            .fold(f64::INFINITY, f64::min);
        drop(next);
        let x = rng.vec_f64(n);
        let bw = stream_gbs(&x, 1 << 31);
        let size = if bytes < 1 << 20 {
            format!("{} KiB", bytes >> 10)
        } else {
            format!("{} MiB", bytes >> 20)
        };
        println!("{size:>10} {lat:>9.2} ns {bw:>7.1} GB/s");
        writeln!(csv, "{},{lat:.3},{bw:.2}", bytes >> 10)?;
    }
    Ok(())
}
```

Output of `cargo run --release --bin memory` (run 4 of 4, about 30 seconds):

```text
working set      latency    bandwidth
     4 KiB      1.31 ns    94.9 GB/s
     8 KiB      1.30 ns    87.2 GB/s
    16 KiB      1.30 ns    83.7 GB/s
    32 KiB      1.31 ns    81.3 GB/s
    64 KiB      2.16 ns    77.8 GB/s
   128 KiB      3.38 ns    76.6 GB/s
   256 KiB      4.11 ns    78.4 GB/s
   512 KiB      4.71 ns    77.0 GB/s
     1 MiB      5.22 ns    75.6 GB/s
     2 MiB     13.22 ns    54.3 GB/s
     4 MiB     52.35 ns    18.9 GB/s
     8 MiB     54.26 ns    18.1 GB/s
    16 MiB    100.15 ns    21.6 GB/s
    32 MiB    131.48 ns    28.6 GB/s
    64 MiB    145.79 ns    24.2 GB/s
   128 MiB    152.58 ns    13.9 GB/s
   256 MiB    172.48 ns    11.7 GB/s
   512 MiB    209.99 ns    10.4 GB/s
```

![A random access took 1.3 ns in level 1 and 150 to 210 ns from main memory. ch2_8_memory.csv · written by src/bin/memory.rs, run 4 of 4; cache sizes from the processor, main-memory line where bandwidth drops](images/08-2-a-random-access-took-1-3.png)

*ch2\_8\_memory.csv · written by src/bin/memory.rs, run 4 of 4; cache sizes from the processor, main-memory line where bandwidth drops*

**Reading it.** The latency rises in steps, and the steps sit at the cache sizes. Up to 32 KiB the cycle fits in the 48 KiB level-1 cache and each access took 1.3 to 1.6 ns over four runs. From 64 KiB to 1 MiB it lives in level 2, at 2.2 to 6.4 ns, rising gradually as the TLB covers less of it. At 2 MiB, the size of level 2, latency rises to 9 to 20 ns, and from 4 to 16 MiB the data comes from level 3 at 24 to 100 ns, the widest spread in the table. The processor reports a level-3 cache of several hundred MiB, but it is shared with other virtual machines, and the bandwidth column shows how much of it this one really had: 18 to 29 GB/s held up to 64 MiB, then fell to 10 to 14 GB/s from 256 MiB on, with 128 MiB in between. That drop is main memory. Random accesses there took 153 to 210 ns, more than a hundred times longer than a level-1 hit. In 150 ns the AVX-512 dot product of the SIMD layer did about 13,000 floating-point operations, which is the gap a cache-friendly algorithm has to bridge.

One step does not line up with the caches. Latency rose from 49–100 ns at 16 MiB to 82–162 ns at 32 MiB, higher in every run, while bandwidth at 32 and 64 MiB stayed at level-3 speed. The data was still in level 3; what most likely ran out was the TLB. Each random access to a new 4 KiB page needed a page-table walk before the load itself could start. Exercise 7 tests this explanation by grouping the accesses page by page. Huge pages of 2 MiB, which Linux provides on request, are the usual remedy for programs that touch large arrays at random.

The bandwidth column measures one simple loop on one core, so it is a lower bound on what the machine can deliver. In level 1 and 2 it is held at 66 to 95 GB/s by the default build's 128-bit additions rather than by the caches. From main memory, the AVX-512 dot product of the SIMD layer, which reads two arrays with wider loads, drew 12 to 17 GB/s, and the rayon layer showed a second core almost doubling the bandwidth of a single one. The lesson for numerical code is the same either way: an algorithm that reads each number once from main memory runs at memory speed, 2.6 to 4.7 billion f32 values a second here, whatever its arithmetic, and the only way past that is to reuse each number many times while it is in cache. Matrix multiplication allows exactly that.

## [L5] Matrix multiplication, from three loops to BLAS

Multiplying two n by n matrices, C = A·B, takes n³ multiply-adds, 2n³ floating-point operations, on 3n² numbers. Each number is used n times, so unlike the dot product, matrix multiplication can reuse data while it sits in cache, and in principle run at the processor's arithmetic speed rather than memory's. It is also most of the work in machine learning: a linear layer, a convolution lowered to a matrix, and attention are all matrix products. The routine that does it, `gemm` in the BLAS (Basic Linear Algebra Subprograms) interface, is probably the most carefully tuned code on any computer. This layer measures how far the obvious code is from it, and why.

The three hand-written versions in `src/matmul.rs` do the same arithmetic in different orders, on row-major matrices stored in slices:

```rust
//! Matrix multiplication C = A·B for n×n row-major matrices stored in slices.

/// The textbook loop order. The inner loop walks down a column of B, `n` floats apart.
pub fn ijk(a: &[f64], b: &[f64], c: &mut [f64], n: usize) {
    for i in 0..n {
        for j in 0..n {
            let mut s = 0.0;
            for k in 0..n {
                s += a[i * n + k] * b[k * n + j];
            }
            c[i * n + j] = s;
        }
    }
}

/// Same arithmetic, loops reordered: the inner loop walks along a row of B and a row of C.
pub fn ikj(a: &[f64], b: &[f64], c: &mut [f64], n: usize) {
    c.fill(0.0);
    for (a_row, c_row) in a.chunks_exact(n).zip(c.chunks_exact_mut(n)) {
        for (&a_ik, b_row) in a_row.iter().zip(b.chunks_exact(n)) {
            for (c_ij, &b_kj) in c_row.iter_mut().zip(b_row) {
                *c_ij += a_ik * b_kj;
            }
        }
    }
}

/// ikj on `t`×`t` tiles, so the part of B in use stays in cache while it is reused.
pub fn tiled(a: &[f64], b: &[f64], c: &mut [f64], n: usize, t: usize) {
    c.fill(0.0);
    for i0 in (0..n).step_by(t) {
        for k0 in (0..n).step_by(t) {
            for j0 in (0..n).step_by(t) {
                let (i1, k1, j1) = ((i0 + t).min(n), (k0 + t).min(n), (j0 + t).min(n));
                for i in i0..i1 {
                    let c_row = &mut c[i * n + j0..i * n + j1];
                    for k in k0..k1 {
                        let a_ik = a[i * n + k];
                        let b_row = &b[k * n + j0..k * n + j1];
                        for (c_ij, &b_kj) in c_row.iter_mut().zip(b_row) {
                            *c_ij += a_ik * b_kj;
                        }
                    }
                }
            }
        }
    }
}
```

A unit test in the same file checks that the three agree. The program `src/bin/matmul.rs` times them against ndarray's `dot` and nalgebra's `mul_to`, which both call the matrixmultiply crate, at sizes from 64 to 1024. matrixmultiply uses one thread unless its threading feature is enabled, which `Cargo.toml` does; the `MATMUL_NUM_THREADS` environment variable then sets the number of threads.

```rust
//! Chapter 2.8, layer 8: matrix multiplication, from three loops to a tuned library.
//! Run with MATMUL_NUM_THREADS=1 (or 2) to fix the threads that ndarray and nalgebra use.
//! Pass `libs` to time only the two libraries.

use ch2_8::matmul::{ijk, ikj, tiled};
use ch2_8::rng::SplitMix64;
use nalgebra::DMatrix;
use ndarray::Array2;
use std::fs::OpenOptions;
use std::io::Write;
use std::time::Instant;

/// GFLOP/s of the best of 3 timings; each timing runs `f` until 0.2 s or 50 calls pass.
fn gflops(n: usize, mut f: impl FnMut()) -> f64 {
    let flops = 2.0 * (n as f64).powi(3);
    let mut best = f64::INFINITY;
    for _ in 0..3 {
        let t = Instant::now();
        let mut calls = 0;
        while calls == 0 || (t.elapsed().as_secs_f64() < 0.2 && calls < 50) {
            f();
            calls += 1;
        }
        best = best.min(t.elapsed().as_secs_f64() / calls as f64);
    }
    flops / best / 1e9
}

fn main() -> std::io::Result<()> {
    let libs_only = std::env::args().any(|a| a == "libs");
    let threads = std::env::var("MATMUL_NUM_THREADS").unwrap_or_else(|_| "default".into());
    let mut csv = OpenOptions::new()
        .create(true)
        .append(true)
        .open("ch2_8_matmul.csv")?;
    let mut rng = SplitMix64::new(5);
    println!("GFLOP/s, f64, MATMUL_NUM_THREADS={threads}");
    println!(
        "{:>5} {:>7} {:>7} {:>9} {:>9} {:>9}",
        "n", "ijk", "ikj", "tiled 64", "ndarray", "nalgebra"
    );
    for n in [64, 128, 256, 512, 1024] {
        let (a, b) = (rng.vec_f64(n * n), rng.vec_f64(n * n));
        let mut c = vec![0.0; n * n];
        let mut row = Vec::new();
        if !libs_only {
            row.push(("ijk", gflops(n, || ijk(&a, &b, &mut c, n))));
            row.push(("ikj", gflops(n, || ikj(&a, &b, &mut c, n))));
            row.push(("tiled 64", gflops(n, || tiled(&a, &b, &mut c, n, 64))));
        }
        let (aa, bb) = (
            Array2::from_shape_vec((n, n), a.clone()).expect("n*n values"),
            Array2::from_shape_vec((n, n), b.clone()).expect("n*n values"),
        );
        let mut cc = Array2::<f64>::zeros((n, n));
        row.push(("ndarray", gflops(n, || cc = aa.dot(&bb))));
        // nalgebra is column-major: filling it from row-major data stores the same matrix.
        let (na, nb) = (
            DMatrix::from_row_slice(n, n, &a),
            DMatrix::from_row_slice(n, n, &b),
        );
        let mut nc = DMatrix::<f64>::zeros(n, n);
        row.push(("nalgebra", gflops(n, || na.mul_to(&nb, &mut nc))));

        if !libs_only {
            let gap = c
                .iter()
                .zip(cc.iter())
                .fold(0.0f64, |m, (x, y)| m.max((x - y).abs()));
            assert!(gap < 1e-9, "tiled and ndarray disagree by {gap}");
        }
        let cells: Vec<String> = row.iter().map(|(_, g)| format!("{g:>9.2}")).collect();
        let pad = if libs_only {
            " ".repeat(27)
        } else {
            String::new()
        };
        println!("{n:>5} {pad}{}", cells.join(""));
        for (name, g) in &row {
            let label = if libs_only {
                format!("{name} ({threads} threads)")
            } else {
                name.to_string()
            };
            writeln!(csv, "{label},{n},{g:.3}")?;
        }
    }
    Ok(())
}
```

Output of `MATMUL_NUM_THREADS=1 cargo run --release --bin matmul`, then of `MATMUL_NUM_THREADS=2 cargo run --release --bin matmul libs` (run 4 of 4):

```text
GFLOP/s, f64, MATMUL_NUM_THREADS=1
    n     ijk     ikj  tiled 64   ndarray  nalgebra
   64      3.36    12.32    11.79    61.01    61.19
  128      2.50     9.82     9.90    65.42    67.73
  256      2.67    10.52     9.37    65.04    68.27
  512      1.08     8.74     9.24    63.81    64.34
 1024      0.25     4.27     8.19    51.78    53.54
GFLOP/s, f64, MATMUL_NUM_THREADS=2
    n     ijk     ikj  tiled 64   ndarray  nalgebra
   64                                60.85    61.27
  128                                51.55    52.07
  256                                73.96    79.19
  512                                89.49    97.54
 1024                                97.20   109.93
```

The hand-written loops built with `-C target-cpu=native` (run 4 of 4):

```text
GFLOP/s, f64, MATMUL_NUM_THREADS=1
    n     ijk     ikj  tiled 64   ndarray  nalgebra
   64      3.13    18.02    16.94    61.67    60.93
  128      2.48    13.01    12.11    66.08    66.13
  256      2.80    12.57    11.88    67.93    67.79
  512      1.04    10.86    11.36    64.80    64.36
 1024      0.32     6.06     9.95    55.54    57.09
```

And NumPy's `a @ b`, which calls OpenBLAS's `dgemm`, from `ch2_8_matmul_numpy.py` (the same timing loop in Python):

```python
"""Chapter 2.8, layer 8: NumPy's matrix multiplication (OpenBLAS dgemm) at the sizes of matmul.rs.
Run with OPENBLAS_NUM_THREADS=1 or 2."""

import os
import time

import numpy as np

rng = np.random.default_rng(5)
print(
    f"GFLOP/s, f64, OPENBLAS_NUM_THREADS={os.environ.get('OPENBLAS_NUM_THREADS', 'default')}"
)
for n in [64, 128, 256, 512, 1024]:
    a, b = rng.uniform(-1, 1, (n, n)), rng.uniform(-1, 1, (n, n))
    best = float("inf")
    for _ in range(3):
        t = time.perf_counter()
        calls = 0
        while calls == 0 or (time.perf_counter() - t < 0.2 and calls < 50):
            a @ b
            calls += 1
        best = min(best, (time.perf_counter() - t) / calls)
    print(f"{n:>5} {2 * n**3 / best / 1e9:9.2f}")
```

```text
GFLOP/s, f64, OPENBLAS_NUM_THREADS=1
   64     67.55
  128     56.42
  256     63.02
  512     68.91
 1024     69.61
GFLOP/s, f64, OPENBLAS_NUM_THREADS=2
   64     74.79
  128     52.24
  256     89.69
  512    119.94
 1024    140.15
```

![Tuned libraries ran about 200× the textbook loop at n = 1024. ch2_8_matmul_chart.csv · matmul.out and ch2_8_matmul_numpy.out, run 4 of 4](images/08-3-tuned-libraries-ran-about-200x-the.png)

*ch2\_8\_matmul\_chart.csv · matmul.out and ch2\_8\_matmul\_numpy.out, run 4 of 4*

**Reading it.** The textbook ijk order is the slowest code in this chapter relative to what the machine can do: 2.2 to 3.4 GFLOP/s at small sizes over four runs, falling to 0.2 to 0.4 at n = 1024. Its inner loop walks down a column of B, so consecutive loads are n × 8 bytes apart, 8 KiB at n = 1024: every load touches a new cache line and, past a few hundred rows, a new page. It is also a single running sum, so it cannot vectorize. Swapping the two inner loops, ikj, makes the inner loop walk along a row of B and a row of C, contiguous and independent element by element, so it vectorizes: 4.3 to 12.4 GFLOP/s in the default build and 6.1 to 18.0 in the native one, 14 to 27 times faster at n = 1024 for a change of loop order. It still slows as n grows, because for every row of C it reads all of B, which stops fitting in level 2 at n = 512 (2 MiB).

Tiling into 64 by 64 blocks keeps the 32 KiB block of B in use inside level 1, and it helped only at n = 512 and 1024 (8.1 to 9.2 against 4.3 to 8.7 GFLOP/s). The tiled loop has a different limit: for each multiply-add it loads one value of B, loads and stores one value of C, so it runs at the speed of the level-1 cache, not of the arithmetic. The tuned libraries, ndarray and nalgebra through matrixmultiply, reached 47 to 68 GFLOP/s on one thread, 140 to 210 times the ijk loop at n = 1024. NumPy's OpenBLAS reached 59.5 to 73.3 GFLOP/s at n = 1024.

What the libraries do differently is the subject of Goto and van de Geijn's 2008 paper on the GotoBLAS library, and the fast `gemm` implementations since, OpenBLAS and BLIS among them, follow its structure:

![Each block of a matrix multiply lives in the fastest level that holds it. Block sizes from matrixmultiply 0.3.11's source (src/dgemm_kernel.rs, src/archparam_defaults.rs); cache sizes of the test machine](images/08-4-each-block-of-a-matrix-multiply.png)

*Block sizes from matrixmultiply 0.3.11's source (src/dgemm\_kernel.rs, src/archparam\_defaults.rs); cache sizes of the test machine*

The innermost piece is a *micro-kernel*: an 8 by 8 tile of C held in eight 512-bit registers for the whole of its inner loop. Each step of that loop loads 8 values of A and 8 values of B and performs 64 multiply-adds, so the arithmetic finally outnumbers the memory traffic, the ratio the tiled loop lacked; exercise 8 applies a smaller version of the same idea. Around the micro-kernel, the loops are blocked so that each level of the hierarchy holds the block that is reused most while it is there, and *packing* copies each block of A and B into a contiguous buffer in exactly the order the micro-kernel will read it, which also removes the TLB and alignment problems of the last two layers. The block sizes in the diagram are matrixmultiply's for f64 with AVX-512, chosen at run time on this processor.

Two threads lifted the Rust libraries to 79 to 110 GFLOP/s at n = 1024 and NumPy to 133 to 140. At n = 64 two threads gave nothing, and at n = 128 the Rust libraries were slower with two threads than with one, where splitting the work costs about as much as the work. Float32 doubles the lanes per register, and in chapter [2.6](06-pytorch.md) PyTorch's float32 matrix multiply reached 280 to 326 GFLOP/s on this machine, and its bfloat16 one, using the processor's AMX matrix units, 1,800 to 2,200. The lesson of this chapter's last layer is the one most numerical programmers learn the hard way: for the operations BLAS covers, call it; the time to write your own kernel is when the operation is not one of them, and then the memory hierarchy, not the arithmetic, is what the kernel must be designed around.

## Summary

- **ndarray** is NumPy's array in Rust: a buffer, a shape and strides, with views that borrow. Functions take `&ArrayRef2<f64>` to accept owned arrays and views alike. Memory layout decided speed more than language: NumPy was three to five times slower on the wrong layout for a column reduction, ndarray 1.2 to 1.5 times.
- **nalgebra** gives matrix decompositions and fixed-size matrices whose dimensions the compiler checks. A million 3 by 3 products took 3.2 to 3.8 ms with `Matrix3` and 16 to 19 ms with heap-allocated `DMatrix`. Least squares recovered the ride tariffs; the normal equations were the fastest method and safe here because the condition number was only 13.8.
- **The order of floating-point operations** is part of the result, and Rust never changes it for you. A naive f32 sum of ten million values was 9% wrong; pairwise summation was both more accurate and faster. Use Welford or two passes for variance, subtract the maximum in log-sum-exp, and keep a running sum for rolling windows.
- **rayon** turns `iter` into `par_iter`; the borrow checker rejects shared mutation, and `fold` with `reduce` gives each thread its own accumulator. Two cores gave 1.5 to 2.1 times. Work stealing makes parallel float sums vary from run to run; summing fixed chunks in order makes them reproducible.
- **SIMD** came from independent accumulators (8 to 10 times faster, safe code), wider registers with `target-cpu=native`, and intrinsics behind run-time feature detection (about 22 times the naive loop). Rust does not fuse multiply and add unless asked. Misaligned inputs cut the speed of the AVX-512 kernel almost in half.
- **Benchmarking with criterion** gives confidence intervals and compares runs, but on a shared machine unchanged code was reported up to 35% slower, and 34% faster when alignment shifted. Rerun, fix the surroundings, and compare baselines from the same session.
- **The memory hierarchy** sets the limits: a random access took 1.3 to 1.6 ns in level 1 and 150 to 210 ns from main memory, and one loop streamed 18 to 29 GB/s from level 3 and 10 to 14 GB/s from memory. Beyond a few MiB of random accesses, the TLB adds its own cost.
- **Matrix multiplication** went from 0.2–0.4 GFLOP/s for the textbook loops to 50–62 for matrixmultiply and 60–73 for OpenBLAS at n = 1024 on one core, through register blocking, cache blocking and packing. Call a BLAS for what it covers.

## Cheat sheet

| Task | Rust |
| --- | --- |
| Matrix from a `Vec` | `Array2::from_shape_vec((n, 3), v)?` |
| Function that accepts any 2-D array | `fn f(x: &ArrayRef2<f64>)` |
| Slice, column, row | `a.slice(s![.., 1..3])`, `a.column(1)`, `a.row(0)` |
| Reduce along an axis | `a.mean_axis(Axis(0))`, `a.std_axis(Axis(0), 0.0)` |
| Broadcasting | `(x - mean) / std` with shapes (n, 3) and (3,) |
| Matrix product | `a.dot(&b)` (ndarray), `&m * &v` (nalgebra) |
| Row-major data into nalgebra | `DMatrix::from_row_slice(rows, cols, &v)` |
| Solve a positive definite system | `m.cholesky().expect("positive definite").solve(&b)` |
| Least squares, robustly | `x.clone().qr()`, or `x.svd(true, true).solve(&y, 1e-12)` |
| Accurate float sum | Pairwise, Kahan, or an f64 accumulator for f32 data |
| Variance | Welford's update, or two passes; never E\[x²\] − E\[x\]² |
| Parallel map and sum | `v.par_iter().map(f).sum::<f64>()` |
| Parallel accumulate | `.fold(zero, step).reduce(zero, merge)` |
| A pool with n threads | `ThreadPoolBuilder::new().num_threads(n).build()?.install(job)` |
| Reproducible parallel sum | `par_chunks(k)`, sum each chunk, `collect`, add in order |
| Reduction the compiler can vectorize | `as_chunks::<16>()` with an array of 16 accumulators |
| Build for this processor | `RUSTFLAGS="-C target-cpu=native" cargo build --release` |
| Fast path with a fallback | `#[target_feature(enable = "avx2,fma")]` plus `is_x86_feature_detected!("avx2")` |
| Fused multiply-add | `a.mul_add(b, c)`, fast only where FMA is enabled |
| Benchmark | `benches/x.rs` with `harness = false`; `cargo bench -- --save-baseline before` |
| Matrix multiply | A BLAS through ndarray, nalgebra or NumPy, never the ijk loop |

## Exercises

The answer sketches cite `src/bin/exercises.rs`, whose saved outputs are `exercises.out` (default build) and `exercises_native.out` (built with `-C target-cpu=native`). Timings are ranges over four runs of each.

**L3.**

1. Write `fn normalize_rows(x: &ArrayRef2<f64>) -> Array2<f64>` that divides each row by its Euclidean length, using broadcasting rather than a loop over rows. Check it on the ride matrix.
2. Add duration as a third feature to the per-city fits of the linear algebra layer, fare = base + per\_km × distance + per\_min × duration, using `Matrix3`. What price per minute comes out, and why?
3. Write a softmax over each row of a 2-D array that cannot overflow, and test it on rows containing 1000 and −1000.

**L4.**

4. Parallelize the one-pass per-city fit of the linear algebra layer with rayon. Try a `fold` over row indices, and a split of the rows into large chunks; compare both with the sequential loop.
5. Write a version of `dot_lanes` that uses `f32::mul_add`, and time it in a default and in a native build. Explain the difference.
6. Make the sums of the k-means step bit-identical for any number of threads.

**L5.**

7. Test the explanation that the latency jump at 32 MiB is the TLB: chase pointers through one slot per 128 bytes, either in a fully random order or visiting all 32 slots of one 4 KiB page, in random order, before moving to a random next page.
8. Speed up the ikj matrix multiply by computing four rows of C at once, so that each row of B loaded is used four times. Measure it against ikj.

**Answer sketches.**

1. `x.map_axis(Axis(1), |row| row.dot(&row).sqrt())` gives one length per row, and `insert_axis(Axis(1))` turns it into shape (n, 1), which broadcasts across each row: `x / norms.insert_axis(Axis(1))`. As in the arrays layer, dividing a `&ArrayRef2` by a borrowed array does not compile; passing the norms by value does. The largest error in a row length was 3.3e-16 (line 1).
2. The price per minute came out between −0.00026 and +0.00114 euros, zero to within the noise, and base fares and per-km prices barely moved (Madrid's per-km price went from 1.1006 to 1.1012; lines 2). The fares were generated from distance alone. Duration is strongly correlated with distance, 0.93 in the arrays layer, so it looked useful on its own, but given distance it carries no further information about the fare.
3. Subtract each row's maximum before taking exponentials, then divide by the row's sum. The row 1000, 1001, 1002 gives the same probabilities as 1, 2, 3 would, 0.0900, 0.2447 and 0.6652; the row −1000, 0, 1000 gives 0, 0 and 1; every row sums to 1 (line 3).
4. The sequential loop took 1.7 to 2.2 ms (the linear algebra layer's runs took 1.7 to 2.3). A `fold` over row indices was slower than that even on two threads: 13.7 to 16.4 ms on one and 8.0 to 9.3 ms on two. rayon splits the index range into many small pieces, each piece starts with a fresh pair of `Vec` accumulators, and each value is reached by 2-D indexing instead of walking the rows. Splitting into chunks of 65,536 rows with `axis_chunks_iter(...).into_par_iter()` and running the sequential loop inside each chunk took 1.9 to 3.7 ms on one thread and 0.9 to 2.2 ms on two (0.8 to 1.5 ms in the native build). All versions agree with the sequential fit to 1.7e-12. The rule: parallelize the outer level in large pieces and keep the inner loop sequential and tight.
5. In the default build, the `mul_add` version took 9,131 to 9,309 ns per 2¹²-element dot product, against 226 to 235 ns for plain lanes, about 40 times slower. The compiler may not assume the FMA instruction exists, so each `mul_add` became a call to the library function `fmaf`, sixteen calls per chunk, and calls cannot be vectorized (`asm_mul_add.out` lists them). In the native build it took 252 to 288 ns against 262 to 290, the same speed, compiled to `vfmadd` instructions. Both gave 8.1913. Use `mul_add` for speed only where FMA is enabled: a native or x86-64-v3 build, or inside a `#[target_feature(enable = "fma")]` function.
6. Sum each chunk of `par_chunks(1 << 14)` separately, `collect` the partial sums into a `Vec`, and add them sequentially in chunk order. `collect` keeps the chunks in order whichever thread computed each, so the result no longer depends on the split: bit-identical for one and two threads (line 6).
7. At 32 MiB, the fully random chase took 145 to 203 ns per access and the page-grouped chase 29 to 62 ns; at 8 MiB, 36 to 88 against 26 to 65; from 64 to 256 MiB, 150 to 195 against 72 to 110 (lines 7). Grouping by page cut the latency by more than half exactly where the bandwidth showed the data still in level 3, which supports the TLB explanation. It does not prove it, because the hardware prefetchers also work within a page and may help the grouped order; allocating the array in 2 MiB huge pages would be the cleaner test.
8. The kernel `ikj4` splits four rows of C with `split_at_mut` and updates all four from one row of B. In the default build it reached 10.3 to 12.7 GFLOP/s at n = 512, against 5.8 to 9.7 for ikj, because B, which at that size fills level 2, is now read a quarter as often. At n = 256 it was slower than ikj, 6.8 to 7.3 against 10.0 to 10.5, and at n = 1024 the two overlapped (5.3 to 6.0 against 4.0 to 6.7); the native build showed the same pattern (line 8). With Rust 1.97, when this chapter was first written, ikj4 won at every size: Rust 1.100 made the plain ikj loop faster and the four-row version slower, so a trick that helped with one compiler hurt with the next, and only the measurement can tell. The rows of C are still loaded and stored at every step; keeping a tile of C in registers instead is the library micro-kernel's next step.

## Interview questions

**L3. The same NumPy reduction runs five times slower on one copy of an array than on another. Why?** The copies have different memory layouts. A reduction along axis 0 of a row-major array with few columns strides through memory with a tiny inner loop, while in a column-major copy each column is one contiguous run that vectorizes. Check `flags` (NumPy) or `strides()` (ndarray), and choose the layout for the operation that dominates.

**L3. When is it acceptable to solve least squares with the normal equations?** When X is well conditioned. Forming XᵀX squares the condition number, so it loses twice as many digits as QR. With a condition number of 14, as for the tariff model, that costs about two of sixteen digits and the normal equations are the fast choice; near 10⁸ they lose everything, and QR or the SVD is needed.

**L3. Why does the Rust compiler not vectorize `xs.iter().sum::<f32>()`?** Vectorizing a sum adds the numbers in a different order, and floating-point addition is not associative, so the result would change. Rust preserves the written order. Writing the sum with several independent accumulators specifies an order that maps onto vector lanes, and the compiler vectorizes that.

**L4. How does rayon prevent data races?** Its parallel iterators require closures that are `Fn` and `Sync`: they cannot mutate what they capture, and anything they share must be safe to share between threads, which the compiler checks through the `Send` and `Sync` traits. Accumulation goes through `fold` and `reduce`, which give each piece of work its own accumulator.

**L4. A training run gives a slightly different loss each time with the same seed. What could cause it, and how would you make it reproducible?** Parallel reductions whose order depends on scheduling, as with work stealing, change float sums in the last bits, and the differences grow over many steps. Fix the reduction order (fixed chunks combined in order, or a library's deterministic mode), fix the number of threads, and seed every random generator, accepting some loss of speed.

**L4. Criterion reports a 5% regression on your pull request. What do you do?** Rerun before believing it: on a shared machine unchanged code can move by more than that. Compare against a baseline measured in the same session on the same machine, look at the confidence intervals and outliers, and check what else changed, such as allocation and alignment. If it repeats, profile to find where the time went.

**L5. Both the triple loop and a BLAS `gemm` do the same arithmetic. Why is the BLAS a hundred times faster?** Data reuse. The micro-kernel keeps a tile of C in vector registers and does many fused multiply-adds per value loaded; blocking keeps the block reused most in each cache level; packing copies blocks into contiguous, aligned buffers in the order they are read; and the work is split across cores. The triple loop strides through memory and waits on it.

**L5. What is the difference between memory latency and bandwidth, and how would you measure each?** Latency is the time for one access when nothing can proceed until it returns; bandwidth is the rate at which data arrives when many accesses overlap. A pointer chase through a random cycle measures latency, because each load depends on the previous one; streaming through an array with independent accumulators measures bandwidth.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L3 | [ndarray for NumPy users](https://docs.rs/ndarray/latest/ndarray/doc/ndarray_for_numpy_users/index.html) | Side-by-side translations of NumPy operations into ndarray. |
| L3 | [nalgebra user guide](https://nalgebra.rs/docs/) | Vectors and matrices, fixed and dynamic sizes, decompositions and performance tricks. |
| L3 | [What Every Computer Scientist Should Know About Floating-Point Arithmetic](https://doi.org/10.1145/103162.103163), David Goldberg, ACM Computing Surveys, 1991 | The classic account of rounding, cancellation and why the order of operations matters. |
| L4 | [Rayon: data parallelism in Rust](https://smallcultfollowing.com/babysteps/blog/2015/12/18/rayon-data-parallelism-in-rust/), Niko Matsakis, 2015 | How `join` and work stealing work, from rayon's author. |
| L4 | [Criterion.rs documentation](https://bheisler.github.io/criterion.rs/book/) | The statistics behind the reports, baselines and command-line options. |
| L4 | [Announcing Rust 1.86.0](https://blog.rust-lang.org/2025/04/03/Rust-1.86.0/) | Safe `#[target_feature]` functions, the basis of run-time SIMD dispatch in safe code. |
| L5 | [What every programmer should know about memory](https://lwn.net/Articles/250967/), Ulrich Drepper, 2007 | Caches, the TLB and how to write code for them, in depth. |
| L5 | [Anatomy of High-Performance Matrix Multiplication](https://doi.org/10.1145/1356052.1356053), Kazushige Goto and Robert van de Geijn, ACM TOMS, 2008 | The blocking and packing structure of every fast `gemm`; a [preprint](https://cs.utexas.edu/~flame/pubs/GotoTOMS_final.pdf) is free. |

---

[Contents](../README.md) · [Part II](README.md) · [← 2.7 Rust from zero](07-rust-from-zero.md) · [2.9 The Rust ML ecosystem →](09-the-rust-ml-ecosystem.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
