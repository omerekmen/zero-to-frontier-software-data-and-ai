//! The office carries the news from one context to the next. It has no rules of its own.

use std::collections::HashMap;

use crate::{
    NotPossible,
    billing::{Bill, Reason},
    booking::{Request, RequestAccepted, RequestCancelled, RequestId},
    driving::{DriverId, GuestGotOut, Trip},
};

pub enum News {
    Accepted(RequestAccepted),
    Cancelled(RequestCancelled),
    GotOut(GuestGotOut),
}

#[derive(Default)]
pub struct Office {
    pub requests: HashMap<u32, Request>,
    pub trips: HashMap<u32, Vec<Trip>>,
    pub bills: HashMap<u32, Bill>,
}

impl Office {
    /// Whenever something has happened here, something has to happen there.
    ///
    /// # Errors
    /// If the driver who has accepted has no seat for this guest.
    pub fn tell(&mut self, news: &News) -> Result<(), NotPossible> {
        match news {
            News::Accepted(news) => {
                let trip = self.trip_of(news.driver, news.shared);
                if let Err(no) = trip.take(news.request, news.shared) {
                    let request = self.requests.get_mut(&news.request.0);
                    request.map(Request::reopen);
                    return Err(no);
                }
            }
            News::Cancelled(news) => {
                let trips = news.driver.and_then(|driver| self.trips.get_mut(&driver.0));
                let trip = trips.and_then(|trips| trips.last_mut());
                if trip.is_some_and(|trip| trip.does_not_come(news.request)) && news.late {
                    self.write_bill(news.request, Bill::late_no());
                }
            }
            News::GotOut(news) => {
                let price = self.requests[&news.request.0].price;
                self.write_bill(news.request, Bill::new(Reason::Trip, price));
            }
        }
        Ok(())
    }

    /// A driver has only one trip at a time.
    pub fn trip_of(&mut self, driver: DriverId, shared: bool) -> &mut Trip {
        let trips = self.trips.entry(driver.0).or_default();
        if trips.last().is_none_or(Trip::is_over) {
            trips.push(Trip::new(driver, shared, 4));
        }
        let last = trips.len() - 1;
        &mut trips[last]
    }

    /// If the same news comes twice, there is still only one bill.
    fn write_bill(&mut self, request: RequestId, bill: Bill) {
        self.bills.entry(request.0).or_insert(bill);
    }
}
