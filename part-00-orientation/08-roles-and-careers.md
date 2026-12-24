# 0.8 Roles and Careers

[Contents](../README.md) · [Part 0](README.md) · [← 0.7 The AI landscape today](07-the-ai-landscape-today.md) · [0.9 Your workstation →](09-your-workstation.md) · [Code](code/)

Software, data and AI work spans a spectrum: from the interfaces people use, through the services and data behind them, to models, research and governance. Each role needs a different mix of the same foundations, and the levels from intern to principal differ less in what people know than in the scope of problems they own. This chapter is the map; Part XXI covers the roles and the work around the code in depth.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The roles, one feature and many roles, how to choose | Name the main roles in software, data and AI, say what each does day to day, and find out which one to try first |
| L2–L5 | + Levels and growth | See what is expected at each level, and plan your next step |
| L4 | + Interviews | Prepare for the interviews used at each level |
| L5–L6 | + Teams, the changing field | Structure teams, and anticipate how AI is reshaping software, data and AI work |

## [L1] The roles

The roles fall into three tracks, software, data and AI, plus a few that cut across them. Within each table, roles run roughly from closest to the product to closest to the platform or to research. Titles vary between companies, so read the descriptions, not just the names. Section numbers such as 21.4 are chapters.

### Software and infrastructure

| Role | What they do | Core skills | Where in this series |
| --- | --- | --- | --- |
| Front-end engineer | Builds the interfaces people use in browsers and apps | HTML, CSS, TypeScript, accessibility, performance | Parts IV, VII |
| Full-stack engineer | Builds features end to end, from the interface to the database | Front end and back end at working depth, deployment | Parts V–VII, IX |
| Backend engineer | Builds the services, APIs and databases behind a product | A server language (Rust in this series), databases, APIs, concurrency | Parts IV–VI, VIII |
| DevOps, SRE and platform engineer | Keeps systems deployable, observable and reliable, and builds internal platforms for other engineers | Linux, networking, containers, CI/CD, observability, incident response | Parts IV, VIII, IX |

### Data

| Role | What they do | Core skills | Where in this series |
| --- | --- | --- | --- |
| Data analyst | Answers business questions with data, dashboards and reports | SQL, statistics, visualization, communication | Parts I, III; 10.11 |
| Analytics engineer | Turns raw tables into tested, documented models that analysts can trust | SQL, data modeling, dbt, testing, version control | Parts III, X |
| Data engineer | Builds the pipelines and platforms that deliver clean data | SQL, distributed processing, data modeling, reliability | Parts III, X, XI |
| Data scientist | Builds models and analyses that inform decisions; runs experiments | Statistics, ML, causal inference, experimentation, communication | Parts I, III, XII–XIV |

### AI and machine learning

| Role | What they do | Core skills | Where in this series |
| --- | --- | --- | --- |
| Machine learning engineer | Builds, ships and maintains ML models in products | Software engineering, ML, MLOps, system design | Parts II, III, XII–XIV, XVIII |
| AI application engineer | Builds products on top of foundation models: retrieval, agents, evaluation | Software engineering, prompting, evaluation, security | Parts XVI, XVII |
| Inference engineer | Makes models fast and cheap to serve: batching, caching, quantization, GPU kernels | Systems programming, GPUs, model internals, profiling | Parts XVI, XVIII |
| ML platform / MLOps engineer | Builds the infrastructure for training, serving and monitoring at scale | Distributed systems, cloud, GPUs, automation | Parts IX, XI, XVIII |
| Research engineer | Turns research ideas into working, scalable code; runs large experiments | Strong engineering, deep learning, performance | Parts XIII–XVI, XVIII |
| Research scientist | Invents new methods and publishes results | Mathematics, deep expertise in one area, experimental rigor | Parts I, XII–XVI, XX |
| AI safety and alignment researcher | Studies how to make systems reliable, honest and controllable | Deep learning, interpretability, evaluation, careful reasoning | Parts XVI, XX |

### Across the tracks

