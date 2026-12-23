# 0.2 What AI Is

[Contents](../README.md) · [Part 0](README.md) · [← 0.1 How to use this series](01-how-to-use-this-series.md) · [0.3 A history of AI →](03-a-history-of-ai.md) · [Code](code/)

Artificial intelligence is the effort to build machines that do things we would call intelligent if a person did them: perceiving, reasoning, learning, deciding and communicating. Nearly all of today's AI works by *learning* from data rather than following rules written by hand, and that shift is the main subject of this series.

## Level map

This chapter needs no background. Read down to your level.

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea, what learning means | Explain what AI is, and how learning from data differs from programming rules |
| L2 | + Formal definitions | Use the standard definitions of AI, learning and agents precisely |
| L3 | + Agents in depth | Classify any AI problem by its agent design and environment |
| L4 | + What AI can and cannot do | Argue both sides of the classic debates about machine understanding |
| L5 | + Is it an AI problem? | Decide whether a business problem should be solved with AI at all |
| L6 | + Frontier | Explain the competing definitions and measures of general intelligence |

## [L1] The big idea

AI is a goal, not a single technique: making machines do things that would require intelligence if a person did them. You already use dozens of AI systems every day, mostly without noticing.

- **Filtering:** your email provider moves spam out of your inbox.
- **Recommending:** video and music apps choose what to show you next.
- **Navigating:** map apps predict traffic and pick a route.
- **Seeing:** your phone unlocks when it recognizes your face; hospitals use systems that flag suspicious areas on scans.
- **Language:** translation apps, voice assistants, and chat assistants that answer questions and write text.

**Narrow and general AI.** Classic AI systems are *narrow*: superb at one task, such as playing chess or recognizing faces, and useless at anything else. *Artificial general intelligence* (AGI) would match people across most thinking tasks. Today's large language models handle a far wider range of tasks than earlier systems, and whether they are on a path to general intelligence is one of the field's most debated questions (the L6 layer covers it).

**AI, machine learning, deep learning.** These terms nest inside each other. *Machine learning* is the part of AI in which systems learn from data instead of following hand-written rules. *Deep learning* is the part of machine learning that uses large neural networks. Chapter [0.4](04-the-map-of-the-field.md) draws the whole map.

**Four common myths:**

- *"AI understands the world as we do."* Whether any AI system understands anything is genuinely contested. What is certain is that today's systems learn statistical patterns from data, and they can fail in ways no person would.
- *"AI is objective."* A system learns from data produced by people, and it absorbs that data's gaps and biases unless someone works to prevent it.
- *"AI is magic."* It is mathematics, data and computing power. This series shows every piece.
- *"AI is always right."* Most AI outputs are best guesses. A good system knows, and tells you, how uncertain it is.

## [L1] What learning means for a machine

Traditional software follows rules that people write. Machine learning turns this around: people supply examples, and an algorithm works out the rules.

![Programming writes the rules; machine learning learns them from examples. Programming versus learning · 3 flows](images/02-1-programming-writes-the-rules-machine-learning.png)

*Programming versus learning · 3 flows*

**An example: filtering spam.** The traditional approach writes rules: "if the subject contains FREE MONEY, it is spam". This breaks quickly, because spammers change their wording, and a team ends up maintaining thousands of fragile rules. The learning approach collects many emails that people have already marked as spam or not spam. A learning algorithm discovers which words, senders and links tend to signal spam, and weighs them against each other. When spammers adapt, you collect fresh examples and retrain.

**When rules still win.** Use hand-written rules when the logic is exact, stable and must be explained step by step: calculating tax, sorting a list, validating a form. Use learning when the pattern is too complex to write down (recognizing a face in a photo) or keeps changing (fraud, spam, customer tastes). Many real systems combine both: learned models for judgment, rules for hard limits.

**Three ways a machine can learn,** each covered in chapter [0.4](04-the-map-of-the-field.md):

- From examples with the right answers attached, such as emails labeled spam or not spam (*supervised learning*).
- From data with no answers, finding structure on its own, such as grouping similar customers or predicting the next word of a text (*unsupervised* and *self-supervised learning*).
- From trial and error with rewards, such as a program that learns a game by playing it (*reinforcement learning*).

## [L2] Formal definitions

Three definitions organize the rest of the series: four ways of defining AI, a precise definition of learning, and the agent that perceives and acts.

