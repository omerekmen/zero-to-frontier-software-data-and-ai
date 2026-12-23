use ndarray::{Array3, ArrayRef2};

fn overall_mean(x: &ArrayRef2<f64>) -> f64 {
    x.mean().unwrap()
}

fn main() {
    let cube = Array3::<f64>::zeros((2, 3, 4));
    println!("{}", overall_mean(&cube));
}
