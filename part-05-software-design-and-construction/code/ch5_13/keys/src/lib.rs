//! What the assistant may do alone. Here, the compiler watches over it.
//!
//! Nobody can make a key for himself:
//!
//! ```compile_fail,E0423
//! let key = keys::Key(keys::Wish::Run("git push".into()));
//! ```
//!
//! And no key opens a door twice:
//!
//! ```compile_fail,E0382
//! let key = keys::ask(keys::Wish::Run("pytest".into()), |_| false).unwrap();
//! keys::act(key);
//! keys::act(key);
//! ```

use std::path::{Component, Path};

/// What an assistant can wish for.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Wish {
    /// Read a file of the house.
    Read(String),
    /// Change a file of the house.
    Change(String),
    /// Run a command.
    Run(String),
}

/// A key for one single wish. Only `ask` can make one.
#[derive(Debug, PartialEq, Eq)]
pub struct Key(Wish);

/// Why there is no key.
#[derive(Debug, PartialEq, Eq)]
pub enum No {
    /// This is never allowed, and nobody is asked about it.
    Never,
    /// A person was asked, and did not want it.
    NotNow,
}

enum Rule {
    Alone,
    Ask,
    Never,
}

fn rule(wish: &Wish) -> Rule {
    match wish {
        Wish::Read(file) | Wish::Change(file) if !inside(file) => Rule::Never,
        Wish::Read(file) if file.starts_with("secrets/") => Rule::Never,
        Wish::Read(_) => Rule::Alone,
        Wish::Change(file) if file.starts_with("nights/") => Rule::Never,
        Wish::Change(file) if file.starts_with("tests/") => Rule::Ask,
        Wish::Change(_) => Rule::Alone,
        Wish::Run(line) if matches!(line.as_str(), "pytest" | "git diff") => Rule::Alone,
        Wish::Run(_) => Rule::Ask,
    }
}

/// No way that leads out of the house, and none that begins somewhere else.
fn inside(file: &str) -> bool {
    Path::new(file)
        .components()
        .all(|part| matches!(part, Component::Normal(_)))
}

/// The only way to a key. The person is only asked if there is something to decide.
///
/// # Errors
///
/// If the wish is never allowed, or if the person says no.
pub fn ask(wish: Wish, person: impl FnOnce(&Wish) -> bool) -> Result<Key, No> {
    match rule(&wish) {
        Rule::Alone => Ok(Key(wish)),
        Rule::Ask if person(&wish) => Ok(Key(wish)),
        Rule::Ask => Err(No::NotNow),
        Rule::Never => Err(No::Never),
    }
}

/// Here, something really happens. Afterwards, the key is gone.
pub fn act(key: Key) -> String {
    match key.0 {
        Wish::Read(file) => format!("I have read {file}"),
        Wish::Change(file) => format!("I have changed {file}"),
        Wish::Run(line) => format!("I have run {line}"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn nobody(wish: &Wish) -> bool {
        panic!("nobody should be asked about {wish:?}")
    }

    #[test]
    fn it_reads_and_changes_alone() {
        let key = ask(Wish::Change("src/fee.py".into()), nobody);
        assert_eq!(key.map(act), Ok("I have changed src/fee.py".into()));
    }

    #[test]
    fn a_person_decides_about_the_tests() {
        let wish = Wish::Change("tests/test_fee.py".into());
        assert_eq!(ask(wish.clone(), |_| false), Err(No::NotNow));
        assert!(ask(wish, |_| true).is_ok());
    }

    #[test]
    fn some_doors_have_no_key() {
        for file in [
            "secrets/bank.key",
            "src/../secrets/bank.key",
            "/etc/passwd",
            "../lena/diary.txt",
        ] {
            assert_eq!(
                ask(Wish::Read(file.into()), nobody),
                Err(No::Never),
                "{file}"
            );
        }
        assert_eq!(
            ask(Wish::Change("nights/1.txt".into()), nobody),
            Err(No::Never)
        );
    }

    #[test]
    fn what_nobody_has_thought_of_is_a_question() {
        let mut asked = false;
        let key = ask(Wish::Run("git push".into()), |_| {
            asked = true;
            false
        });
        assert_eq!((key, asked), (Err(No::NotNow), true));
    }
}
