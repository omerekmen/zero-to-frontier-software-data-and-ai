//! The few operations on small dense matrices that the models need. Everything works on strips
//! of sixteen numbers, so that the compiler can use its widest registers.

const LANES: usize = 16;
type Strip = [f32; LANES];

fn strips(vector: &[f32]) -> &[Strip] {
    vector.as_chunks().0
}

/// How many vectors are added at once: one load and one store for eight multiplications.
pub const BATCH: usize = 8;

/// Fills a batch that has fewer than eight vectors. Also the limit for their length.
pub static ZERO: [f32; 1024] = [0.0; 1024];

/// The inner product, with sixteen running sums.
pub fn dot(a: &[f32], b: &[f32]) -> f32 {
    let (a_strips, a_rest) = a.as_chunks::<LANES>();
    let (b_strips, b_rest) = b.as_chunks::<LANES>();
    let mut sums = [0.0f32; LANES];
    for (x, y) in a_strips.iter().zip(b_strips) {
        for l in 0..LANES {
            sums[l] = x[l].mul_add(y[l], sums[l]);
        }
    }
    let mut half = LANES / 2;
    while half > 0 {
        for l in 0..half {
            sums[l] += sums[l + half];
        }
        half /= 2;
    }
    sums[0] + a_rest.iter().zip(b_rest).map(|(x, y)| x * y).sum::<f32>()
}

/// row += Σ factor · vector, for eight vectors of the same length.
fn add_multiples(row: &mut [Strip], vectors: [&[Strip]; BATCH], factors: [f32; BATCH]) {
    let vectors = vectors.map(|v| &v[..row.len()]);
    for (s, strip) in row.iter_mut().enumerate() {
        let mut sums = *strip;
        for (vector, factor) in vectors.iter().zip(factors) {
            for (sum, value) in sums.iter_mut().zip(vector[s]) {
                *sum = value.mul_add(factor, *sum);
            }
        }
        *strip = sums;
    }
}

/// Adds v vᵀ for eight vectors to a k × k matrix, on and above the diagonal.
/// k has to be a multiple of 16.
pub fn add_products(a: &mut [f32], k: usize, vectors: [&[f32]; BATCH]) {
    for (block, rows) in a.chunks_exact_mut(LANES * k).enumerate() {
        let vectors = vectors.map(|v| &strips(&v[..k])[block..]);
        for (r, row) in rows.chunks_exact_mut(k).enumerate() {
            let row = &mut row.as_chunks_mut().0[block..];
            add_multiples(row, vectors, vectors.map(|v| v[0][r]));
        }
    }
}

/// Solves A x = b for a symmetric, positive definite A, of which only the entries on and above
/// the diagonal are used. Overwrites them with the factor U of A = Uᵀ U, and b with x.
pub fn solve(a: &mut [f32], k: usize, b: &mut [f32]) {
    for i in 0..k {
        let (above, rest) = a.split_at_mut(i * k);
        let row = &mut rest[..k];
        for rows in above.chunks(BATCH * k) {
            let vectors: [&[f32]; BATCH] =
                std::array::from_fn(|l| rows.get(l * k..(l + 1) * k).unwrap_or(&ZERO[..k]));
            let tails = vectors.map(|u| &strips(u)[i / LANES..]);
            let row = &mut row.as_chunks_mut().0[i / LANES..];
            add_multiples(row, tails, vectors.map(|u| -u[i]));
        }
        let scale = 1.0 / row[i].sqrt();
        row[i..].iter_mut().for_each(|value| *value *= scale);
        b[i] *= scale;
        let (known, open) = b.split_at_mut(i + 1);
        for (value, factor) in open.iter_mut().zip(&row[i + 1..]) {
            *value -= factor * known[i];
        }
    }
    for i in (0..k).rev() {
        let row = &a[i * k..][..k];
        b[i] = (b[i] - dot(&row[i + 1..], &b[i + 1..])) / row[i];
    }
}
