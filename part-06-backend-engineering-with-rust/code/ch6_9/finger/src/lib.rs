//! Invented fingers, and how a phone recognises one of them.
//!
//! The lines on a finger end somewhere, or split in two. These places are called minutiae. Here, a
//! finger is nothing but about sixty such places, each of them with a direction. A sensor sees only
//! a piece of it, a little turned and shifted, and with mistakes. All lengths are millimetres.

use std::f64::consts::{PI, TAU};

/// Dice that always fall in the same way (`SplitMix64`).
#[derive(Debug, Clone)]
pub struct Dice(pub u64);

impl Dice {
    /// A number from 0 up to 1.
    pub fn roll(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut mix = self.0;
        mix = (mix ^ (mix >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        mix = (mix ^ (mix >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        ((mix ^ (mix >> 31)) >> 11) as f64 / (1u64 << 53) as f64
    }

    /// Around zero, and rarely farther away than two times `wide`.
    pub fn around(&mut self, wide: f64) -> f64 {
        let far = (-2.0 * (1.0 - self.roll()).ln()).sqrt();
        wide * far * (TAU * self.roll()).cos()
    }
}

/// A place where a line ends or splits, and the direction of the line there.
#[derive(Debug, Clone, Copy)]
pub struct Point {
    /// To the right.
    pub x: f64,
    /// Upwards.
    pub y: f64,
    /// The direction, from 0 up to a whole turn.
    pub way: f64,
}

/// A turn, and then a shift.
#[derive(Debug, Clone, Copy)]
struct Move {
    turn: f64,
    sin_cos: (f64, f64),
    by: (f64, f64),
}

impl Move {
    fn new(turn: f64, by: (f64, f64)) -> Self {
        Self { turn, sin_cos: turn.sin_cos(), by }
    }

    /// The one with which `here` comes to lie on `there`, and looks into the same direction.
    fn between(here: Point, there: Point) -> Self {
        let turned = Self::new(turned(there.way, here.way), (0.0, 0.0));
        let at = turned.of(here);
        Self { by: (there.x - at.x, there.y - at.y), ..turned }
    }

    fn of(self, point: Point) -> Point {
        let (sin, cos) = self.sin_cos;
        let (x, y) = (point.x * cos - point.y * sin, point.x * sin + point.y * cos);
        Point { x: x + self.by.0, y: y + self.by.1, way: whole(point.way + self.turn) }
    }
}

/// From 0 up to a whole turn again.
fn whole(way: f64) -> f64 {
    if way < 0.0 {
        way + TAU
    } else if way >= TAU {
        way - TAU
    } else {
        way
    }
}

/// From the second direction to the first one, the short way round.
fn turned(to: f64, from: f64) -> f64 {
    whole(to - from + PI) - PI
}

/// So large is a finger, from its middle to its edge.
const FINGER: (f64, f64) = (8.0, 10.0);
/// So many points stand on one square millimetre.
const DENSE: f64 = 0.25;
/// So far does the sensor see from its middle.
const SENSOR: f64 = 4.5;
/// So near is near enough, and so little may the direction differ (25 degrees).
const NEAR: f64 = 0.5;
const SIMILAR: f64 = 25.0 / 180.0 * PI;
/// Nobody turns his finger farther than this (60 degrees).
const TURNED: f64 = PI / 3.0;

/// A new finger. Around its middle, the lines run in circles, as they do for most people.
pub fn finger(dice: &mut Dice) -> Vec<Point> {
    let many = (DENSE * PI * FINGER.0 * FINGER.1).round() as usize;
    let mut points: Vec<Point> = Vec::with_capacity(many);
    while points.len() < many {
        let (x, y) = (2.0 * dice.roll() - 1.0, 2.0 * dice.roll() - 1.0);
        let (x, y) = (x * FINGER.0, y * FINGER.1);
        let outside = (x / FINGER.0).powi(2) + (y / FINGER.1).powi(2) > 1.0;
        if outside || points.iter().any(|other| (other.x - x).hypot(other.y - y) < 0.8) {
            continue;
        }
        let back = if dice.roll() < 0.5 { 0.0 } else { PI }; // a line can end on both sides
        let way = y.atan2(x) + PI / 2.0 + back + dice.around(0.3);
        points.push(Point { x, y, way: way.rem_euclid(TAU) });
    }
    points
}

/// What the sensor sees when somebody touches it: a piece, shifted and turned, with a few points
/// too many and a few too few.
pub fn touch(finger: &[Point], dice: &mut Dice) -> Vec<Point> {
    let place = Move::new(dice.around(0.26), (dice.around(2.0), dice.around(2.0)));
    let mut seen = Vec::new();
    for point in finger {
        let point = place.of(*point);
        if point.x.hypot(point.y) < SENSOR && dice.roll() < 0.9 {
            let way = (point.way + dice.around(0.15)).rem_euclid(TAU);
            seen.push(Point {
                x: point.x + dice.around(0.15),
                y: point.y + dice.around(0.15),
                way,
            });
        }
    }
    while dice.roll() < 0.6 {
        let (far, side) = (SENSOR * dice.roll().sqrt(), TAU * dice.roll());
        seen.push(Point { x: far * side.cos(), y: far * side.sin(), way: TAU * dice.roll() });
    }
    seen
}

const CELLS: usize = 48;

/// What the phone keeps: a map of the whole finger, put together from many touches. It is sorted
/// into small squares, so that nobody has to look at all points.
#[derive(Debug, Clone)]
pub struct Map {
    points: Vec<Point>,
    cells: Vec<Vec<Point>>,
}

fn cell(x: f64) -> usize {
    ((x / NEAR + CELLS as f64 / 2.0).max(0.0) as usize).min(CELLS - 1)
}

impl Map {
    /// Somebody has touched the sensor again and again, until the phone has seen nearly everything.
    pub fn of(finger: &[Point], dice: &mut Dice) -> Self {
        let mut points = Vec::new();
        for point in finger {
            if dice.roll() < 0.95 {
                let (x, y) = (point.x + dice.around(0.1), point.y + dice.around(0.1));
                points.push(Point { x, y, way: (point.way + dice.around(0.1)).rem_euclid(TAU) });
            }
        }
        let mut cells = vec![Vec::new(); CELLS * CELLS];
        for &point in &points {
            cells[cell(point.x) * CELLS + cell(point.y)].push(point);
        }
        Self { points, cells }
    }

    fn fits(&self, point: Point) -> bool {
        let (right, up) = (cell(point.x), cell(point.y));
        (right.saturating_sub(1)..=(right + 1).min(CELLS - 1)).any(|right| {
            (up.saturating_sub(1)..=(up + 1).min(CELLS - 1)).any(|up| {
                self.cells[right * CELLS + up].iter().any(|ours| {
                    (ours.x - point.x).powi(2) + (ours.y - point.y).powi(2) < NEAR * NEAR
                        && turned(ours.way, point.way).abs() < SIMILAR
                })
            })
        })
    }

    /// We lay the touch onto the map in every way in which at least one point fits. How many points
    /// fit in the best one?
    pub fn compare(&self, touch: &[Point]) -> usize {
        let mut best = 0;
        for here in touch {
            for there in &self.points {
                if turned(there.way, here.way).abs() > TURNED {
                    continue;
                }
                let place = Move::between(*here, *there);
                let mut fit = 0;
                for (seen, point) in touch.iter().enumerate() {
                    if fit + touch.len() - seen <= best {
                        break; // this way cannot be the best one any more
                    }
                    fit += usize::from(self.fits(place.of(*point)));
                }
                best = best.max(fit);
            }
        }
        best
    }
}

#[cfg(test)]
mod tests {
    use super::{Dice, Map, finger, touch};

    #[test]
    fn the_owner_fits_better_than_a_stranger() {
        let mut dice = Dice(1);
        let better = (0..200).filter(|_| {
            let mine = finger(&mut dice);
            let map = Map::of(&mine, &mut dice);
            let seen = map.compare(&touch(&mine, &mut dice));
            seen > map.compare(&touch(&finger(&mut dice), &mut dice))
        });
        assert!(better.count() > 190);
    }
}
