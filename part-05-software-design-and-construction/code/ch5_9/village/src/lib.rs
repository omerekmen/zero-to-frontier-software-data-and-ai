//! Somebody knows the prices. Does he live in our house, or down the road?

use std::{
    convert::Infallible,
    io::{self, BufRead, BufReader, Write},
    net::{SocketAddr, TcpListener, TcpStream},
    time::Duration,
};

/// Whoever knows the prices. What can go wrong if I ask him is a part of his type.
pub trait Prices {
    type Trouble;

    /// # Errors
    /// It depends on where he lives.
    fn price(&mut self, tenths: u64) -> Result<u64, Self::Trouble>;
}

/// He stands next to me, and always answers.
pub struct Near;

impl Prices for Near {
    type Trouble = Infallible;

    fn price(&mut self, tenths: u64) -> Result<u64, Infallible> {
        Ok(325 + (95 * tenths + 5) / 10)
    }
}

/// Nobody is at home, or nobody has answered in time, or it was not an answer.
#[derive(Debug, PartialEq, Eq)]
pub struct NoAnswer;

impl From<io::Error> for NoAnswer {
    fn from(_: io::Error) -> Self {
        Self
    }
}

/// He lives in another house. We keep the line open, and wait for one second at most.
pub struct Far {
    line: Option<BufReader<TcpStream>>,
}

impl Far {
    /// # Errors
    /// If nobody opens the door.
    pub fn call(house: SocketAddr) -> Result<Self, NoAnswer> {
        let line = TcpStream::connect_timeout(&house, Duration::from_secs(1))?;
        line.set_nodelay(true)?;
        line.set_read_timeout(Some(Duration::from_secs(1)))?;
        Ok(Self {
            line: Some(BufReader::new(line)),
        })
    }
}

impl Prices for Far {
    type Trouble = NoAnswer;

    fn price(&mut self, tenths: u64) -> Result<u64, NoAnswer> {
        let mut line = self.line.take().ok_or(NoAnswer)?;
        line.get_mut().write_all(format!("{tenths}\n").as_bytes())?;
        let mut answer = String::new();
        line.read_line(&mut answer)?;
        let cents = answer.trim_end().parse().map_err(|_| NoAnswer)?;
        self.line = Some(line); // only if everything went well, we do not hang up
        Ok(cents)
    }
}

/// The same person, but behind a front door: one line in, one line out.
///
/// # Errors
/// If the network is gone.
pub fn open_house(door: &TcpListener, guests: usize) -> io::Result<()> {
    for guest in door.incoming().take(guests) {
        let guest = guest?;
        guest.set_nodelay(true)?;
        let mut answers = guest.try_clone()?;
        for line in BufReader::new(guest).lines() {
            let Ok(tenths) = line?.parse() else {
                writeln!(answers, "?")?;
                continue;
            };
            let Ok(cents) = Near.price(tenths);
            answers.write_all(format!("{cents}\n").as_bytes())?;
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::thread;

    fn house(guests: usize) -> io::Result<(SocketAddr, thread::JoinHandle<io::Result<()>>)> {
        let door = TcpListener::bind("127.0.0.1:0")?;
        let address = door.local_addr()?;
        Ok((address, thread::spawn(move || open_house(&door, guests))))
    }

    #[test]
    fn near_and_far_say_the_same() -> Result<(), NoAnswer> {
        let (address, _) = house(1)?;
        let mut far = Far::call(address)?;
        for tenths in [0, 1, 9, 21, 42, 69, 1000] {
            let Ok(near) = Near.price(tenths);
            assert_eq!(far.price(tenths)?, near);
        }
        Ok(())
    }

    #[test]
    fn if_the_house_is_closed_nobody_answers() -> Result<(), NoAnswer> {
        let (address, thread) = house(1)?;
        drop(Far::call(address)?);
        thread.join().expect("the thread is well")?;
        assert_eq!(Far::call(address).err(), Some(NoAnswer));
        Ok(())
    }

    #[test]
    fn a_late_answer_is_not_taken_for_the_next_one() -> Result<(), NoAnswer> {
        let door = TcpListener::bind("127.0.0.1:0")?;
        let mut far = Far::call(door.local_addr()?)?;
        let slow = thread::spawn(move || {
            let (mut guest, _) = door.accept()?;
            thread::sleep(Duration::from_millis(1200));
            guest.write_all(b"724\n") // the price for 42, and much too late
        });
        assert_eq!(far.price(42), Err(NoAnswer));
        slow.join().expect("the thread is well").ok();
        assert_eq!(far.price(0), Err(NoAnswer)); // we have hung up, so it cannot be 724
        Ok(())
    }

    #[test]
    fn nonsense_is_not_a_price() -> Result<(), NoAnswer> {
        let (address, _) = house(1)?;
        let mut line = BufReader::new(TcpStream::connect(address)?);
        writeln!(line.get_mut(), "far away")?;
        let mut answer = String::new();
        line.read_line(&mut answer)?;
        assert_eq!(answer, "?\n");
        Ok(())
    }
}
