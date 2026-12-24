// Two listeners want to write into the same notebook.

fn main() {
    let mut notebook: Vec<String> = Vec::new();
    let mut receipt = |guest: &str| notebook.push(format!("receipt for {guest}"));
    let mut driver = |guest: &str| notebook.push(format!("money for the driver of {guest}"));
    receipt("ana");
    driver("ana");
    println!("{notebook:?}");
}