### Four views of AI

Russell and Norvig's textbook *Artificial Intelligence: A Modern Approach* sorts definitions of AI along two axes: whether they concern thinking or acting, and whether they measure success against humans or against an ideal of rationality.

|  | Like humans | Rationally |
| --- | --- | --- |
| **Thinking** | *Cognitive modeling:* build systems that think the way people do, tested against psychology and neuroscience | *Laws of thought:* derive correct conclusions with logic |
| **Acting** | *The Turing test:* behave so that, in a text conversation, an interrogator cannot reliably tell the machine from a person (Turing, 1950) | *Rational agents:* act to achieve the best expected outcome |

Modern AI mostly takes the bottom-right view, and so does this series: a system is judged by how well its actions achieve a stated goal, not by whether it resembles a person inside.

### What it means to learn

A standard definition, due to Tom Mitchell, says a program *learns* when its performance P at a class of tasks T improves with experience E. Naming T, P and E is the first step of every machine-learning project, because it forces you to say what success means and where the data comes from.

| System | Task T | Performance P | Experience E |
| --- | --- | --- | --- |
| Spam filter | Label each email spam or not spam | Share of emails labeled correctly | Emails people already labeled |
| Game player | Play chess | Share of games won | Games played against itself |
| Demand forecaster | Predict next week's sales of each product | Average size of the forecast error | Years of past sales |

### Agents and environments

An *agent* perceives its *environment* through sensors and acts on it through actuators. Mathematically, an agent is a function from the history of everything it has perceived to an action:

```math
f: \mathcal{P}^{*} \to \mathcal{A}, \qquad a_t = f(p_1, p_2, \dots, p_t)
```

A *rational agent* chooses, at every step, the action with the highest expected performance given what it has perceived so far:

```math
a_t^{\ast} = \arg\max_{a \in \mathcal{A}} \; \mathbb{E}\big[\, U \mid p_1, \dots, p_t, \, a \,\big]
```

where U is the performance measure (also called utility). Rational does not mean all-knowing: an agent can only use what it has perceived, so it may act rationally and still be unlucky.

**Describing a task: PEAS.** Before designing an agent, write down its Performance measure, Environment, Actuators and Sensors.

|  | Self-driving taxi | Email spam filter |
| --- | --- | --- |
| Performance | Safe, legal, fast, comfortable trips | Spam caught, real mail never lost |
| Environment | Roads, traffic, pedestrians, weather | Incoming mail, senders, spammers who adapt |
| Actuators | Steering, accelerator, brakes, signals | Move to spam folder, deliver, flag |
| Sensors | Cameras, radar, lidar, GPS | Email text, headers, links, user reports |

## [L3] Agents in depth

The right design for an AI system depends on two things: how much the agent must remember and plan, and what kind of environment it faces. Classifying both is the first step of a sound design.

### Five agent designs, from simplest to most capable

| Design | What it keeps | How it decides | Example |
| --- | --- | --- | --- |
| Simple reflex | Nothing | Fixed condition–action rules on the current percept | A thermostat |
| Model-based reflex | An internal model of what it cannot currently see | Rules applied to its estimate of the current state | A car tracking a vehicle hidden behind a truck |
| Goal-based | A goal, plus a model of how actions change the world | Searches or plans for actions that reach the goal | A route planner |
| Utility-based | A utility function that scores outcomes | Chooses the action with the highest expected utility | A taxi trading speed against safety and comfort |
| Learning | Any of the above, plus a way to improve | A critic scores its behavior; a learning element updates the agent | A spam filter retrained on user reports |

Any of the first four can become a learning agent. Machine learning, the subject of most of this series, is how the learning element is built.

### Seven properties of environments

| Property | The two extremes | Why it matters |
| --- | --- | --- |
| Observability | Fully observable vs partially observable | Partial observability forces the agent to keep beliefs and memory |
| Agents | Single agent vs multi-agent (cooperative or competitive) | Other agents adapt, which brings in game theory |
| Determinism | Deterministic vs stochastic | Randomness forces reasoning with probabilities |
| Episodes | Episodic vs sequential | In sequential settings, today's action changes tomorrow's options |
| Change | Static vs dynamic | A dynamic world keeps moving while the agent thinks |
| Values | Discrete vs continuous | Continuous states and actions need different mathematics |
| Knowledge | Known vs unknown rules | Unknown rules must be learned from experience |

