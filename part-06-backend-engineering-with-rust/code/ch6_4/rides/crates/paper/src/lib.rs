//! The paper: what we have promised, written down so that a machine can read it.
//!
//! Nobody writes it by hand. It comes out of the same lines from which the types come, and out of
//! the signatures of the handlers. So it cannot say anything else than the house does.

mod answer;
mod book;
mod page;
mod problem;
mod promise;
mod question;

pub use answer::Letters;
pub use book::Book;
pub use page::{Asks, Gives, Page, Told};
pub use problem::{Problem, Reason, Refusal, Wrong, refuse};
pub use promise::{Drawing, Names, Question, Shape, Wanted, drawn};
pub use question::{Asked, Body, Fields};
pub use rules::{Field, Reader};
pub use serde_json::Value;
