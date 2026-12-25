//! What one can ask Rides to do. The office has no rules of its own.

pub mod needs;

use model::{
    NotPossible,
    billing::{Bill, Reason},
    booking::{Request, RequestAccepted, RequestCancelled, RequestId, offer},
    driving::{DriverId, GuestGotOut, Trip},
    money::Money,
};
use needs::{Bank, Boxes, Shelf};

/// Why something has not happened.
#[derive(Debug, PartialEq, Eq)]
pub enum No {
    Unknown(RequestId),
    NotPossible(&'static str),
}

impl From<NotPossible> for No {
    fn from(NotPossible(why): NotPossible) -> Self {
        Self::NotPossible(why)
    }
}

pub enum News {
    Accepted(RequestAccepted),
    Cancelled(RequestCancelled),
    GotOut(GuestGotOut),
}

pub struct Office<S, B, C> {
    pub shelf: S,
    pub bank: B,
    pub now: C,
}

impl<S: Shelf, B: Bank, C: Fn() -> u32> Office<S, B, C> {
    /// Somebody wants to go somewhere.
    ///
    /// # Errors
    /// If the shelf cannot keep it.
    pub fn ask(&mut self, guest: &str, tenths: u64, shared: bool) -> Result<(u32, Money), No> {
        let (price, now) = (offer(tenths, shared), (self.now)());
        self.shelf.work(|boxes| {
            let last = boxes.requests.keys().last().copied().unwrap_or(0);
            let number = last + 1;
            let request = Request::new(RequestId(number), now, price, shared);
            boxes.requests.insert(number, request);
            boxes.guests.insert(number, guest.to_owned());
            Ok((number, price))
        })
    }

    /// A driver takes a request, and says when he will be there.
    ///
    /// # Errors
    /// If somebody was faster, or the car says no. Then nothing at all has happened.
    pub fn accept(&mut self, id: RequestId, driver: DriverId, minutes: u32) -> Result<(), No> {
        let promised = (self.now)() + minutes;
        self.shelf.work(|boxes| {
            let news = request(boxes, id)?.accept(driver, promised)?;
            tell(boxes, &News::Accepted(news))
        })
    }

    /// # Errors
    /// If no car expects this guest.
    pub fn get_in(&mut self, id: RequestId) -> Result<(), No> {
        self.shelf
            .work(|boxes| Ok(trip_with(boxes, id)?.get_in(id)?))
    }

    /// The guest has arrived. What does she have to pay? You may ask twice.
    ///
    /// # Errors
    /// If this guest is not in a car.
    pub fn get_out(&mut self, id: RequestId) -> Result<Money, No> {
        let amount = self.shelf.work(|boxes| {
            if !boxes.bills.contains_key(&id.0) {
                let news = trip_with(boxes, id)?.get_out(id)?;
                tell(boxes, &News::GotOut(news))?;
            }
            Ok(boxes.bills[&id.0].amount())
        })?;
        self.collect(id)?;
        Ok(amount)
    }

    /// The guest does not want the car any more. What does this cost?
    ///
    /// # Errors
    /// If the guest has cancelled before.
    pub fn cancel(&mut self, id: RequestId) -> Result<Money, No> {
        let now = (self.now)();
        let bill = self.shelf.work(|boxes| {
            let news = request(boxes, id)?.cancel(now)?;
            tell(boxes, &News::Cancelled(news))?;
            Ok(boxes.bills.get(&id.0).map(Bill::amount))
        })?;
        if bill.is_some() {
            self.collect(id)?;
        }
        Ok(bill.unwrap_or(Money::euros(0)))
    }

    /// First the paper, then the bank, then the paper again.
    fn collect(&mut self, id: RequestId) -> Result<(), No> {
        let (guest, amount) = self
            .shelf
            .work(|boxes| Ok((boxes.guests[&id.0].clone(), boxes.bills[&id.0].amount())))?;
        if self.bank.charge(id.0, &guest, amount).is_err() {
            return Ok(()); // the bill stays open
        }
        self.shelf.work(|boxes| {
            if let Some(bill) = boxes.bills.get_mut(&id.0) {
                bill.pay(0).ok(); // it does no harm if somebody has already written this down
            }
            Ok(())
        })
    }
}

/// Whenever something has happened here, something has to happen there.
fn tell(boxes: &mut Boxes, news: &News) -> Result<(), No> {
    match news {
        News::Accepted(news) => {
            let trips = boxes.trips.entry(news.driver.0).or_default();
            if trips.last().is_none_or(Trip::is_over) {
                trips.push(Trip::new(news.driver, news.shared, 4));
            }
            let trip = trips.last_mut().expect("there is one now");
            trip.take(news.request, news.shared)?;
        }
        News::Cancelled(news) => {
            let trips = news
                .driver
                .and_then(|driver| boxes.trips.get_mut(&driver.0));
            let trip = trips.and_then(|trips| trips.last_mut());
            if trip.is_some_and(|trip| trip.does_not_come(news.request)) && news.late {
                boxes.bills.insert(news.request.0, Bill::late_no());
            }
        }
        News::GotOut(news) => {
            let price = boxes.requests[&news.request.0].price;
            boxes
                .bills
                .insert(news.request.0, Bill::new(Reason::Trip, price));
        }
    }
    Ok(())
}

fn request(boxes: &mut Boxes, id: RequestId) -> Result<&mut Request, No> {
    boxes.requests.get_mut(&id.0).ok_or(No::Unknown(id))
}

fn trip_with(boxes: &mut Boxes, id: RequestId) -> Result<&mut Trip, No> {
    let driver = request(boxes, id)?.driver();
    let trips = driver.and_then(|driver| boxes.trips.get_mut(&driver.0));
    trips
        .and_then(|trips| trips.last_mut())
        .filter(|trip| !trip.is_over())
        .ok_or(No::NotPossible("no car is on its way to this guest"))
}
