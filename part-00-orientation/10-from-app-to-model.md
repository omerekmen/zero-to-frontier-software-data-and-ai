# 0.10 From App to Model: The Whole Stack

[Contents](../README.md) · [Part 0](README.md) · [← 0.9 Your workstation](09-your-workstation.md) · [Code](code/)

This series builds one company piece by piece: **Rides**, an invented ride-hailing platform in five cities. Every part adds a piece: an app, a service, a data platform, a model. This chapter shows you the whole before you meet the pieces. It follows one ride from a tap on a phone, through services, databases and the data platform, to a model that makes a better promise to the next rider. First you read it as a story. Then you run it on your own computer, which takes about two seconds.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | One ride, nine stations; three speeds and two loops | Explain what happens behind an app after a tap, and find the part of this series that teaches each piece |
| L2 | + The stack in miniature, inside four stations, two clocks, seven shapes, what can go wrong | Run the whole chain, follow one ride through its files, and name the usual mistake at every station |

## [L1] One ride, nine stations

Ana stands on a street in Lisbon and taps *Request ride*. A moment later her phone shows a price of 7.20 euros, a driver, and a promise: you arrive in 8 minutes. The ride takes almost 16. Where did the price and the promise come from? And what does Rides do with the fact that the promise was wrong?

![One ride passes nine stations, and two loops lead back to the service. The whole stack of Rides · nine stations, three speeds, two loops](images/10-1-one-ride-passes-nine-stations-and.png)

*The whole stack of Rides · nine stations, three speeds, two loops*

1. **App.** The app on Ana’s phone sends one small message over the network: the city, where she is, and where she wants to go. It knows nothing about prices or drivers.
2. **Service.** A program on a server receives the message and checks it. It computes the price and the travel time, and picks the nearest driver.
3. **Database.** The service stores the ride before it answers, so that a crash cannot lose it. Only then does Ana see the price.
4. **Events.** Together with the ride, the service stores a short note: *ride 1 was requested*. All these notes go into one long list, the event log, and other programs read it. One of them writes the receipt. Another one sees where many people ask for a ride at the same moment, and raises the price there.
5. **Data platform.** Every night a job collects the events, removes repeats, tests them, and puts them into tables that are made for questions.
6. **Analytics.** In the morning an analyst opens the dashboard. The number of rides and the income look fine. One column does not: in every city, riders arrive about 12 minutes later than promised.
7. **Model.** The promise came from a rule of thumb, 30 kilometres an hour. A data scientist trains a model on the stored rides. It learns that a ride takes about 4 minutes, plus 3 minutes for every kilometre.
8. **Back to the app.** The service starts to use the model. When Ana asks for the same ride again, it promises 16.5 minutes.
9. **Operations.** Someone has to start new versions of all these programs, watch them, and repair them at three in the morning. This station does not come last. It lies under all the others.

All the layers of technology that a product stands on are together called its **stack**. This series teaches every layer of this one:

| Station | Tools in Rides | Taught in | Who works there |
| --- | --- | --- | --- |
| 1 App | TypeScript, React, Svelte | Part VII | Front-end engineer |
| 2 Service | Rust, with axum for the API | Parts IV, V and VI | Backend engineer |
| 3 Database | PostgreSQL, Redis | [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md) to [6.8](../part-06-backend-engineering-with-rust/08-caching.md), 8.4, 8.5 | Backend engineer |
| 4 Events | An outbox, Kafka, Flink | 6.11, 6.12, 8.10, 11.4, 11.5 | Backend engineer, data engineer |
| 5 Data platform | Airflow, Iceberg, dbt, DuckDB, ClickHouse | Parts X and XI | Data engineer, analytics engineer |
| 6 Analytics | SQL, Polars, dashboards, experiments | Part III, 10.11, 12.16 | Data analyst, data scientist |
| 7 Model | scikit-learn, PyTorch | Parts XII to XVI | Data scientist, machine learning engineer |
| 8 Back to the app | An inference service in Rust, an LLM assistant | Parts XVII and XVIII | Machine learning engineer, AI application engineer |
| 9 Operations | Docker, Kubernetes, OpenTofu, Prometheus | Part IX | DevOps, SRE and platform engineer |

