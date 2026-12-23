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