| Role | What they do | Core skills | Where in this series |
| --- | --- | --- | --- |
| Software architect | Shapes systems across teams: structure, technology choices and trade-offs | System design, broad technical depth, communication | Parts V, VIII, IX, XIX; 21.6 |
| Forward deployed engineer | Works inside a customer's organization to make a product succeed in their environment | Full-stack engineering, discovery and scoping, communication | Parts VI, VII, XVII; 21.4 |
| Developer relations | Helps developers succeed with a platform through docs, samples, talks and community | Depth in one technical track, writing, teaching | One technical track; 21.5 |
| Engineering manager | Leads a team: planning, hiring, growing people, delivery | Technical judgment, communication, people leadership | The L1 layers of every part; 21.7 |
| Product manager | Decides what to build and how to measure success | Product sense, enough technical depth to judge feasibility, metrics | Parts 0, XVII, XIX; 21.8 |
| AI governance and policy specialist | Shapes rules, standards and internal policies for AI | Law or policy, enough technical depth to judge claims | Part XIX |

### Neighbouring roles

Some roles work next to all three tracks. This series does not follow them as tracks of their own, but each of them uses several of its parts.

| Role | What they do | Where to start in this series |
| --- | --- | --- |
| Quality or test engineer | Finds mistakes before the users do, and builds the automatic tests | 5.5, 6.15, 7.12 |
| Security engineer | Thinks like an attacker, and closes the gaps | 4.9, 6.10, 7.13, 9.11, 17.8 |
| Mobile engineer | Builds apps for phones with the tools of Apple and Google | Parts IV to VI, 7.14 |
| Database administrator | Keeps large databases fast, safe and recoverable | 6.5, 8.4, 8.5, 10.4 |
| Embedded engineer | Programs devices such as sensors, cars and robots | Parts II and IV, 18.10 |
| UX designer | Finds out what people need, and shapes how they use the product | 7.2, 7.14, 21.8 |
| Technical writer | Explains the product to the people who use it or build on it | 5.11, 21.2, 21.5 |

## [L1] One feature, many roles

A single feature shows how the roles fit together. Rides, the ride-hailing platform of this series, wants to raise its prices for a while where many people ask for a ride at the same moment. This is called surge pricing. Here is what it takes:

| Role | What they add |
| --- | --- |
| Product manager | Decides what the feature is for, how high a price may go, and how to measure success |
| Backend engineer | Puts the surge factor into the price, and sends every request on as an event |
| Data engineer | Counts requests and free drivers in each area, every few seconds, from the stream of events |
| Data scientist | Finds out how riders and drivers react to a price, and designs the experiment that tests it |
| Machine learning engineer | Predicts the demand of the next minutes, and runs that model in production |
| Front-end engineer | Shows the higher price in clear words, before the rider confirms |
| SRE | Makes sure that prices fall back to normal when the counting breaks |
| AI governance specialist | Asks what must never happen, such as a high price during an emergency, and checks the rules |

Nobody on this list can build the feature alone, and everyone must understand a little of the work next door. That is what the L1 layers of this series are for. Chapter [0.10](10-from-app-to-model.md) follows one ride through all the systems that stand behind such a feature.

## [L1] How to choose

You do not have to choose now. The foundations, Parts I to IV, are useful in every role. When you have read some of them, ask yourself which kind of problem you like to think about, and try the matching test for a weekend.

| You like to… | Look at | A first test |
| --- | --- | --- |
| See your work on a screen at once | Front-end engineer | Rebuild one page of an app that you use (7.2, 7.3) |
| Make things reliable, and find out why they break | Backend engineer, SRE | Write the small server of chapter [4.10](../part-04-how-software-works/10-what-a-server-is.md), and then try to break it |
| Bring order into a mess of data | Data engineer, analytics engineer | Run the tour of chapter [0.10](10-from-app-to-model.md), and add a table to its warehouse |
| Ask why, and check whether it is true | Data analyst, data scientist | Answer one question of your own about the rides of Part III |
| Teach a machine to do something | Machine learning engineer, AI application engineer | Run the recipe of chapter [0.5](05-the-ml-recipe.md) on data of your own |
| Stay with one hard question for months | Research engineer, research scientist | Read one paper with the help of chapter 20.1 |
| Bring people and problems together | Product manager, forward deployed engineer, engineering manager | Describe one feature so clearly that a user and an engineer both agree |

The choice is not final. The tracks share their foundations, so most of what you learn comes along when you change.

## [L2–L5] What each level is expected to do

The series' reader levels map roughly onto common job levels in engineering and science organizations. What changes from level to level is scope, autonomy and the kind of problem a person can be trusted with.

