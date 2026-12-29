//! Nobody writes over anything. A change makes a new version, and the old one stays, as long as
//! somebody can still need it.

use std::collections::{BTreeMap, BTreeSet};
use std::ops::RangeInclusive;

/// A few changes that belong together. The number says who has begun first, and nothing else.
pub type Transaction = u32;

/// How much does somebody want to be protected from all others?
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Level {
    /// Every question sees what is true when it begins.
    ReadCommitted,
    /// All questions see what was true at the first one.
    RepeatableRead,
    /// The same, and in the end, it is as if we had come one after the other.
    Serializable,
}

/// Why somebody has to begin again.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Why {
    /// Somebody has changed the same row, and he was faster.
    Faster,
    /// Everybody waits for somebody else, and it goes round in a circle.
    Circle,
    /// There is no order in which all of this could have happened.
    NoOrder,
    /// This name is taken.
    Taken,
}

/// Is it done, or do we have to wait until somebody else has finished?
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Step {
    /// It is done.
    Done,
    /// He was here first. Ask again when he has finished.
    WaitFor(Transaction),
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum State {
    Open,
    Committed,
    Undone,
}

/// One version of a row. In PostgreSQL, the last two are called `xmin` and `xmax`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Version {
    /// What stands there?
    pub value: i64,
    /// Who has written it?
    pub born: Transaction,
    /// Who has replaced it?
    pub gone: Option<Transaction>,
}

/// Who had finished when this picture was taken? Everybody below `next` who was not open.
#[derive(Debug, Clone)]
struct Snapshot {
    next: Transaction,
    open: BTreeSet<Transaction>,
}

impl Snapshot {
    fn had_finished(&self, other: Transaction) -> bool {
        other < self.next && !self.open.contains(&other)
    }
}

#[derive(Debug)]
struct Life {
    level: Level,
    state: State,
    snapshot: Option<Snapshot>,
    waits_for: Option<Transaction>,
    /// Only for `Serializable`: what has it looked at, and who has to stand where?
    looked_at: Vec<RangeInclusive<u32>>,
    somebody_before: bool,
    somebody_after: bool,
}

/// All rows, with all of their versions, and everybody who has ever begun something.
#[derive(Debug, Default)]
pub struct Store {
    rows: BTreeMap<u32, Vec<Version>>,
    lives: Vec<Life>,
}

impl Store {
    /// Somebody begins.
    pub fn begin(&mut self, level: Level) -> Transaction {
        self.lives.push(Life {
            level,
            state: State::Open,
            snapshot: None,
            waits_for: None,
            looked_at: vec![],
            somebody_before: false,
            somebody_after: false,
        });
        self.next() - 1
    }

    fn next(&self) -> Transaction {
        self.lives.len() as Transaction
    }

    fn life(&mut self, who: Transaction) -> &mut Life {
        &mut self.lives[who as usize]
    }

    fn state(&self, who: Transaction) -> State {
        self.lives[who as usize].state
    }

    /// The picture that he looks at. With `ReadCommitted`, there is a new one for every question.
    fn picture(&mut self, me: Transaction) -> Snapshot {
        let open = (0..self.next()).filter(|who| self.state(*who) == State::Open);
        let now = Snapshot { next: self.next(), open: open.collect() };
        let life = self.life(me);
        if life.level == Level::ReadCommitted {
            life.snapshot = None;
        }
        life.snapshot.get_or_insert(now).clone()
    }

    /// Has this happened, as far as I can see?
    fn sees(&self, me: Transaction, picture: &Snapshot, other: Transaction) -> bool {
        other == me || (picture.had_finished(other) && self.state(other) == State::Committed)
    }

    /// The one rule of this file: I see a version if I see its birth, and not its end.
    fn is_there(&self, me: Transaction, picture: &Snapshot, version: &Version) -> bool {
        self.sees(me, picture, version.born)
            && !version.gone.is_some_and(|gone| self.sees(me, picture, gone))
    }

