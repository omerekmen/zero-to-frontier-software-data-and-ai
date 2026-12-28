use keys::{Wish, act, ask};

fn main() {
    let yes = |_: &Wish| true;
    if let Ok(key) = ask(Wish::Run("git push".into()), yes) {
        act(key);
        act(key);
    }
}