| Series level | Typical title | Scope of work | Autonomy | What marks the next step |
| --- | --- | --- | --- | --- |
| L1 | Student, intern | Well-defined tasks with close guidance | Low: works from clear instructions | Delivers small tasks reliably; asks good questions |
| L2 | Junior engineer or scientist | Features and analyses within one project | Needs review of approach and results | Owns a component end to end; spots problems unprompted |
| L3 | Mid-level | A model or system from start to finish | Works independently on known kinds of problems | Handles ambiguous problems; improves how the team works |
| L4 | Senior | Projects that span several components or people | Sets the technical approach for a project; mentors others | Shapes what the team works on, not just how |
| L5 | Staff, principal, architect | Problems across teams or the whole organization | Defines direction; trusted to decide where to invest | Changes the direction of an organization or field |
| L6 | Distinguished engineer, research lead | Field-level or company-level technical bets | Sets long-term agenda | (The top of most ladders) |

Two tracks usually exist above mid-level: the **individual-contributor track** (senior, staff, principal) and the **management track** (team lead, manager, director). Neither is a promotion over the other; they reward different strengths. Chapter 21.1 follows both ladders in depth.

## [L3] How to grow

- **Deepen one area, broaden around it.** A "T-shaped" profile, deep in one area (say, recommender systems or LLM evaluation) and competent across the stack, is valued at every level.
- **Build evidence, not only knowledge.** Each level is earned by showing you can own a bigger problem. Pick projects one step beyond your current scope.
- **Keep fundamentals sharp.** Mathematics, statistics and software engineering age slowly; specific tools age fast. Parts I, II and IV of this series are the long-term investment.
- **Write and explain.** Design documents, clear experiment reports and good code reviews are how others learn to trust your judgment.
- **Portfolio by level.** Early on: two or three complete, well-documented projects with real data and honest evaluation. Mid-career: a system you shipped and maintained, with its measured impact. Senior and beyond: decisions you drove and what they changed, plus mentoring.
- **Read research steadily.** One paper a week, implemented occasionally, compounds over years (chapters 20.1 and 20.2).

## [L4] Interviews by level

| Interview type | What it tests | Most weight at |
| --- | --- | --- |
| Coding | Writing correct, clear code under time pressure; data structures and algorithms | L1–L3 |
| Track fundamentals | How computers, networks and the web work for software roles; SQL and data modeling for data roles; bias and variance, evaluation and common models for ML roles | L2–L4 |
| Practical skills | Debugging a service, a pipeline or a model; handling messy data; choosing metrics | L3–L4 |
| System design | Designing an end-to-end system: APIs, data, scaling, reliability and trade-offs; for ML, also the model, serving and monitoring | L4–L5 |
| Research deep dive | Explaining your own past work in depth, and critiquing papers | Research roles at all levels |
| Behavioral and leadership | Ownership, collaboration, conflict, influence without authority | Grows with level; dominant at L5 and above |

**Preparing.** Every chapter in this series ends with interview questions at several levels, Appendix G collects them by level and role, and chapter 21.3 covers interviews in depth. A sound plan: refresh the fundamentals of your track (Part IV for software, Parts III and X for data, Parts I and XII for ML), practice explaining one project in depth, rehearse two or three system designs out loud (8.13 for services, 19.1 for ML), and prepare honest stories about failures and what you learned.

## [L5] Building and leading AI teams

| Structure | How it works | Works well when |
| --- | --- | --- |
| Centralized | One AI team serves the whole organization | AI is new to the organization; talent is scarce; standards must be set |
| Embedded | AI specialists sit inside product teams | AI is core to many products; speed and domain knowledge matter most |
| Hub and spoke | A central platform and standards team, plus embedded specialists | The organization is large and mature; both consistency and speed are needed |

**Hiring mix by stage.** Early efforts need versatile people who can take a problem from data to deployment. As usage grows, add platform and MLOps engineers to remove repeated work, and data engineers to keep data reliable. Dedicated research roles pay off only when the organization's problems cannot be solved with existing methods.

**Common failure.** Hiring researchers before there is data infrastructure or a clear problem; they leave, or build prototypes nobody can ship.

Chapter 21.7 covers leading engineering teams of every kind: the tech lead and manager roles, planning, hiring and growing people.

## [L6] How AI is changing software, data and AI work

