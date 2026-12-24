//! Factory method. Free to change: which thing is made in the middle of the work.

fn serve(make: impl Fn() -> &'static str) -> String {
    format!("here you are: {}", make())
}

pub fn show() -> Vec<String> {
    vec![serve(|| "a croissant"), serve(|| "a toast")]
}
