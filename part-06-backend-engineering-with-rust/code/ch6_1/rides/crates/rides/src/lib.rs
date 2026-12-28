//! Everything that runs behind the wall. This is the only crate that knows all the others.
//!
//! - [`office`] decides: who may have what?
//! - [`server`] answers phones. Somebody is waiting for it.
//! - [`worker`] does what nobody has to wait for.

pub mod office;
pub mod server;
pub mod worker;