Chapter [0.8](08-roles-and-careers.md) describes these jobs. Part XIX looks at the whole once more, from above: it teaches how to design such a system, and it ends with a review of this one (19.12).

## [L1] Three speeds and two loops

The stations do not all work at the same speed, and this is the most important idea in the whole design.

| Speed | Who is waiting | Stations | The rule |
| --- | --- | --- | --- |
| Milliseconds | Ana, with the phone in her hand | 1, 2, 3 and 8 | Do only what the answer needs |
| Seconds | Nobody, but the news matters now | 4 | Pass it on, and react |
| Hours | Nobody today | 5, 6 and 7 | Look at everything at once |

Everything that Ana does not need for her answer happens after it. The receipt, the dashboard and the training can never make her wait. And if the receipt program is broken for an hour, she still gets her ride: the events stay in the log until the program is back.

Two loops lead from the later stations back to the service.

- **The fast loop takes seconds.** A concert ends, and a hundred people ask for a ride at once. A program that reads the event log notices it, and for a while the service raises its prices in that area.
- **The slow loop takes a day.** The rides of yesterday train the model that makes the promises of today.

Without the loops, Rides would be a program that answers requests. With them, every ride makes the next answers a little better. This is why one series teaches software, data and AI together: a loop is closed only when all three work.

## [L2] The stack in miniature

The program `tour.py` runs all nine stations on your computer. Small stand-ins replace the big tools, but each of them does the same job in the same place:

| In the miniature | In Rides | Chapter |
| --- | --- | --- |
| Python’s own web server | A service in Rust with axum | 6.3 |
| SQLite, a database in one file | PostgreSQL | [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md) |
| A dictionary with the places of the drivers | Redis | [6.8](../part-06-backend-engineering-with-rust/08-caching.md) |
| A text file with one event per line | Kafka | 6.11, 11.4 |
| A Parquet file and DuckDB | Iceberg tables, dbt and ClickHouse | 10.8, 10.9, 11.3 |
| Two numbers inside the service | An inference service | 18.5 |
| A list of waiting times | OpenTelemetry and Prometheus | 6.14, 9.9 |

Copy the folder `tour` from the code of this part into the project that chapter [0.9](09-your-workstation.md) sets up. Then add two packages and start the tour:

```bash
uv add duckdb scikit-learn
cd tour
uv run python tour.py
```

```text
1 APP. Ana taps, and her phone sends:
    {"city": "Lisbon", "from": [3.0, 4.0], "to": [5.0, 6.5]}
2 SERVICE. It answers with status 201:
    {"ride": 1, "city": "Lisbon", "km": 4.16, "fare": 7.2, "driver": 1, "promised": 8.3}
    The phone asks again: status 200, still ride 1
    A ride in Paris: status 422, Rides does not drive in this city
    Ana arrives after 15.7 minutes. Promised: 8.3
3 DATABASE. One row for the ride, and two events in the outbox:
    {'ride': 1, 'key': 'ana-1', 'city': 'Lisbon', 'km': 4.16, 'fare': 7.2, 'driver': 1, 'promised': 8.3, 'minutes': 15.7}
4 EVENTS. After 1000 rides the relay sends 2000 events, and crashes
    It starts again and repeats them: 4000 lines in the log. The first:
    {"event": 1, "kind": "requested", "ride": 1, "city": "Lisbon", "km": 4.16, "fare": 7.2, "driver": 1, "promised": 8.3}
    The receipt service writes 1000 receipts. Ride 1: 7.20 euros. Thank you!
5 DATA PLATFORM. 4000 lines hold 2000 events. Failed tests: []
    {"ride":1,"city_key":1,"km":4.16,"fare":7.2,"promised":8.3,"minutes":15.7}
6 ANALYTICS. The dashboard of the next morning:
┌──────────┬───────┬─────────┬──────────────┐
│   city   │ rides │  euros  │ minutes_late │
│ varchar  │ int64 │ double  │    double    │
├──────────┼───────┼─────────┼──────────────┤
│ Madrid   │   360 │ 4441.35 │         11.6 │
│ Lisbon   │   294 │ 3139.46 │         11.8 │
│ Porto    │   149 │  1517.2 │         11.7 │
│ Valencia │   100 │ 1047.22 │         13.0 │
│ Seville  │    97 │  975.49 │         12.6 │
└──────────┴───────┴─────────┴──────────────┘

7 MODEL. How long does a ride take?
    Learned: 4.31 minutes + 2.94 per km
    30 km/h is off by 12.8 minutes on average
    eta-1   is off by 4.2 minutes on average
8 BACK TO THE APP. Ana takes the same ride again:
    Promised: 16.5 minutes, not 8.3
9 OPERATIONS. 2003 requests, 1 refused
    The service needs 0.66 ms for a typical request
    The phone waits 0.86 ms

The whole tour took 1.9 seconds
```