AI tools now write a large share of routine code, draft analyses and run experiments under supervision, and this is changing what entry-level work looks like. Two reports from Stanford put numbers on it. According to the [AI Index of 2026](https://hai.stanford.edu/ai-index/2026-ai-index-report/economy), the number of software developers aged 22 to 25 with a job in the United States has gone down by nearly 20% since 2024, while the number of older developers has grown. The [Digital Economy Lab](https://digitaleconomy.stanford.edu/news/canariesaug26/) looked at all jobs. From November 2022 to June 2026, people aged 22 to 25 lost about 11% of the jobs with many tasks for AI, and gained about 10% in the jobs with few. These numbers describe what happened. They do not prove that AI was the cause.

New kinds of work have grown at the same time: building and evaluating AI applications, designing evaluations, curating data, and overseeing agents. The skills most likely to keep their value are the ones AI tools make more important, not less: sound fundamentals to check machine output, judgment about what to build and how to measure it, and clear communication with the people affected.

## Summary

- Roles fall into three tracks, software, data and AI, plus roles that cross them: architect, forward deployed engineer, developer relations, manager, product and governance.
- Levels differ mainly in scope and autonomy: from guided tasks (L1) to setting direction for an organization or field (L5–L6).
- Grow by owning problems one step bigger than your current scope, keeping fundamentals strong, and writing clearly.
- Interviews shift from coding and fundamentals early on to system design and leadership at senior levels.
- AI is reshaping entry-level work; fundamentals, judgment and communication are the durable skills.

## Exercises

1. **L1.** Choose the role in the tables closest to your interests, and list the three chapters of this series you should read first.
2. **L1.** Take one feature of an app that you use, and write down what five different roles had to do for it.
3. **L2.** Find two job postings for your role and compare the skills they ask for with the table.
4. **L3.** Write a one-page plan for reaching the next level in 12 months: the problem you will own, the evidence you will produce, and the skills you need.
5. **L4.** Practice one system design out loud in 45 minutes, for example a ride-matching service or a news-feed ranking system, and record what you missed.
6. **L5.** Choose a team structure for a 2,000-person company starting its first AI products, and justify it.
7. **L6.** List three tasks in your own work that AI tools could do today, and the skills you would need to supervise them well.

## Interview questions

**L2. What does a backend engineer do that a data engineer does not, and the other way round?** The backend engineer answers one user at a time, within milliseconds, and owns the data of now. The data engineer moves the data of all users, usually minutes or hours later, and owns the history. They meet at the events that the backend sends out, and good teams agree there on names, meanings and changes.

**L3. Tell me about something of yours that failed in production. What did you change?** A strong answer says who noticed the failure, a user or an alert, and how the service or the pipeline came back first. Then it gives the cause, and one change that stops the whole kind of failure, such as a test, a limit or an alarm. It blames no person (chapter 9.10).

**L3. Tell me about a model you built that did not work. What did you learn?** A strong answer names a specific failure, the diagnosis (data, model, loss, optimizer or evaluation, as in chapter [0.5](05-the-ml-recipe.md)), what was changed, and what the person now does differently.

**L4. Two teams see different totals for the same day, and each trusts its own. What do you do?** Follow both numbers back, step by step, to the first place where they differ. It is often a definition, such as whether a cancelled ride counts, and not a bug. Then let the teams agree on one definition, one owner and one test, and write them down (chapters 10.10 and 10.11).

**L5. How would you set up AI capability in a company that has none?** Start from a few high-value problems with available data; build a small central team that can deliver end to end; invest early in data quality and evaluation; ship one measurable win; then expand toward a hub-and-spoke structure as demand grows.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1–L4 | Gergely Orosz, *The Software Engineer's Guidebook* (2023) | The software engineering career from first job to staff level |
| L1–L3 | Chip Huyen, *Designing Machine Learning Systems* (2022) | What production ML work actually involves |
| L3–L4 | Chip Huyen, *Machine Learning Interviews* (online book) | How ML interviews are structured, and how to prepare |
| L4–L5 | Will Larson, *Staff Engineer: Leadership Beyond the Management Track* (2021) | What staff and principal engineers do |
| L5 | Camille Fournier, *The Manager's Path* (2017) | The management track, from tech lead to executive |

---

[Contents](../README.md) · [Part 0](README.md) · [← 0.7 The AI landscape today](07-the-ai-landscape-today.md) · [0.9 Your workstation →](09-your-workstation.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
