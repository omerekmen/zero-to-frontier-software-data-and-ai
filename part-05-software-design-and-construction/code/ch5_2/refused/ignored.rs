// The compiler refuses this program, and this is its purpose.
#![deny(unused_must_use)]

fn send(invoice: &str) -> Result<(), String> {
    Err(format!("nobody is at home for {invoice}"))
}

fn main() {
    send("november");
    println!("everything is fine");
}