Only the times change from run to run. In four runs the tour took between 1.9 and 2.1 seconds on a machine with two cores, with Python 3.15, DuckDB 2.0 and scikit-learn 1.10.

Read the output next to the story. It shows three things that the story left out: the phone asks twice, someone asks for a ride in a city without Rides, and a program crashes in the middle of its work. A real system meets all three every day. The next section shows how the stations deal with them.

## [L2] Inside four stations

### The request: all or nothing

This method of `service.py` is the heart of the service:

```python
    def request(self, key: str, order: Data) -> tuple[int, Data]:
        """A rider wants to go somewhere. The phone made up the `key` for this one tap."""
        with self.lock, self.db:  # all of this is stored together, or nothing of it
            if ride := self.find(key):
                return 200, ride  # the phone has asked before
            if order["city"] not in FARES:
                return 422, {"error": "Rides does not drive in this city"}
            km = round(1.3 * math.dist(order["from"], order["to"]), 2)  # streets bend
            start, per_km = FARES[order["city"]]
            fare = round(start + per_km * km, 2)
            promised = round(self.model["start"] + self.model["per_km"] * km, 1)
            self.db.execute(
                "INSERT INTO rides (key, city, km, fare, driver, promised) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (key, order["city"], km, fare, self.nearest(order), promised),
            )
            ride = self.find(key)
            self.publish("requested", ride)
            return 201, ride
```

Three ideas in it return in many later parts.

- **The key.** The phone makes up a key for each tap and sends it along. When the connection breaks, the phone cannot know whether its message arrived, so it sends the message again, with the same key. The service finds the key and returns the ride that it already has. Without the key, Ana would get two cars. An operation that can be repeated without harm is called **idempotent** (chapters [5.10](../part-05-software-design-and-construction/10-api-design.md) and 6.12).
- **The transaction.** Everything under `with self.lock, self.db:` is stored together, or nothing is. One of the tests in `test_tour.py` breaks the last step on purpose, and checks that no ride is left behind (chapter [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md)).
- **The model is data.** `self.model` holds two numbers. To use a new model, Rides replaces the numbers, and the program stays as it is (chapter 18.5).

### The events: at least once

The service does not write the event into the log itself. The database and the log are two systems, and no transaction covers both. If the program stopped between the two steps, there would be a ride that nobody hears about. So `publish` puts the event into a table next to the ride, the **outbox**, and a second program, the relay, carries it to the log:

```python
def relay(db: sqlite3.Connection, log: Path, crash: bool = False) -> int:
    """Copies new events from the outbox to the end of the log, then marks them as sent.
    After a crash in between it copies them again: at least once, not exactly once."""
    query = "SELECT event, body FROM outbox WHERE sent = 0 ORDER BY event"
    new = [(event, json.loads(body)) for event, body in db.execute(query)]
    with log.open("a") as end:
        for event, body in new:
            end.write(json.dumps({"event": event, **body}) + "\n")
    if not crash:
        done = [(event,) for event, _ in new]
        with db:
            db.executemany("UPDATE outbox SET sent = 1 WHERE event = ?", done)
    return len(new)
```

