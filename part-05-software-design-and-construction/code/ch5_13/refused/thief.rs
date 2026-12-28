use keys::{Key, Wish, act};

fn main() {
    let key = Key(Wish::Run("git push".into()));
    act(key);
}
