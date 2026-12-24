//! A small web server. It grows around the crate `letters` of chapter 4.8.

pub mod blocking;
pub mod evented;
pub mod events;
pub mod kernel;
pub mod load;
pub mod rides;
pub mod talk;
pub mod visitor;

#[cfg(test)]
mod tests;
