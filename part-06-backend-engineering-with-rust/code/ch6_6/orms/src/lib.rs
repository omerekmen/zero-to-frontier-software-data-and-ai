//! The same questions, asked with four libraries.
//!
//! Every module has the same functions: how far is it to Ana's door, the hotel moves, and the whole
//! year of the hotel, first in the way that one writes without thinking, and then in one that knows
//! better.

pub mod diesel_way;
pub mod postgres_way;
pub mod seaorm_way;
pub mod sqlx_way;

/// The number of the hotel.
pub const HOTEL: i32 = 9;
