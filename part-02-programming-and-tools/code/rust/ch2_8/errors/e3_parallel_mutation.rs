use rayon::prelude::*;

fn main() {
    let v = vec![1.0f64; 1000];
    let mut total = 0.0;
    v.par_iter().for_each(|x| total += x);
    println!("{total}");
}