    /// Looks at all rows with these names. It never waits, and nobody has to wait for it.
    ///
    /// # Errors
    /// [`Why::NoOrder`], and only with [`Level::Serializable`].
    pub fn look(
        &mut self,
        me: Transaction,
        names: RangeInclusive<u32>,
    ) -> Result<Vec<(u32, i64)>, Why> {
        let picture = self.picture(me);
        let mut seen = vec![];
        let mut others = BTreeSet::new();
        for (&name, versions) in self.rows.range(names.clone()) {
            for version in versions {
                if self.is_there(me, &picture, version) {
                    seen.push((name, version.value));
                }
                let authors = [Some(version.born), version.gone];
                others.extend(authors.into_iter().flatten());
            }
        }
        self.life(me).looked_at.push(names);
        for other in others {
            self.stands_before(me, other, me)?; // I have not seen what he has changed
        }
        Ok(seen)
    }

    /// Changes one row. `change` gets what stands there, and says what shall stand there now.
    ///
    /// # Errors
    /// [`Why::Faster`], [`Why::Circle`] or [`Why::NoOrder`]. Then nothing of it has happened.
    pub fn change(
        &mut self,
        me: Transaction,
        name: u32,
        change: impl Fn(i64) -> i64,
    ) -> Result<Step, Why> {
        let picture = self.picture(me);
        let versions = self.rows.get(&name).map_or(&[][..], Vec::as_slice);
        let Some(at) = versions.iter().position(|old| self.is_there(me, &picture, old)) else {
            return Ok(Step::Done); // there is no such row
        };
        let old = versions[at];
        if let Some(other) = old.gone.filter(|other| *other != me) {
            match self.state(other) {
                State::Open => return self.wait(me, other),
                State::Committed => return self.refuse(me, Why::Faster),
                State::Undone => {} // he has changed his mind, and nothing has happened
            }
        }
        let new = Version { value: change(old.value), born: me, gone: None };
        let versions = self.rows.entry(name).or_default();
        versions[at].gone = Some(me);
        versions.push(new);
        self.everybody_who_has_looked(me, name)
    }

    /// Puts in a new row.
    ///
    /// # Errors
    /// [`Why::Taken`] if there is one with this name, and all others from [`Store::change`].
    pub fn put(&mut self, me: Transaction, name: u32, value: i64) -> Result<Step, Why> {
        self.picture(me);
        for version in self.rows.get(&name).cloned().unwrap_or_default() {
            let (born, gone) = (version.born, version.gone.map(|gone| self.state(gone)));
            match (self.state(born), gone) {
                (State::Undone, _) | (_, Some(State::Committed)) => {}
                (State::Open, _) if born != me => return self.wait(me, born),
                _ => return self.refuse(me, Why::Taken),
            }
        }
        self.rows.entry(name).or_default().push(Version { value, born: me, gone: None });
        self.everybody_who_has_looked(me, name)
    }

    /// Now it has happened, all of it at once. For everybody else, it is one moment.
    ///
    /// # Errors
    /// [`Why::NoOrder`], and only with [`Level::Serializable`].
    pub fn commit(&mut self, me: Transaction) -> Result<(), Why> {
        if self.lives[me as usize].is_in_the_middle() {
            return self.refuse(me, Why::NoOrder);
        }
        self.life(me).state = State::Committed;
        Ok(())
    }

    /// It has never happened. We do not have to clean anything up.
    pub fn undo(&mut self, me: Transaction) {
        let life = self.life(me);
        (life.state, life.waits_for) = (State::Undone, None);
    }

    fn refuse<T>(&mut self, me: Transaction, why: Why) -> Result<T, Why> {
        self.undo(me);
        Err(why)
    }

    /// Before I wait for him, I go along the chain: for whom does he wait, and for whom does this one?
    fn wait(&mut self, me: Transaction, other: Transaction) -> Result<Step, Why> {
        self.life(me).waits_for = Some(other);
        let mut next = Some(other);
        while let Some(who) = next.filter(|who| self.state(*who) == State::Open) {
            if who == me {
                return self.refuse(me, Why::Circle);
            }
            next = self.lives[who as usize].waits_for;
        }
        Ok(Step::WaitFor(other))
    }

