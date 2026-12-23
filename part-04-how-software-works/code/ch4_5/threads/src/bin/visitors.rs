//! Opens many connections to a server, and asks on all of them at the same time.
//! Usage: visitors PORT VISITORS ROUNDS

use std::io::{Read, Write};
use std::net::TcpStream;
use std::time::Instant;

fn main() {
    let numbers: Vec<usize> = std::env::args().skip(1).map(|word| word.parse().unwrap()).collect();
    let [port, visitors, rounds] = numbers[..] else { panic!("visitors PORT VISITORS ROUNDS") };
    let begin = Instant::now();
    let connect = |_| TcpStream::connect(("127.0.0.1", port as u16)).unwrap();
    let mut connections: Vec<TcpStream> = (0..visitors).map(connect).collect();
    let mut answer = [0; 100];
    let mut round = || {
        for connection in &mut connections {
            connection.write_all(b"Lisbon 6.4\n").unwrap();
        }
        for connection in &mut connections {
            let length = connection.read(&mut answer).unwrap();
            assert_eq!(&answer[..length], b"933\n");
        }
    };
    round(); // now everybody has had one answer
    let first = begin.elapsed().as_secs_f64() * 1e3;
    let begin = Instant::now();
    (0..rounds).for_each(|_| round());
    let each = begin.elapsed().as_secs_f64() / rounds as f64;
    println!("{first:.0} {:.1} {:.0}", each * 1e3, visitors as f64 / each);
    std::io::stdin().read_line(&mut String::new()).unwrap(); // keeps the connections open
}