### Worked classifications

| Task | Observable | Agents | Determinism | Episodes | Change | Values |
| --- | --- | --- | --- | --- | --- | --- |
| Chess with a clock | Fully | Multi, competitive | Deterministic | Sequential | Semi-dynamic (the clock runs) | Discrete |
| Poker | Partially (hidden cards) | Multi, competitive | Stochastic | Sequential | Static | Discrete |
| Image classification | Fully (the image) | Single | Deterministic | Episodic | Static | Continuous input, discrete output |
| Self-driving | Partially | Multi | Stochastic | Sequential | Dynamic | Continuous |
| Chat assistant using tools | Partially (the user's full intent is hidden) | Multi (the user) | Stochastic | Sequential | Mostly static | Discrete (text) |

**Mapping machine learning onto agents.** A classifier is a single-step, episodic agent: one input, one decision, no lasting consequences. Reinforcement learning (Part XV) handles sequential, stochastic environments. A language-model assistant that calls tools over many steps is a sequential agent in a partially observable world, which is why building reliable AI agents (chapters 17.5 and 19.5) is so much harder than building a classifier.

## [L4] What AI can and cannot do

The defensible position is empirical: judge an AI system by what it measurably does on tasks it was not trained on, under realistic conditions, including how it fails. The classic debates explain why impressions and demos are not enough.

### Capability is not the same as understanding

The Turing test judges behavior only. John Searle's *Chinese Room* argument (1980) attacks that standard: imagine a person who speaks no Chinese, locked in a room with a rulebook for answering Chinese messages. From outside the answers look fluent, yet the person understands nothing, so, Searle argued, running a program cannot by itself produce understanding. The best-known reply, the *systems reply*, holds that understanding belongs to the whole system (person, rulebook and room), not to any one part. The debate has returned with large language models, and it remains unresolved; this series treats claims about machine "understanding" as open, and claims about measured capability as testable.

### Moravec's paradox

Hans Moravec observed in the 1980s that what is hard for people (chess, algebra) proved easy for computers, while what is effortless for a toddler (recognizing objects, walking, picking things up) proved extremely hard. Deep learning has largely solved perception, but physical dexterity in messy, unstructured settings remains one of the field's hardest problems.

### Four recurring limitations

- **Distribution shift.** Models learn from a training distribution and can fail quietly when the world changes: new customers, new camera hardware, new slang.
- **Shortcuts.** Models exploit whatever correlates with the answer, including accidents. An image classifier can learn to recognize the background or a watermark instead of the object.
- **Adversarial examples.** Szegedy and colleagues showed in 2013 that tiny, carefully chosen changes to an input, invisible to people, can flip a neural network's prediction.
- **Confident errors.** Language models can produce fluent, plausible and false statements, often called *hallucinations*. A model whose stated confidence matches its actual accuracy is called *calibrated*; many are not.

### Measuring capability honestly

Benchmarks are the field's main measuring tool, and they have well-known weaknesses. They *saturate* as models improve, test data can leak into training data (*contamination*, chapter 16.16), and optimizing hard for one number invites Goodhart's law: when a measure becomes a target, it stops being a good measure. Serious evaluation combines held-out tests, tests built after the model was trained, realistic tasks, and systematic analysis of failures.

## [L5] Is it an AI problem?

Many AI projects fail not because the model is weak but because the problem never needed AI, or lacked the data to support it. Run these seven questions before committing a team.

| # | Question | If yes | If no |
| --- | --- | --- | --- |
| 1 | Can the decision be written as exact, stable rules? | Write software; it is cheaper, testable and explainable | Learning may help; continue |
| 2 | Do you have data that reflects the decision, including outcomes? | Learning is feasible | Collect data first, or keep the decision with people |
| 3 | Can you tolerate some wrong answers? | Proceed, with guardrails sized to the cost of an error | Use AI only to assist a human, or under hard constraints |
| 4 | Is the pattern stable over time? | Plan occasional retraining | Budget for monitoring and frequent retraining (18.6) |
| 5 | Must each decision be explained to someone? | Favor interpretable models and documentation (19.9) | Wider choice of models |
| 6 | Is a simple baseline already good enough? | Ship the baseline | The extra cost of AI may be justified |
| 7 | Is there enough volume to repay the cost? | Build or buy | Reconsider; a person or a rule may be cheaper |

A rough value model makes question 7 concrete: the yearly value of an AI system is the number of decisions it makes, times the improvement per decision over the current method, minus the costs of building, running and maintaining it, and of its mistakes.

```math
\text{Value per year} \approx N_{\text{decisions}} \times \Delta_{\text{value per decision}} - \big(C_{\text{build}} + C_{\text{run}} + C_{\text{maintain}} + C_{\text{errors}}\big)
```

Today the first decision is often build versus buy: many tasks that once needed a custom model can now be handled by calling a general-purpose model through an API (Part XVII). Custom training pays off when the data is proprietary, the volume is high, the latency or cost budget is tight, or the task is narrow and well defined (19.6).

## [L6] Frontier: defining and measuring general intelligence

There is no agreed definition of artificial general intelligence, and the disagreement is not just about words: each definition implies a different way to measure progress.

- **Breadth of human-level skill.** AGI as a system at least as capable as a person at most tasks. This is the most common informal definition, but it depends on which tasks are counted.
- **Levels instead of a threshold.** [Morris and colleagues at Google DeepMind (ICML 2024)](https://arxiv.org/abs/2311.02462) proposed rating systems on two separate axes, depth of performance and breadth of generality, plus a separate scale of autonomy, much as self-driving cars are rated by levels. Their principles include judging capabilities rather than mechanisms, and defining stages along the way rather than one endpoint.
- **Skill-acquisition efficiency.** [Chollet (2019)](https://arxiv.org/abs/1911.01547) argued that measuring skill at fixed tasks is misleading, because skill can be bought with unlimited training data and built-in knowledge. He defined intelligence instead as how efficiently a system acquires new skills, relative to its prior knowledge and experience, and introduced the Abstraction and Reasoning Corpus (ARC), a set of visual puzzles designed to require only priors close to those humans are born with.

**Why measurement is hard.** Capabilities are uneven: a model can solve advanced problems and fail at simple ones nearby. Benchmarks saturate and leak into training data. And a score on a static test says little about reliability over long, open-ended tasks, which is what matters for autonomous agents.

**Open questions.** Whether scaling models and training them with reinforcement learning leads to general reasoning, or whether new ideas are needed; why models still need far more data than people to learn many skills; whether and how models build internal *world models*; and how to keep increasingly general systems aligned with human intentions (chapter 16.18). Questions about machine consciousness and moral status are debated by philosophers and remain open.

## Summary

- AI is the goal of making machines act intelligently; machine learning achieves it by learning from data; deep learning does so with large neural networks.
- A program learns when its performance P at tasks T improves with experience E. Naming T, P and E starts every project.
- Modern AI builds rational agents that maximize an expected performance measure. Design starts by classifying the agent and its environment (PEAS, seven properties).
- Judge AI by measured behavior on new data, and expect four failure modes: distribution shift, shortcuts, adversarial inputs and confident errors.
- Not every problem needs AI: test it against the seven-question checklist first.
- There is no agreed definition of general intelligence; leading proposals measure breadth and depth of skill, or the efficiency of learning new skills.

### Glossary

| Term | Meaning |
| --- | --- |
| Artificial intelligence (AI) | The effort to make machines do things that would need intelligence if a person did them |
| Machine learning (ML) | AI that learns its behavior from data instead of hand-written rules |
| Deep learning | Machine learning with large, many-layered neural networks |
| Narrow AI | A system that is skilled at one task or a small family of tasks |
| Artificial general intelligence (AGI) | A hypothetical system matching people across most thinking tasks; definitions vary |
| Agent | Anything that perceives an environment and acts on it |
| Rational agent | An agent that chooses the action with the best expected outcome, given what it has perceived |
| PEAS | Performance measure, Environment, Actuators, Sensors: a way to specify an agent's task |
| Turing test | Judging a machine intelligent if, in conversation, it cannot be told apart from a person |
| Distribution shift | A change between the data a model learned from and the data it meets in use |
| Hallucination | A fluent but false statement produced by a language model |
| Calibration | How well a model's stated confidence matches how often it is actually right |
| Contamination | Test data that leaked into training data, inflating benchmark scores |

## Exercises

**L1**

1. List five AI systems you used this week. For each, say whether you think it learned from data or follows hand-written rules, and why.
2. Give one task better solved by rules and one better solved by learning, and explain the difference.

**L2**

3. Write T, P and E for a music recommender, a credit-card fraud detector and a translation app.
4. Write a PEAS description for a warehouse robot that picks items from shelves.

**L3**

5. Classify the environments of a video recommender, the game of Go, and an automated stock-trading program on all seven properties.
6. Which agent design suits a robot vacuum cleaner? Justify it, and say what it would need to become a learning agent.

**L4**

7. In about 200 words each, make the strongest case for Searle's Chinese Room argument and for the systems reply.
8. Find a documented case of shortcut learning, and explain what the model learned instead of the intended pattern.

**L5**

9. Apply the seven-question checklist to "use AI to approve employee expense reports", and write a one-paragraph recommendation.

**L6**

10. Compare the Levels of AGI framework with Chollet's definition: what would each count as progress? Design a small test that separates skill from skill-acquisition efficiency.

### Answer sketches

**3.** Recommender: T = choose the next tracks; P = listening time, skips, long-term retention; E = listening histories. Fraud detector: T = flag suspicious transactions; P = share of fraud caught for a fixed number of human reviews; E = past transactions labeled by investigations and chargebacks. Translation: T = translate text; P = human quality ratings or automatic metrics; E = texts paired with their translations.

**5.** Video recommender: partially observable (the viewer's mood and intent are hidden), multi-agent (viewers and creators adapt), stochastic, sequential (today's recommendations shape tomorrow's behavior, creating feedback loops), dynamic, discrete items. Go: fully observable, two players competing, deterministic, sequential, static without a clock, discrete. Trading program: partially observable, multi-agent and competitive, stochastic, sequential, dynamic, effectively continuous.

**9.** Rules should enforce policy (spending limits, allowed categories). Learning helps rank reports by risk, if past audits provide labeled examples of problems. Errors cost money but are mostly reversible. A sound design auto-approves low-risk reports by rule, uses a model to rank the rest for human review, and measures success against the current audit process.

## Interview questions

**L2. What is the difference between AI, machine learning and deep learning?** AI is the goal; machine learning is the approach of learning from data; deep learning is machine learning with large neural networks. A strong answer adds an example of AI that is not machine learning, such as a chess engine using search with a hand-tuned evaluation.

**L3. How do you decide between rules and machine learning?** Rules when the logic is exact, stable and must be audited step by step; learning when the pattern is too complex to write down or keeps changing, and labeled data exists. Hybrids are common: learned scores, rule-based limits.

**L4. What is distribution shift, and how would you detect it?** A change between training and live data, in the inputs, in the relationship between inputs and outputs, or in the label frequencies. Detect it by monitoring input statistics, prediction distributions and, when labels arrive, accuracy over time (18.6).

**L5. A senior executive asks for "AI in the product". How do you respond?** Turn it into a problem statement: which decision, what metric, what data, what baseline, what error cost. Run the checklist, estimate value against cost, and propose a small pilot with a clear success criterion. Saying "we should not use AI here" is sometimes the most valuable answer.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1 | Melanie Mitchell, *Artificial Intelligence: A Guide for Thinking Humans* (2019) | A clear, balanced tour of what AI can and cannot do, for non-specialists |
| L2–L4 | Russell and Norvig, *Artificial Intelligence: A Modern Approach*, 4th edition, chapters 1–2 | The standard textbook's treatment of definitions, agents and environments |
| L3 | Tom Mitchell, *Machine Learning* (1997), chapter 1 | The origin of the T, P, E definition of learning |
| L4 | Alan Turing, "Computing Machinery and Intelligence", *Mind* (1950); John Searle, "Minds, Brains, and Programs", *Behavioral and Brain Sciences* (1980) | The two founding texts of the debate about machine intelligence |
| L6 | [Chollet, "On the Measure of Intelligence" (2019)](https://arxiv.org/abs/1911.01547); [Morris et al., "Levels of AGI" (ICML 2024)](https://arxiv.org/abs/2311.02462) | Two influential proposals for defining and measuring general intelligence |

---

[Contents](../README.md) · [Part 0](README.md) · [← 0.1 How to use this series](01-how-to-use-this-series.md) · [0.3 A history of AI →](03-a-history-of-ai.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
