//! Exact answers from a Bayesian network by variable elimination.

use std::{collections::BTreeSet, fs, io, path::Path};

/// A table with one axis per variable; the last axis moves fastest.
#[derive(Clone, Debug, PartialEq)]
pub struct Table {
    pub names: Vec<usize>,
    pub values: Vec<f64>,
}

/// The joint probability is the product of one table p(child | parents) per variable, in
/// which the child is the last axis.
#[derive(Clone, Debug)]
pub struct Network {
    pub sizes: Vec<usize>,
    pub tables: Vec<Table>,
}

impl Network {
    /// Reads one line per variable: the number of states; the parents; the table.
    pub fn read(path: impl AsRef<Path>) -> io::Result<Self> {
        fn list<T: std::str::FromStr<Err: std::error::Error + Send + Sync + 'static>>(
            text: &str,
        ) -> io::Result<Vec<T>> {
            let parts = text.split(',').filter(|t| !t.is_empty()).map(str::parse);
            parts.collect::<Result<_, _>>().map_err(io::Error::other)
        }
        let (mut sizes, mut tables) = (vec![], vec![]);
        for (child, line) in fs::read_to_string(path)?.lines().enumerate() {
            let mut fields = line.split(';');
            let mut next = || fields.next().ok_or(io::ErrorKind::InvalidData);
            sizes.extend(list::<usize>(next()?)?);
            let mut names = list(next()?)?;
            names.push(child);
            let values = list(next()?)?;
            tables.push(Table { names, values });
        }
        Ok(Self { sizes, tables })
    }

    /// Calls `f(i, value)` for every cell `i` of a larger table over `names`.
    fn spread(&self, table: &Table, names: &[usize], mut f: impl FnMut(usize, f64)) {
        let mut strides = vec![0; names.len()];
        let mut stride = 1;
        for &name in table.names.iter().rev() {
            if let Some(axis) = names.iter().position(|&n| n == name) {
                strides[axis] = stride;
            }
            stride *= self.sizes[name];
        }
        let cells = names.iter().map(|&n| self.sizes[n]).product();
        let (mut state, mut at) = (vec![0; names.len()], 0);
        for i in 0..cells {
            f(i, table.values[at]);
            for axis in (0..names.len()).rev() {
                state[axis] += 1;
                at += strides[axis];
                if state[axis] < self.sizes[names[axis]] {
                    break;
                }
                at -= strides[axis] * state[axis];
                state[axis] = 0;
            }
        }
    }

    /// The part of the table that agrees with what was seen.
    fn given(&self, table: &Table, seen: &[(usize, usize)]) -> Table {
        let state = |name| seen.iter().find(|&&(n, _)| n == name).map(|&(_, s)| s);
        let keep = table.names.iter().copied();
        let names: Vec<usize> = keep.filter(|&n| state(n).is_none()).collect();
        let (mut stride, mut first) = (1, 0);
        for &name in table.names.iter().rev() {
            first += state(name).unwrap_or(0) * stride;
            stride *= self.sizes[name];
        }
        let shifted = Table {
            names: table.names.clone(),
            values: table.values[first..].to_vec(),
        };
        let mut values = vec![];
        self.spread(&shifted, &names, |_, value| values.push(value));
        Table { names, values }
    }

    /// The product of the tables, with the variable `last` summed out.
    fn multiply(&self, tables: &[Table], last: Option<usize>) -> Table {
        let all: BTreeSet<usize> = tables.iter().flat_map(|t| t.names.clone()).collect();
        let mut names: Vec<usize> = all.into_iter().filter(|&n| Some(n) != last).collect();
        names.extend(last);
        let cells = names.iter().map(|&n| self.sizes[n]).product();
        let mut values = vec![1.0; cells];
        for table in tables {
            self.spread(table, &names, |i, value| values[i] *= value);
        }
        if let Some(name) = last {
            names.pop();
            let runs = values.chunks_exact(self.sizes[name]);
            values = runs.map(|run| run.iter().sum()).collect();
        }
        Table { names, values }
    }

    /// p(target | seen), where `seen` holds pairs of a variable and its state.
    pub fn ask(&self, target: usize, seen: &[(usize, usize)]) -> Vec<f64> {
        let known: BTreeSet<usize> = seen.iter().map(|&(n, _)| n).chain([target]).collect();
        let (mut needed, mut todo) = (known.clone(), Vec::from_iter(known.clone()));
        while let Some(name) = todo.pop() {
            for &parent in &self.tables[name].names {
                if needed.insert(parent) {
                    todo.push(parent);
                }
            }
        }
        let parts = needed.iter().map(|&n| self.given(&self.tables[n], seen));
        let mut tables: Vec<Table> = parts.collect();
        let mut hidden: BTreeSet<usize> = needed.difference(&known).copied().collect();
        let cost = |name: usize, tables: &[Table]| -> f64 {
            let touching = tables.iter().filter(|t| t.names.contains(&name));
            let joined: BTreeSet<usize> = touching.flat_map(|t| t.names.clone()).collect();
            joined.iter().map(|&n| self.sizes[n] as f64).product()
        };
        while let Some(&name) = hidden
            .iter()
            .min_by(|&&a, &&b| cost(a, &tables).total_cmp(&cost(b, &tables)))
        {
            hidden.remove(&name);
            let (touching, rest): (Vec<Table>, Vec<Table>) =
                tables.into_iter().partition(|t| t.names.contains(&name));
            tables = rest;
            tables.push(self.multiply(&touching, Some(name)));
        }
        let answer = self.multiply(&tables, None).values;
        let total: f64 = answer.iter().sum();
        answer.iter().map(|p| p / total).collect()
    }
}
