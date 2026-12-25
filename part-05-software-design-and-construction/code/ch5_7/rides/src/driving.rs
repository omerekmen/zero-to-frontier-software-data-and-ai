//! Driving: what happens in the car.

use std::collections::BTreeSet;

use crate::{NotPossible, booking::RequestId};

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct DriverId(pub u32);

#[derive(Debug, PartialEq, Eq)]
pub struct GuestGotOut {
    pub request: RequestId,
    pub driver: DriverId,
}

/// One way of a car through the city. It cannot be cloned, because there is only one of it.
#[derive(Debug)]
pub struct Trip {
    driver: DriverId,
    shared: bool,
    seats: usize,
    expected: BTreeSet<u32>,
    on_board: BTreeSet<u32>,
    arrived: Vec<RequestId>,
}

impl Trip {
    #[must_use]
    pub fn new(driver: DriverId, shared: bool, seats: usize) -> Self {
        let (expected, on_board) = (BTreeSet::new(), BTreeSet::new());
        let arrived = Vec::new();
        Self {
            driver,
            shared,
            seats,
            expected,
            on_board,
            arrived,
        }
    }

    /// Keeps a seat for a guest.
    ///
    /// # Errors
    /// If the car is full, or somebody does not want to share it.
    pub fn take(&mut self, request: RequestId, shared: bool) -> Result<(), NotPossible> {
        let guests = self.expected.len() + self.on_board.len();
        if self.expected.contains(&request.0) || self.on_board.contains(&request.0) {
            return Ok(()); // the same news has come twice
        }
        if guests > 0 && !(self.shared && shared) {
            return Err(NotPossible("somebody does not want to share the car"));
        }
        if guests == self.seats {
            return Err(NotPossible("the car is full"));
        }
        self.expected.insert(request.0);
        Ok(())
    }

    /// # Errors
    /// If nobody expects this guest.
    pub fn get_in(&mut self, request: RequestId) -> Result<(), NotPossible> {
        if !self.expected.remove(&request.0) {
            return Err(NotPossible("nobody expects this guest"));
        }
        self.on_board.insert(request.0);
        Ok(())
    }

    /// # Errors
    /// If this guest is not in the car.
    pub fn get_out(&mut self, request: RequestId) -> Result<GuestGotOut, NotPossible> {
        if !self.on_board.remove(&request.0) {
            return Err(NotPossible("this guest is not in the car"));
        }
        self.arrived.push(request);
        Ok(GuestGotOut {
            request,
            driver: self.driver,
        })
    }

    /// Is the seat free again? Not if the guest already sits on it.
    pub fn does_not_come(&mut self, request: RequestId) -> bool {
        self.expected.remove(&request.0)
    }

    #[must_use]
    pub fn is_over(&self) -> bool {
        self.expected.is_empty() && self.on_board.is_empty()
    }

    #[must_use]
    pub fn arrived(&self) -> &[RequestId] {
        &self.arrived
    }
}
