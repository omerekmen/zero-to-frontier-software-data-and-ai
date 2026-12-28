//! Ana's half second, four times. The neighbours are stand-ins: they only take time.
//!
//!     cargo run --release -p rides --example half_second -- FILE

use kept::{Broken, Kept, Receipt};
use std::path::Path;
use std::thread::{self, sleep};
use std::time::Duration;
use things::bring_home;
use watch::Watch;
use words::Cents;

/// Why nobody comes.
#[derive(Debug)]
enum No {
    Courier,
    NotStored,
}

impl From<Broken> for No {
    fn from(_: Broken) -> Self {
        Self::NotStored
    }
}

/// The bank holds this money for us. We have to take it, or give it back.
#[must_use]
struct Hold;

/// Everybody who lives in another house.
struct City<'a> {
    watch: &'a Watch,
    free_couriers: u32,
}

impl City<'_> {
    fn takes(&self, name: &'static str, ms: u64) {
        let ms = Duration::from_millis(ms);
        self.watch.station(name, || sleep(ms));
    }

    fn metres(&self) -> u32 {
        self.takes("map: how far?", 120);
        2_000
    }

    fn hold(&self, _money: Cents) -> Hold {
        self.takes("bank: hold the money", 250);
        Hold
    }

    fn give_back(&self, Hold: Hold) {
        self.takes("bank: give it back", 250);
    }

    fn a_free_courier(&self) -> bool {
        self.takes("a free courier?", 90);
        self.free_couriers > 0
    }

    fn tell_everybody(&self) {
        self.takes("letter to the courier", 180);
        self.takes("mail to Ana", 160);
        self.takes("board of the office", 30);
    }

    fn write_it_down(&self, kept: &Kept) -> Result<Receipt, Broken> {
        let line = "bring 3 1 720 black umbrella";
        let store = || kept.wait(kept.put(line));
        self.watch.station("write it down", store)
    }
}

/// Version 1: everything in a row, and she waits for all of it.
fn in_a_row(city: &City, kept: &Kept) -> Result<Receipt, No> {
    let receipt = rest_after(city, kept)?;
    city.tell_everybody();
    Ok(receipt)
}

/// Version 2: she waits only until it is stored. A worker tells the others later.
fn rest_after(city: &City, kept: &Kept) -> Result<Receipt, No> {
    let money = city.hold(bring_home(city.metres()));
    if !city.a_free_courier() {
        city.give_back(money);
        return Err(No::Courier);
    }
    Ok(city.write_it_down(kept)?)
}

/// Version 3: as soon as we know the price, we ask the bank and the couriers at the same time.
fn side_by_side(city: &City, kept: &Kept) -> Result<Receipt, No> {
    let price = bring_home(city.metres());
    price_is_known(city, kept, price)
}

/// Version 4: she has seen the price on the button, so we know it before she taps.
fn price_is_known(city: &City, kept: &Kept, price: Cents) -> Result<Receipt, No> {
    let (money, courier) = thread::scope(|s| {
        let money = s.spawn(|| city.hold(price));
        let courier = city.a_free_courier();
        (money.join().expect("the bank is fine"), courier)
    });
    if !courier {
        city.give_back(money); // this is what it costs to ask both at once
        return Err(No::Courier);
    }
    Ok(city.write_it_down(kept)?)
}

/// One tap, from her thumb to her eyes. `later`: does a worker tell the others?
fn tap(name: &str, free_couriers: u32, later: bool, work: impl Fn(&City) -> Result<Receipt, No>) {
    let watch = &Watch::start();
    let city = &City {
        watch,
        free_couriers,
    };
    city.takes("way in", 40);
    city.takes("who, what, is it hers?", 7);
    let answer = work(city);
    thread::scope(|s| {
        if later && answer.is_ok() {
            s.spawn(|| city.tell_everybody());
        }
        city.takes("way back", 40);
    });
    let stations = watch.stations();
    let back = stations.iter().find(|station| station.name == "way back");
    let waits = back.map_or(0, |station| station.to.as_millis());
    let last = stations.iter().map(|station| station.to).max();
    let last = last.map_or(0, |to| to.as_millis());
    let says = if answer.is_ok() { "yes" } else { "sorry" };
    println!("{name}: {says} after {waits} ms, and everything is done after {last} ms");
    println!("{}", watch.picture(Duration::from_millis(20)));
}

fn main() {
    let path = std::env::args().nth(1).expect("the name of a file");
    let (kept, _) = Kept::open(Path::new(&path)).expect("a file for the day");
    let seen = bring_home(2_000);
    tap("1 everything in a row", 1, false, |city| {
        in_a_row(city, &kept)
    });
    tap("2 the rest after the answer", 1, true, |city| {
        rest_after(city, &kept)
    });
    tap("3 bank and courier side by side", 1, true, |city| {
        side_by_side(city, &kept)
    });
    tap("4 the distance before the tap", 1, true, |city| {
        price_is_known(city, &kept, seen)
    });
    tap("4 again, but no courier is free", 0, true, |city| {
        price_is_known(city, &kept, seen)
    });
}
