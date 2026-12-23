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