The relay can crash as well, after it has written the events and before it has marked them as sent. Then it sends them again. In the output, 2,000 events became 4,000 lines. This promise is called *at least once*, and it gives every reader a duty: skip what you have seen. The receipt program remembers the number of every event that it has read, and so it writes 1,000 receipts and not 2,000 (chapters 6.11 and 6.12).

### The night: from events to tables

A nightly job copies the log into the **lake**, here a folder with one Parquet file. Then three SQL statements turn the events into tables. The program puts the name of the folder in the place of {lake}:

```sql
CREATE OR REPLACE TABLE events AS       -- every event once
SELECT * FROM read_parquet('{lake}/*.parquet')
QUALIFY row_number() OVER (PARTITION BY event) = 1;

CREATE OR REPLACE TABLE dim_city AS     -- one row for every city
SELECT row_number() OVER (ORDER BY city) AS city_key, city
FROM (SELECT DISTINCT city FROM events WHERE kind = 'requested');

CREATE OR REPLACE TABLE fact_ride AS    -- one row for every finished ride
SELECT r.ride, c.city_key, r.km, r.fare, r.promised, f.minutes
FROM events r
JOIN events f ON f.ride = r.ride AND f.kind = 'finished'
JOIN dim_city c ON c.city = r.city
WHERE r.kind = 'requested';
```

The first statement keeps every event once. The other two build a small **star schema**: one table of facts, with a row for every finished ride, and next to it tables that describe the facts. Here only the cities are described. A real one also has tables for days, riders and drivers. Then tests look for rows that cannot be right, such as a ride that appears twice or an impossible fare. Only if the list of failed tests is empty may the dashboard be shown (chapters 10.3, 10.8 and 10.10).

### The model: a better promise

```python
def train(warehouse: duckdb.DuckDBPyConnection) -> tuple[Data, Data]:
    """Learns from the first 80% of the rides how long a ride takes. The other 20% show
    how late the riders are with the old rule and with the new model."""
    query = "SELECT km, minutes, promised FROM fact_ride ORDER BY ride"
    km, minutes, promised = np.array(warehouse.execute(query).fetchall()).T
    old = len(km) * 4 // 5
    line = LinearRegression().fit(km[:old, None], minutes[:old])
    start, per_km = float(line.intercept_), float(line.coef_[0])
    late = {
        "30 km/h": minutes[old:] - promised[old:],
        "eta-1": minutes[old:] - (start + per_km * km[old:]),
    }
    return {"name": "eta-1", "start": start, "per_km": per_km}, late
```

The line is fitted to the first 800 rides and tested on the last 200, which it has not seen.

![With the old rule everybody arrives late, with the model most arrive about when promised. Early or late, with the old rule and with the model · the last 200 rides of the tour](images/10-2-with-the-old-rule-everybody-arrives.png)

*Early or late, with the old rule and with the model · the last 200 rides of the tour*

With the rule of thumb, all 200 riders arrive later than promised, by 12.8 minutes on average. The rule knows how fast a car drives. It does not know that every ride also has a beginning and an end: someone gets in, the car waits at a light, the driver looks for a place to stop. The model found this in the data. Its first number, 4.31 minutes, is the time that every ride needs, however short it is. Now the promise is too short about as often as it is too long. For 64% of the riders it is right to within 5 minutes. With the rule it was 10%.

How good could a model become? Here we know the answer, because the rides are generated: the function `real_minutes` in `tour.py` gives every ride 2 to 6 minutes, and 2 to 4 more for every kilometre. The best possible line is therefore 4 minutes plus 3 per kilometre, and the model came close with 4.31 and 2.94. On the last 200 rides even the best line is off by 4.1 minutes on average, and the model is off by 4.2. What is left is traffic, and the distance alone does not show it. Chapter [3.5](../part-03-data/05-feature-engineering.md) shows how to find out what else a model could know, and chapter [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md) starts with exactly this kind of line.