    /// I have changed something. Who has looked at this place, and does not know it?
    fn everybody_who_has_looked(&mut self, me: Transaction, name: u32) -> Result<Step, Why> {
        self.life(me).waits_for = None;
        for other in 0..self.next() {
            let looked_at = &self.lives[other as usize].looked_at;
            if looked_at.iter().any(|names| names.contains(&name)) {
                self.stands_before(other, me, me)?;
            }
        }
        Ok(Step::Done)
    }

    /// `first` has not seen what `second` has changed. So in every order, he has to stand before
    /// him. One such pair is fine. But somebody in the middle of two pairs can close a circle.
    fn stands_before(
        &mut self,
        first: Transaction,
        second: Transaction,
        me: Transaction,
    ) -> Result<(), Why> {
        let serial = |who: Transaction| self.lives[who as usize].level == Level::Serializable;
        let alive = |who: Transaction| self.state(who) != State::Undone;
        let knows = |one: Transaction, other: Transaction| {
            let picture = self.lives[one as usize].snapshot.as_ref();
            picture.is_none_or(|picture| picture.had_finished(other))
        };
        let both = [first, second];
        if first == second || !both.iter().all(|who| serial(*who) && alive(*who)) {
            return Ok(());
        }
        if knows(first, second) || knows(second, first) {
            return Ok(()); // one of them came after the other, and there is no question
        }
        self.life(first).somebody_after = true;
        self.life(second).somebody_before = true;
        for who in both {
            let life = &self.lives[who as usize];
            if life.is_in_the_middle() && (who == me || life.state == State::Committed) {
                return self.refuse(me, Why::NoOrder);
            }
        }
        Ok(())
    }

    /// Throws away every version that nobody can see any more, and says how many there were.
    pub fn sweep(&mut self) -> usize {
        let open = |life: &&Life| life.state == State::Open;
        let pictures = self.lives.iter().filter(open).filter_map(|life| life.snapshot.as_ref());
        let pictures: Vec<Snapshot> = pictures.cloned().collect();
        let states: Vec<State> = self.lives.iter().map(|life| life.state).collect();
        let state = |who: Transaction| states[who as usize];
        let mut thrown_away = 0;
        for versions in self.rows.values_mut() {
            let before = versions.len();
            versions.retain(|version| {
                let old = version.gone.is_some_and(|gone| {
                    state(gone) == State::Committed
                        && pictures.iter().all(|picture| picture.had_finished(gone))
                });
                !old && state(version.born) != State::Undone
            });
            thrown_away += before - versions.len();
        }
        thrown_away
    }

    /// All versions of a row, also those that nobody can see any more.
    #[must_use]
    pub fn versions(&self, name: u32) -> &[Version] {
        self.rows.get(&name).map_or(&[], Vec::as_slice)
    }
}

impl Life {
    /// One has to stand before it, and it has to stand before another one.
    fn is_in_the_middle(&self) -> bool {
        self.somebody_before && self.somebody_after
    }
}

#[cfg(test)]
mod tests {
    use super::{Level, Step, Store, Version, Why};
    use Level::{ReadCommitted, RepeatableRead, Serializable};

    /// A store with one row, called 1, with 100 in it.
    fn hundred() -> Store {
        let mut store = Store::default();
        let first = store.begin(ReadCommitted);
        store.put(first, 1, 100).unwrap();
        store.commit(first).unwrap();
        store
    }

    #[test]
    fn nobody_sees_what_is_not_finished() {
        for level in [ReadCommitted, RepeatableRead, Serializable] {
            let mut store = hundred();
            let (rui, ines) = (store.begin(level), store.begin(level));
            store.change(rui, 1, |old| old + 30).unwrap();
            assert_eq!(store.look(rui, 1..=1).unwrap(), [(1, 130)]);
            assert_eq!(store.look(ines, 1..=1).unwrap(), [(1, 100)]);
        }
    }

