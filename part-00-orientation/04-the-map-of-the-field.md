# 0.4 The Map of the Field

[Contents](../README.md) · [Part 0](README.md) · [← 0.3 A history of AI](03-a-history-of-ai.md) · [0.5 The ML recipe →](05-the-ml-recipe.md) · [Code](code/)

AI contains machine learning, which contains deep learning; data science overlaps all three but reaches beyond AI. Within machine learning, methods divide mainly by the feedback the learner receives: correct answers, no answers, or rewards.

## Level map

This chapter needs no background. It names the parts of the field that later parts cover in depth.

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1–L2 | The big idea, paradigms and tasks | Place any AI method on the map and name its paradigm and task |
| L3 | + Formal definitions | State each paradigm precisely, and classify methods along other axes |
| L4 | + The rest of AI | Recognize when a problem calls for search, logic or control instead of learning |
| L5–L6 | + Choosing a paradigm, frontier | Pick a paradigm for a real problem, and explain how foundation models combine them |

## [L1] The big idea

![AI contains machine learning, which contains deep learning. The map of the field · nested areas, with data science overlapping](images/04-1-ai-contains-machine-learning-which-contains.png)

*The map of the field · nested areas, with data science overlapping*

- **Artificial intelligence** is the whole goal: machines that act intelligently, by any method. Chess engines that search through moves, route planners and rule-based systems are AI without learning from data.
- **Machine learning** is the part of AI where behavior is learned from data.
- **Deep learning** is the part of machine learning that uses neural networks with many layers. It dominates images, audio and language.
- **Foundation models** are very large deep-learning models pretrained on broad data and then adapted to many tasks, such as the large language models behind chat assistants.
- **Data science** turns data into insight and decisions. It uses machine learning, but also statistics, data engineering, visualization and communication, much of it outside AI.

## [L1–L2] Learning paradigms and common tasks

A learning method is first classified by its *paradigm*, the kind of feedback it learns from, and then by its *task*, the kind of output it produces.

### Paradigms

| Paradigm | What the learner gets | What it learns | Example | Covered in |
| --- | --- | --- | --- | --- |
| Supervised | Inputs paired with correct outputs (labels) | A mapping from inputs to outputs | Predicting house prices; spam filtering | Parts XII, XIII |
| Unsupervised | Inputs only | Structure: groups, compact summaries, the shape of the data | Finding customer segments | Part XII |
| Self-supervised | Inputs only, from which it creates its own targets | General-purpose representations | Predicting the next word of a text (how language models are pretrained) | Parts XIV, XVI |
| Semi-supervised | A few labeled examples and many unlabeled ones | A mapping, helped by the unlabeled data's structure | Classifying medical images when few have diagnoses | Part XIV |
| Reinforcement | Rewards and penalties for its actions | A policy: what to do in each situation | Game playing; tuning chat assistants with human feedback | Part XV |

### Common tasks

| Task | Output | Example | Chapter |
| --- | --- | --- | --- |
| Regression | A number | Tomorrow's electricity demand | 12.1 |
| Classification | A category | Is this transaction fraud? | 12.3 |
| Ranking | An ordering | Search results, recommendations | 12.14 |
| Clustering | Group memberships | Customer segments | 12.10 |
| Dimensionality reduction | A compact representation | Compressing 1,000 measurements into 10 factors | 12.11 |
| Anomaly detection | An unusualness score | A failing machine in a factory | 12.15 |
| Forecasting | Future values of a series | Next quarter's sales | 12.13 |
| Generation | New data | Text, images, audio, code | Part XVI |
| Control | Actions over time | A robot arm, a game-playing agent | Part XV |

## [L3] Formal definitions

Each paradigm is defined by what data it receives and what objective it optimizes. Assume examples are drawn independently from an unknown distribution P.

**Supervised learning.** Given labeled pairs, find a function f that minimizes the expected loss ℓ on new pairs from the same distribution:

```math
\mathcal{D} = \{(\mathbf{x}_i, y_i)\}_{i=1}^{n} \sim P(\mathbf{x}, y), \qquad f^{\ast} = \arg\min_{f \in \mathcal{F}} \; \mathbb{E}_{(\mathbf{x}, y) \sim P}\big[\ell(f(\mathbf{x}), y)\big]
```

**Unsupervised learning.** Given inputs only, estimate the distribution itself, or a structure that summarizes it, such as cluster assignments or low-dimensional codes z = g(x):

```math
\mathcal{D} = \{\mathbf{x}_i\}_{i=1}^{n} \sim P(\mathbf{x}), \qquad \hat{p} = \arg\max_{p_\theta} \; \sum_{i} \log p_\theta(\mathbf{x}_i) \quad \text{(density estimation, one common form)}
```

