//! A tiny model interface, used to compare static and dynamic dispatch.

/// Anything that can predict a fare from a distance.
pub trait Model {
    fn predict(&self, km: f64) -> f64;

    /// Mean squared error on paired data; every model gets this for free.
    fn mse(&self, km: &[f64], fare: &[f64]) -> f64 {
        let n = km.len() as f64;
        km.iter()
            .zip(fare)
            .map(|(&x, &y)| (self.predict(x) - y).powi(2))
            .sum::<f64>()
            / n
    }
}

/// Predicts the same value for every ride.
pub struct Constant(pub f64);

/// fare = intercept + slope * km
pub struct Linear {
    pub intercept: f64,
    pub slope: f64,
}

impl Model for Constant {
    fn predict(&self, _km: f64) -> f64 {
        self.0
    }
}

impl Model for Linear {
    fn predict(&self, km: f64) -> f64 {
        self.intercept + self.slope * km
    }
}

impl Linear {
    /// Least-squares fit of a line, in closed form.
    pub fn fit(km: &[f64], fare: &[f64]) -> Linear {
        let n = km.len() as f64;
        let (mx, my) = (km.iter().sum::<f64>() / n, fare.iter().sum::<f64>() / n);
        let sxy: f64 = km.iter().zip(fare).map(|(x, y)| (x - mx) * (y - my)).sum();
        let sxx: f64 = km.iter().map(|x| (x - mx).powi(2)).sum();
        let slope = sxy / sxx;
        Linear {
            intercept: my - slope * mx,
            slope,
        }
    }
}
