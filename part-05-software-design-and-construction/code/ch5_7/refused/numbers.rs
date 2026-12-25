//! A request has a number, and a driver has one, too. Nobody can mix them up.

struct RequestId(u32);
struct DriverId(u32);

fn accept(request: RequestId, driver: DriverId) {
    println!("driver {} comes for request {}", driver.0, request.0);
}

fn main() {
    let (ana, ben) = (RequestId(1), DriverId(8));
    accept(ben, ana);
}
