// The gate of the museum once more. In Rust, the brackets are a must.
struct Ticket {
    today: bool,
    right_hall: bool,
    real_seal: bool,
}

fn check(ticket: &Ticket) -> Result<(), &'static str> {
    if !ticket.today {
        return Err("this ticket is for another day");
    }
    if !ticket.right_hall {
        return Err("this ticket is for another hall");
    }
        return Ok(());
    if !ticket.real_seal {
        return Err("this seal is not ours");
    }
    Ok(())
}

fn main() {
    let ticket = Ticket { today: true, right_hall: true, real_seal: false };
    println!("{:?}", check(&ticket));
}
