//! A builder: a ride has one thing that must be there, and many that may be there.

#[derive(Debug, Clone, PartialEq)]
pub struct Order {
    from: String,
    to: String,
    seats: u8,
    child_seat: bool,
    note: Option<String>,
}

impl Order {
    /// What must be there is asked for at once.
    pub fn new(from: &str, to: &str) -> Self {
        Order { from: from.into(), to: to.into(), seats: 1, child_seat: false, note: None }
    }

    pub fn seats(self, seats: u8) -> Self {
        Order { seats, ..self }
    }

    pub fn child_seat(self) -> Self {
        Order { child_seat: true, ..self }
    }

    pub fn note(self, text: &str) -> Self {
        Order { note: Some(text.into()), ..self }
    }

    pub fn text(&self) -> String {
        let seat = if self.child_seat { ", with a child seat" } else { "" };
        let note = self.note.as_deref().map_or(String::new(), |note| format!(" ({note})"));
        format!("{} to {}, {} seats{seat}{note}", self.from, self.to, self.seats)
    }
}