**Self-supervised learning.** Turn unlabeled data into a supervised problem by hiding part of each input and predicting it from the rest. For a language model, the target is the next token given the previous ones:

```math
\max_\theta \; \sum_{i} \sum_{t} \log p_\theta\big(x_{i,t} \mid x_{i,1}, \dots, x_{i,t-1}\big)
```

**Reinforcement learning.** An agent interacts with an environment described as a Markov decision process (states S, actions A, transition probabilities P, rewards R, discount γ), and learns a policy π that maximizes expected discounted reward:

```math
\pi^{\ast} = \arg\max_{\pi} \; \mathbb{E}_{\pi}\Big[\sum_{t=0}^{\infty} \gamma^{t} r_t\Big], \qquad 0 \le \gamma \lt 1
```

The key difference from supervised learning: the agent's own actions determine which data it sees, and rewards can arrive long after the actions that earned them.

### Other ways to classify methods

| Axis | One side | Other side | Example pair |
| --- | --- | --- | --- |
| What is modeled | *Generative*: models how the data is produced, p(x, y) or p(x) | *Discriminative*: models only the answer given the input, p(y \| x) | Naive Bayes vs logistic regression |
| Model size | *Parametric*: a fixed number of parameters | *Nonparametric*: complexity grows with the data | Linear regression vs k-nearest neighbors |
| How data arrives | *Batch*: learn once from a fixed dataset | *Online*: update continuously as data streams in | Closed-form least squares vs recursive least squares |
| What is predicted | *Inductive*: a rule for any future input | *Transductive*: predictions only for given unlabeled points | A classifier vs label propagation on a fixed graph |
| Uncertainty | *Frequentist*: parameters are fixed unknowns | *Bayesian*: parameters have probability distributions | Maximum likelihood vs posterior inference |

## [L4] The rest of AI, and neighboring fields

Not every AI problem is a learning problem. Several older branches of AI remain essential, increasingly in combination with machine learning.

| Area | What it does | Where you meet it today |
| --- | --- | --- |
| Search | Explores possible sequences of actions to find a good one | Route planning, game engines, combined with learning in AlphaGo |
| Planning and scheduling | Builds sequences of actions to reach goals under constraints | Logistics, robotics, the planning step of AI agents |
| Constraint satisfaction and optimization | Finds assignments that satisfy rules and optimize objectives | Timetabling, chip design, supply chains |
| Knowledge representation and reasoning | Encodes facts and rules so that a program can draw conclusions | Knowledge graphs, verification, rules engines |
| Probabilistic reasoning | Reasons under uncertainty with explicit probability models | Diagnosis, risk models, sensor fusion |
| Natural language processing | Understands and produces human language | Translation, search, assistants (now mostly deep learning) |
| Computer vision | Interprets images and video | Inspection, medical imaging, self-driving |
| Speech | Recognizes and synthesizes spoken language | Voice assistants, transcription |
| Robotics | Perceives, plans and acts in the physical world | Warehouses, surgery, manufacturing |

**Neighboring fields that machine learning borrows from:**

- **Statistics:** estimation, uncertainty, experimental design. Much of classical ML is statistics with a focus on prediction.
- **Optimization:** every learning algorithm minimizes something (chapter [1.9](../part-01-mathematical-foundations/09-optimization.md)).
- **Information theory:** entropy and cross-entropy become loss functions (chapter [1.10](../part-01-mathematical-foundations/10-information-theory.md)).
- **Control theory:** feedback, stability and state estimation, close cousins of reinforcement learning.
- **Neuroscience and cognitive science:** inspiration for neural networks, attention and reinforcement learning.
- **Computer systems:** distributed computing, hardware and compilers, which make large-scale learning possible.

## [L5] Choosing a paradigm in practice

The paradigm usually follows from one question: what feedback can you get, and at what cost?

| Your situation | Start with |
| --- | --- |
| You have recorded outcomes for the decision you want to automate | Supervised learning, which covers most business machine learning |
| Labels are expensive, but unlabeled data is plentiful | A pretrained foundation model plus a few labels; semi-supervised learning; active learning to choose which examples to label |
| There are no labels and the goal is insight | Unsupervised learning, with an agreed way to judge whether the structure found is useful |
| Your decisions change the data you see next (pricing, recommendations, control) | Contextual bandits first; full reinforcement learning only with a simulator or a safe way to explore |
| The output is new content (text, images, code) | A foundation model, prompted or fine-tuned (Parts XVI and XVII) |
| Exact rules and hard constraints dominate | Search, optimization or rules, possibly with learned components |

**The most common failure is the label, not the algorithm.** Teams predict what is easy to record instead of what they care about: clicks instead of satisfaction, arrests instead of crime, approvals instead of good loans. Agree on the label, and how it relates to the real goal, before choosing a model.

