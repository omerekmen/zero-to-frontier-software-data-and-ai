//! Three changes of the tables, and three new programs. In how many orders can one do this, and in
//! how many of them does everything stay right?
//!
//! After every step, all programs that are open write something, and all of them read everything
//! that was ever written. Every order begins with tables of its own.

use sqlx::{Connection, PgConnection, query, raw_sql};
use stairs::{Program, lead};
use std::collections::BTreeMap;
use std::env;
use std::fmt::{self, Display, Formatter};

/// How bad is it?
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum Grade {
    Right,
    Fails,
    Wrong,
}

impl Display for Grade {
    fn fmt(&self, f: &mut Formatter<'_>) -> fmt::Result {
        f.pad(match self {
            Self::Right => "right",
            Self::Fails => "an error",
            Self::Wrong => "a wrong answer",
        })
    }
}

/// One evening: a line to tables of its own, and everything that was written so far.
struct Evening {
    line: PgConnection,
    written: Vec<i32>,
}

impl Evening {
    /// As it is today, and program A has already written something.
    async fn begin(address: &str) -> Result<Self, Box<dyn std::error::Error>> {
        let mut line = PgConnection::connect(address).await?;
        // the names of our tables lead into a room of our own, and it is gone when we hang up
        raw_sql("SET search_path TO pg_temp").execute(&mut line).await?;
        lead(&mut line, 1).await?;
        query("INSERT INTO couriers VALUES ('Rui', '1'), ('Inês', '2')").execute(&mut line).await?;
        Program::A.write(&mut line, 1).await?;
        Ok(Self { line, written: vec![1] })
    }

    /// Everybody who is open writes something, and then everybody reads everything.
    async fn look(&mut self, open: &[Program]) -> Grade {
        let mut grade = Grade::Right;
        for program in open {
            let thing = i32::try_from(self.written.len()).unwrap_or(i32::MAX) + 1;
            match program.write(&mut self.line, thing).await {
                Ok(()) => self.written.push(thing),
                Err(_) => grade = grade.max(Grade::Fails),
            }
        }
        for program in open {
            for &thing in &self.written {
                let found = match program.read(&mut self.line, thing).await {
                    Ok(Some(name)) if name == "Rui" => Grade::Right,
                    Ok(_) => Grade::Wrong,
                    Err(_) => Grade::Fails,
                };
                grade = grade.max(found);
            }
        }
        grade
    }
}

/// All orders of three changes of the tables (`t`) and three new programs (`p`).
fn orders() -> Vec<String> {
    let mut all = vec![String::new()];
    for _ in 0..6 {
        let longer = all.iter().flat_map(|order| ["t", "p"].map(|step| format!("{order}{step}")));
        all = longer
            .filter(|order| ["t", "p"].iter().all(|s| order.matches(s).count() <= 3))
            .collect();
    }
    all
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let address = format!("postgres://rides@localhost/postgres?host={}", env::var("SHELF")?);

    println!("one program alone, and these tables:");
    println!("{:9}{:>16}{:>16}{:>16}{:>16}", "", "1", "2", "3", "4");
    for program in Program::ALL {
        print!("program {program:?}");
        for state in 1..=4 {
            let mut evening = Evening::begin(&address).await?;
            for step in 2..=state {
                lead(&mut evening.line, step).await?;
            }
            print!("{:>16}", evening.look(&[program]).await.to_string());
        }
        println!();
    }

    println!("\nall orders of three changes (t) and three new programs (p):");
    let mut counted = BTreeMap::<Grade, u32>::new();
    for order in orders() {
        let mut evening = Evening::begin(&address).await?;
        let (mut state, mut program, mut story) = (1, 0, vec![]);
        for step in order.chars() {
            if step == 't' {
                state += 1;
                lead(&mut evening.line, state).await?;
            } else {
                let both = &Program::ALL[program..=program + 1]; // for a while, both are open
                story.push((both, state, evening.look(both).await));
                program += 1;
            }
            let one = &Program::ALL[program..=program];
            story.push((one, state, evening.look(one).await));
        }
        let worst = story.iter().map(|&(.., grade)| grade).max().unwrap_or(Grade::Right);
        *counted.entry(worst).or_default() += 1;
        let first = story.iter().find(|&&(.., grade)| grade != Grade::Right);
        let first = first.map(|(open, state, grade)| {
            let open: Vec<_> = open.iter().map(|program| format!("{program:?}")).collect();
            format!("begins with {grade}: {} on {state}", open.join(" and "))
        });
        println!("  {order}  {worst:15}{}", first.unwrap_or_default());
    }
    for (grade, count) in counted {
        println!("{count:4} orders: {grade}");
    }

    print!("\na second Rui:");
    let mut evening = Evening::begin(&address).await?;
    for state in 1..=4 {
        lead(&mut evening.line, state).await?;
        let second = "INSERT INTO couriers (courier, phone) VALUES ('Rui', '3')";
        let known = query(second).execute(&mut evening.line).await;
        print!(" {state} {}", if known.is_ok() { "yes" } else { "no" });
    }
    println!();
    Ok(())
}
