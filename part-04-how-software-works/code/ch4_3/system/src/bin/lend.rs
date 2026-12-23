//! What the kernel lends to a program, and how Rust gives it back.

use std::fs::{File, read_dir, read_to_string};
use std::process::Command;
use std::thread::sleep;
use std::time::Duration;

fn open_files() -> usize {
    read_dir("/proc/self/fd").unwrap().count() - 1 // one of them is the folder that we just read
}

/// The state of a process: R for running, S for sleeping, Z for a zombie.
fn state(process: u32) -> String {
    match read_to_string(format!("/proc/{process}/stat")) {
        Ok(line) => line.rsplit(')').next().unwrap()[1..2].into(),
        Err(_) => "gone".into(),
    }
}

fn main() {
    println!("open files at the start:   {}", open_files());
    {
        let _three: Vec<File> = (0..3).map(|_| File::open("/etc/hostname").unwrap()).collect();
        println!("with three more:           {}", open_files());
    } // here the three files are closed
    println!("after the brackets:        {}", open_files());

    let mut child = Command::new("true").spawn().unwrap();
    sleep(Duration::from_millis(100));
    println!("a child that has ended:    {}", state(child.id()));
    child.wait().unwrap();
    println!("after asking for its end:  {}", state(child.id()));
}
