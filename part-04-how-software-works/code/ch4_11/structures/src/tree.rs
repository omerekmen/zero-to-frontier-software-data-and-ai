//! A B-tree. Every node holds many keys in order, and between them the ways further down.

/// A map in order. No node holds more than `MOST` keys.
pub struct Tree<K, V, const MOST: usize = 11> {
    root: Node<K, V>,
    len: usize,
}

struct Node<K, V> {
    keys: Vec<K>,
    values: Vec<V>,
    below: Vec<Node<K, V>>, // empty at the bottom, otherwise one more than there are keys
}

impl<K, V> Node<K, V> {
    fn new() -> Self {
        Self { keys: Vec::new(), values: Vec::new(), below: Vec::new() }
    }

    /// The node below has become too large. It is cut in two, and its middle key comes up.
    fn split(&mut self, place: usize) {
        let left = &mut self.below[place];
        let middle = left.keys.len() / 2;
        let right = Self {
            keys: left.keys.split_off(middle + 1),
            values: left.values.split_off(middle + 1),
            below: left.below.split_off(left.below.len().min(middle + 1)),
        };
        self.keys.insert(place, left.keys.pop().expect("the middle one"));
        self.values.insert(place, left.values.pop().expect("and its value"));
        self.below.insert(place + 1, right);
    }
}

impl<K, V, const MOST: usize> Default for Tree<K, V, MOST> {
    fn default() -> Self {
        Self { root: Node::new(), len: 0 }
    }
}

impl<K: Ord, V, const MOST: usize> Tree<K, V, MOST> {
    pub fn len(&self) -> usize {
        self.len
    }

    pub fn is_empty(&self) -> bool {
        self.len == 0
    }

    pub fn get(&self, key: &K) -> Option<&V> {
        let mut node = &self.root;
        loop {
            match node.keys.binary_search(key) {
                Ok(place) => return Some(&node.values[place]),
                Err(place) => node = node.below.get(place)?, // between two keys, one step down
            }
        }
    }

    pub fn insert(&mut self, key: K, value: V) -> Option<V> {
        let old = Self::insert_below(&mut self.root, key, value);
        if self.root.keys.len() > MOST {
            // The only place where the tree grows higher, and it grows for all leaves at once.
            let old_root = std::mem::replace(&mut self.root, Node::new());
            self.root.below.push(old_root);
            self.root.split(0);
        }
        self.len += usize::from(old.is_none());
        old
    }

    fn insert_below(node: &mut Node<K, V>, key: K, value: V) -> Option<V> {
        match node.keys.binary_search(&key) {
            Ok(place) => Some(std::mem::replace(&mut node.values[place], value)),
            Err(place) if node.below.is_empty() => {
                node.keys.insert(place, key);
                node.values.insert(place, value);
                None
            }
            Err(place) => {
                let old = Self::insert_below(&mut node.below[place], key, value);
                if node.below[place].keys.len() > MOST {
                    node.split(place);
                }
                old
            }
        }
    }

    /// Shows everything from the first key up to the last one, in order.
    pub fn between<'a>(&'a self, first: &K, last: &K, show: &mut impl FnMut(&'a K, &'a V)) {
        Self::walk(&self.root, first, last, show);
    }

    fn walk<'a>(node: &'a Node<K, V>, first: &K, last: &K, show: &mut impl FnMut(&'a K, &'a V)) {
        let begin = node.keys.partition_point(|key| key < first);
        for place in begin..=node.keys.len() {
            if let Some(below) = node.below.get(place) {
                Self::walk(below, first, last, show);
            }
            match node.keys.get(place) {
                Some(key) if key <= last => show(key, &node.values[place]),
                _ => return,
            }
        }
    }

    /// The number of steps from the top to the bottom.
    pub fn depth(&self) -> usize {
        std::iter::successors(Some(&self.root), |node| node.below.first()).count()
    }
}
