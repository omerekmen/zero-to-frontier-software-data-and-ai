fn main() {
    let r;
    {
        let s = String::from("Faro");
        r = &s;
    }
    println!("{r}");
}
