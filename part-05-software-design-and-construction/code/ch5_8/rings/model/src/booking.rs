//! Booking: somebody wants to go somewhere.

use crate::{NotPossible, driving::DriverId, money::Money};

const FREE: u32 = 5;
const PATIENCE: u32 = 10;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct RequestId(pub u32);

#[derive(Debug, PartialEq, Eq)]
pub struct RequestAccepted {
    pub request: RequestId,
    pub driver: DriverId,
    pub shared: bool,
}

#[derive(Debug, PartialEq, Eq)]
pub struct RequestCancelled {
    pub request: RequestId,
    pub driver: Option<DriverId>,
    pub late: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
enum State {
    Open,
    Accepted { driver: DriverId, promised: u32 },
    Cancelled,
}

/// What a guest wishes, from the tap on the button until a driver takes it.
#[derive(Clone, Debug)]
pub struct Request {
    pub id: RequestId,
    pub price: Money,
    pub shared: bool,
    asked: u32,
    state: State,
}

/// So many tenths of a kilometre.
#[must_use]
pub fn offer(tenths: u64, shared: bool) -> Money {
    let price = Money::euros(325 + (95 * tenths + 5) / 10);
    if shared { price.less(30) } else { price }
}

impl Request {
    #[must_use]
    pub fn new(id: RequestId, asked: u32, price: Money, shared: bool) -> Self {
        let state = State::Open;
        Self {
            id,
            price,
            shared,
            asked,
            state,
        }
    }

    /// # Errors
    /// If somebody was faster, or the guest does not want it any more.
    pub fn accept(
        &mut self,
        driver: DriverId,
        promised: u32,
    ) -> Result<RequestAccepted, NotPossible> {
        if self.state != State::Open {
            return Err(NotPossible("somebody was faster, or the guest has gone"));
        }
        self.state = State::Accepted { driver, promised };
        let (request, shared) = (self.id, self.shared);
        Ok(RequestAccepted {
            request,
            driver,
            shared,
        })
    }

    #[must_use]
    pub fn driver(&self) -> Option<DriverId> {
        match self.state {
            State::Accepted { driver, .. } => Some(driver),
            State::Open | State::Cancelled => None,
        }
    }

    /// The driver cannot come after all. Who else can?
    pub fn reopen(&mut self) {
        self.state = State::Open;
    }

    /// # Errors
    /// If the guest has already cancelled.
    pub fn cancel(&mut self, now: u32) -> Result<RequestCancelled, NotPossible> {
        let (driver, late) = match self.state {
            State::Cancelled => return Err(NotPossible("already cancelled")),
            State::Open => (None, false),
            State::Accepted { driver, promised } => {
                let late = now > self.asked + FREE && now <= promised + PATIENCE;
                (Some(driver), late)
            }
        };
        self.state = State::Cancelled;
        Ok(RequestCancelled {
            request: self.id,
            driver,
            late,
        })
    }
}
