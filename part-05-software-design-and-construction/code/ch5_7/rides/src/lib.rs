//! Three contexts, and an office that carries the news from one to the next.
//! Every context is a module. Outside of it, nobody sees more than what is `pub`.

pub mod billing;
pub mod booking;
pub mod driving;
pub mod money;
pub mod office;

/// A rule says no, and tells you why.
#[derive(Debug, PartialEq, Eq)]
pub struct NotPossible(pub &'static str);
