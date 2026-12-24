//! State. Free to change: what the same button does, now and later.

#[derive(Clone, Copy)]
enum State {
    Dry,
    Ready,
}

#[derive(Clone, Copy)]
enum Action {
    Button,
    Water,
}

fn next(state: State, action: Action) -> (State, &'static str) {
    match (state, action) {
        (State::Dry, Action::Button) => (State::Dry, "please fill in water"),
        (State::Dry, Action::Water) => (State::Ready, "thank you"),
        (State::Ready, Action::Button) => (State::Dry, "one coffee"),
        (State::Ready, Action::Water) => (State::Ready, "it is full"),
    }
}

pub fn show() -> Vec<String> {
    let mut state = State::Dry;
    let mut lines = Vec::new();
    for action in [Action::Button, Action::Water, Action::Button, Action::Button] {
        let answer;
        (state, answer) = next(state, action);
        let name = if matches!(action, Action::Button) { "button" } else { "water" };
        lines.push(format!("{name}: {answer}"));
    }
    lines
}