    #[test]
    fn only_a_new_picture_shows_what_is_new() {
        for (level, later) in [(ReadCommitted, 130), (RepeatableRead, 100), (Serializable, 100)] {
            let mut store = hundred();
            let (rui, ines) = (store.begin(level), store.begin(level));
            store.look(ines, 1..=1).unwrap();
            store.change(rui, 1, |old| old + 30).unwrap();
            store.commit(rui).unwrap();
            assert_eq!(store.look(ines, 1..=1).unwrap(), [(1, later)]);
        }
    }

    #[test]
    fn whoever_wants_the_same_row_has_to_wait() {
        let mut store = hundred();
        let (rui, ines) = (store.begin(ReadCommitted), store.begin(ReadCommitted));
        store.change(rui, 1, |old| old + 30).unwrap();
        assert_eq!(store.change(ines, 1, |old| old + 50), Ok(Step::WaitFor(rui)));
        store.commit(rui).unwrap();
        assert_eq!(store.change(ines, 1, |old| old + 50), Ok(Step::Done));
        assert_eq!(store.look(ines, 1..=1).unwrap(), [(1, 180)]);
    }

    #[test]
    fn an_old_picture_may_not_change_a_new_row() {
        let mut store = hundred();
        let (rui, ines) = (store.begin(RepeatableRead), store.begin(RepeatableRead));
        store.look(ines, 1..=1).unwrap();
        store.change(rui, 1, |old| old + 30).unwrap();
        store.commit(rui).unwrap();
        assert_eq!(store.change(ines, 1, |old| old + 50), Err(Why::Faster));
    }

    #[test]
    fn if_it_never_happened_the_old_version_is_still_there() {
        let mut store = hundred();
        let rui = store.begin(ReadCommitted);
        store.change(rui, 1, |old| old + 30).unwrap();
        store.undo(rui);
        let ines = store.begin(ReadCommitted);
        assert_eq!(store.look(ines, 1..=1).unwrap(), [(1, 100)]);
        assert_eq!(store.change(ines, 1, |old| old + 50), Ok(Step::Done));
        assert_eq!(store.look(ines, 1..=1).unwrap(), [(1, 150)]);
    }

    #[test]
    fn a_circle_of_waiting_is_noticed() {
        let mut store = hundred();
        let first = store.begin(ReadCommitted);
        store.put(first, 2, 100).unwrap();
        store.commit(first).unwrap();
        let (rui, ines) = (store.begin(ReadCommitted), store.begin(ReadCommitted));
        store.change(rui, 1, |old| old - 10).unwrap();
        store.change(ines, 2, |old| old - 10).unwrap();
        assert_eq!(store.change(rui, 2, |old| old + 10), Ok(Step::WaitFor(ines)));
        assert_eq!(store.change(ines, 1, |old| old + 10), Err(Why::Circle));
        assert_eq!(store.change(rui, 2, |old| old + 10), Ok(Step::Done));
    }

    #[test]
    fn a_name_can_only_be_taken_once() {
        let mut store = hundred();
        let (rui, ines) = (store.begin(ReadCommitted), store.begin(ReadCommitted));
        assert_eq!(store.put(rui, 7, 1), Ok(Step::Done));
        assert_eq!(store.put(ines, 7, 2), Ok(Step::WaitFor(rui)));
        store.commit(rui).unwrap();
        assert_eq!(store.put(ines, 7, 2), Err(Why::Taken));
    }

    #[test]
    fn an_old_picture_keeps_old_versions_alive() {
        let mut store = hundred();
        let reader = store.begin(RepeatableRead);
        store.look(reader, 1..=1).unwrap();
        for _ in 0..5 {
            let rui = store.begin(ReadCommitted);
            store.change(rui, 1, |old| old + 1).unwrap();
            store.commit(rui).unwrap();
        }
        assert_eq!((store.versions(1).len(), store.sweep()), (6, 0));
        assert_eq!(store.look(reader, 1..=1).unwrap(), [(1, 100)]);
        store.commit(reader).unwrap();
        assert_eq!(store.sweep(), 5);
        assert_eq!(store.versions(1), [Version { value: 105, born: 6, gone: None }]);
    }
}