## [L2] Two clocks

The first version of this program took 88 seconds instead of two, and the log of the service gave no hint why. It reported about one millisecond for each request. A second clock, in the phone, told the truth. The script `waiting.py` shows both clocks:

```text
two pieces  service  1.25 ms   phone 44.00 ms
one piece   service  0.64 ms   phone  0.88 ms
```

Python’s web server normally sends an answer in two pieces, first the header and then the content. Two old habits of the network then meet. The sender holds back the second small piece until the first one is confirmed. The receiver waits a little before it confirms, because it hopes to send the confirmation together with something else. Each habit saves traffic. Together they cost Ana more than 40 milliseconds per request, while the service sits idle. One line in `service.py` puts the whole answer into one piece, and the wait is gone:

```python
        wbufsize = -1 if one_piece else 0  # waiting.py shows why
```

The details belong to chapter [4.6](../part-04-how-software-works/06-networks.md). The lesson belongs here: **measure where the user is**. A service that looks only at itself reports that everything is fine while its users wait. Part IX is built on this idea.

## [L2] One ride in seven shapes

Follow Ana’s ride through the output once more. It is always the same ride, but it never looks the same:

| Shape | Ana’s ride | Who reads it |
| --- | --- | --- |
| Request | `{"city": "Lisbon", "from": [3.0, 4.0], "to": [5.0, 6.5]}` | The service |
| Answer | `{"ride": 1, "km": 4.16, "fare": 7.2, "promised": 8.3, …}` | The phone |
| Row in the database | Ride 1, Lisbon, 4.16 km, driver 1, 15.7 minutes | The service |
| Event | *Number 1: ride 1 was requested, at 7.20 euros* | Any program, at any later time |
| Fact in the warehouse | Ride 1, city 1, 4.16 km, 8.3 minutes promised, 15.7 real | The analyst |
| Example for the training | 4.16 km → 15.7 minutes | The model |
| Prediction | 4.31 + 2.94 × 4.16 ≈ 16.5 minutes | The phone, the next time |

The shape changes because every reader has a different question. The row says how things are now. The event says what happened, and it never changes. The fact makes one ride easy to compare with a thousand others. The example keeps only what the model may know, and what it should predict. A large part of the work with data is changing one shape into the next without losing or doubling anything, and many mistakes happen exactly there.

Look also at what is missing. The request says where Ana started and where she went. The service uses this to choose a driver, but it does not write it into the database, and so no event, table or model contains it. Nobody behind the service needs it for these questions, and what is not stored cannot leak (chapters [3.9](../part-03-data/09-data-responsibility.md) and 10.12).

## [L2] What can go wrong, and what catches it

Every station has a typical mistake, and a remedy that this series comes back to.

| Station | The typical mistake | The remedy | Chapter |
| --- | --- | --- | --- |
| 1 App | The connection breaks, and the app sends the request again | A key for each tap: same key, same ride | 5.10 |
| 2 Service | It believes the phone: a city that does not exist, or a price that the phone has computed | Check every input, and compute the price on the server | 6.10 |
| 3 Database | It stores one half of a change | One transaction for everything that belongs together | [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md) |
| 4 Events | An event comes twice, late, or not at all | An outbox, numbered events, and readers that skip repeats | 6.12 |
| 5 Data platform | A join doubles rows, and the income with them | Tests after every load | 10.10 |
| 6 Analytics | An average looks fine and hides a group for which nothing is fine | Show groups, counts and spreads, not only averages | 3.4 |
| 7 Model | It is tested on the rides from which it learned | Keep the newest rides for the test | 3.6 |
| 8 Back to the app | The city changes, and the model still lives in last spring | Watch the errors, and train again | 18.6 |
| 9 Operations | The service looks healthy while its users wait | Measure where the user is, and set a goal for it | 9.10 |

