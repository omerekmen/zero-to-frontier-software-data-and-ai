use nalgebra::{Matrix2, Vector3};

fn main() {
    let m = Matrix2::<f64>::identity();
    let v = Vector3::new(1.0, 2.0, 3.0);
    println!("{}", m * v);
}