## [L6] Frontier: foundation models blend the paradigms

The paradigms in this chapter used to be separate research fields. In a modern foundation model they are stages of one pipeline:

1. **Self-supervised pretraining** on vast unlabeled data, for example predicting the next token of text.
2. **Supervised fine-tuning** on demonstrations of the desired behavior.
3. **Reinforcement learning** from human preferences or from automatically verifiable rewards, such as passing tests or reaching a correct answer (chapters 16.11 and 16.12).

Two further developments blur the lines. *In-context learning* lets a trained model pick up a new task from examples in its prompt, without changing its weights, so part of "learning" happens at inference time. And research on *world models* explores learning by predicting how environments evolve, sometimes in an abstract representation space rather than in raw pixels or tokens. Open questions include which training objectives produce reliable reasoning, and how to approach human-like data efficiency.

## Summary

- AI contains machine learning, which contains deep learning, which contains foundation models; data science overlaps machine learning and reaches beyond AI.
- Learning paradigms differ by feedback: correct answers (supervised), none (unsupervised), self-made targets (self-supervised), a mix (semi-supervised), or rewards (reinforcement).
- Tasks differ by output: numbers, categories, orderings, groups, compact codes, anomalies, forecasts, new content, actions.
- Choose the paradigm from the feedback you can get, and get the label right before anything else.
- Foundation models chain self-supervised, supervised and reinforcement learning into one pipeline.

### Glossary

| Term | Meaning |
| --- | --- |
| Paradigm | The kind of feedback a learner receives |
| Supervised learning | Learning from inputs paired with correct outputs |
| Unsupervised learning | Learning structure from inputs alone |
| Self-supervised learning | Learning by predicting hidden parts of the input from the rest |
| Semi-supervised learning | Learning from a few labeled and many unlabeled examples |
| Reinforcement learning | Learning a policy from rewards for actions |
| Generative model | A model of how data is produced, which can create new examples |
| Discriminative model | A model of the answer given the input, and nothing more |
| Parametric model | A model with a fixed number of parameters |
| Nonparametric model | A model whose complexity grows with the data |
| Foundation model | A large model pretrained on broad data and adapted to many tasks |
| Data science | Turning data into insight and decisions, with statistics, ML, engineering and communication |

## Exercises

1. **L1.** Place each on the map (AI, ML, deep learning, foundation model): a chess engine that searches moves; a spam filter using word counts; a face-recognition network; a chat assistant.
2. **L2.** Name the paradigm and task for: predicting a patient's length of stay; grouping news articles by topic; a robot learning to walk; generating product descriptions.
3. **L3.** Write the training objective for a supervised classifier with cross-entropy loss, and for a self-supervised masked-word model.
4. **L4.** Give an AI problem that is best solved without learning at all, and justify it.
5. **L5.** A retailer wants to "use AI to set prices". Which paradigm would you start with, and why not full reinforcement learning?
6. **L6.** Explain how in-context learning challenges the distinction between training and inference.

## Interview questions

**L2. What is the difference between supervised and unsupervised learning?** Supervised learning has labeled outputs and learns a mapping; unsupervised learning has inputs only and learns structure. A strong answer adds self-supervised learning, which creates labels from the data itself and powers modern language models.

**L3. Generative versus discriminative models?** A generative model learns p(x, y) or p(x) and can produce data; a discriminative model learns only p(y | x). Discriminative models often classify better with plenty of data; generative models handle missing data, give density estimates and can sample.

**L5. When would you use reinforcement learning in a product?** Only when actions change future data and rewards, and you can explore safely: in a simulator, or with small, controlled changes. Contextual bandits usually come first, because they capture most of the value with far less risk.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1–L2 | James and colleagues, [*An Introduction to Statistical Learning*](https://statlearning.com), chapters 1–2 | The supervised/unsupervised distinction, gently |
| L2–L3 | Murphy, [*Probabilistic Machine Learning: An Introduction*](https://probml.github.io/pml-book/book1.html), chapter 1 | A rigorous tour of the paradigms |
| L4 | Sutton and Barto, [*Reinforcement Learning: An Introduction*](http://incompleteideas.net/book/the-book-2nd.html), chapter 1 | How reinforcement learning differs from the other paradigms; free online |
| L4 | Russell and Norvig, *Artificial Intelligence: A Modern Approach* | The non-learning areas of AI: search, planning, logic |
| L6 | Bommasani and colleagues, ["On the Opportunities and Risks of Foundation Models"](https://arxiv.org/abs/2108.07258) (2021) | The report that named and analyzed foundation models |

---

[Contents](../README.md) · [Part 0](README.md) · [← 0.3 A history of AI](03-a-history-of-ai.md) · [0.5 The ML recipe →](05-the-ml-recipe.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