The miniature makes one of these mistakes itself, to stay short: it stores money in floating-point numbers. They cannot hold 0.10 exactly, and over many rides the sums drift. A real service stores whole cents, or uses a type for exact decimals (chapters [1.12](../part-01-mathematical-foundations/12-numerical-computing.md) and [6.5](../part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md)).

## Summary

- A tap on a phone passes through nine stations: app, service, database, events, data platform, analytics, model, back to the app, and operations under all of them. Each station has its own part of this series.
- Only the first stations work while the user waits. Everything else happens later, and cannot slow the answer down.
- Two loops lead back: a fast one that reacts within seconds, and a slow one that learns from yesterday.
- Three ideas hold the whole together: a key that makes repeats harmless, one transaction for the ride and its event, and readers that skip what they have seen.
- Test the data after every load, and measure where the user is.

Part IV starts with the same request and looks at it closely (4.1).

## Exercises

1. **L1.** Order something with an app, or only pretend to. Write down five things that you see, and name the station behind each one.
2. **L1.** Ana’s phone loses its connection just after she taps, and then sends the request again. What could go wrong, and what prevents it?
3. **L1.** The receipt program is broken for an hour. What do the riders notice, and what happens to the receipts of that hour?
4. **L2.** In `pipeline.py`, change `= 1` to `>= 1` in the line with `QUALIFY`, and run the tour again. Which test fails? Which numbers on the dashboard are now wrong, and which are still right? Why?
5. **L2.** Tell the service that ride 99999 has finished, although it does not exist. Which stations notice it? Add the missing check.
6. **L2.** Write the first half of the fast loop: a second program that reads the event log and counts the last 200 requests by city. What else must you know before you raise a price?

## Interview questions

**L1. What happens between a tap in an app and the answer on the screen?** The app sends a request over the network to a service. The service checks it, does the work, stores what must not be lost, and answers. Everything that the answer does not need, such as receipts, reports and training, happens afterwards, usually through events.

**L2. Why do analysts not simply query the database of the app?** Large questions would slow down the small ones for which users are waiting. The database shows how things are now, and forgets how they were. Its tables may change with every version of the app. A warehouse is a copy with history, made for large questions and with tables that stay stable.

**L2. What is an idempotency key, and when do you need one?** A key that the client makes up for one action and sends with every attempt. The server does the work only once for each key. You need one whenever a repeated request would do harm, such as a second payment, order or ride.

**L2. The dashboard shows twice as much income as the payment provider. Where do you look first?** At repeated rows. Count the rides at every station, from the database to the dashboard, and find the first place where the number grows. Usual causes are events that arrived twice and a join that matches several rows. Then add a test at that place.

**L2. A service reports an answer time of one millisecond, but users say that it is slow. How can both be true?** The service measures only its own work. The network, the queue in front of the service, other services and the phone are not in its number. Measure in the client, or follow one request through all of them.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1–L2 | Alex Gaynor and others, [*What happens when…*](https://github.com/alex/what-happens-when) | Everything that happens between typing an address and seeing the page: the first stations in great detail |
| L2 | Brandur Leach, [*Designing robust and predictable APIs with idempotency*](https://stripe.com/blog/idempotency) (Stripe, 2017) | How a payment company uses the key of this chapter |
| L2 | Jay Kreps, [*The Log: What every software engineer should know about real-time data’s unifying abstraction*](https://engineering.linkedin.com/distributed-systems/log-what-every-software-engineer-should-know-about-real-time-datas-unifying) (2013) | Why one simple list of events can connect all the systems of a company, by one of the creators of Kafka |
| L2–L3 | Joe Reis and Matt Housley, *Fundamentals of Data Engineering* (O’Reilly, 2022) | Stations 4 to 6 as one job, without tying it to a product |
| L3–L5 | Martin Kleppmann and Chris Riccomini, *Designing Data-Intensive Applications*, 2nd edition (O’Reilly, 2026) | The standard book on databases, logs and the systems between them; a companion for Parts VI, VIII, X and XI |

---

[Contents](../README.md) · [Part 0](README.md) · [← 0.9 Your workstation](09-your-workstation.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
