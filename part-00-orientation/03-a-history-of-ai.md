# 0.3 A History of AI

[Contents](../README.md) · [Part 0](README.md) · [← 0.2 What AI is](02-what-ai-is.md) · [0.4 The map of the field →](04-the-map-of-the-field.md) · [Code](code/)

AI's history is a cycle of bold promises, disappointments and comebacks. Each comeback was driven by a new combination of three ingredients: better ideas, more data and more computing power. Knowing that cycle is the best protection against both hype and dismissal.

## Level map

This chapter needs no background. Later chapters refer back to its eras when they introduce each method.

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1–L2 | The big idea, the story | Tell the story of AI from 1943 to today, and place any method in its era |
| L3 | + Why the field moves in cycles | Explain how ideas, data and compute drove each comeback |
| L5 | + Lessons for practitioners and leaders | Use history to judge new claims and plan AI investments |
| L6 | + Open debates | Argue the unresolved questions that history keeps reopening |

## [L1] The big idea

AI has advanced in waves. Twice, researchers promised more than the technology could deliver, funding collapsed, and the field entered an "AI winter". The current boom began around 2012, when neural networks, large datasets and fast graphics chips came together, and it has accelerated since.

![Seventy years of AI: two winters, then a deep-learning boom. Era boundaries are conventional; historians draw them a few years apart](images/03-1-seventy-years-of-ai-two-winters.png)

*Era boundaries are conventional; historians draw them a few years apart*

Three ingredients explain almost every turn in the story:

- **Ideas:** new algorithms and architectures, such as backpropagation, convolutional networks or the Transformer.
- **Data:** large collections of examples, such as the ImageNet image dataset or most of the public web.
- **Compute:** faster hardware, especially the graphics processors (GPUs) originally built for video games.

Good ideas often waited decades for the data and compute that made them work. Neural networks were invented in the 1940s and 1950s, but only became dominant in the 2010s.

## [L1–L2] The story, era by era

### 1943–1956: Foundations

In **1943**, Warren McCulloch and Walter Pitts described an idealized neuron as a simple logical unit and showed that networks of them could compute logical functions: the first artificial neural network, on paper. In **1949**, Donald Hebb proposed that connections between neurons strengthen when they fire together, an early theory of learning. In **1950**, Alan Turing asked "Can machines think?" and proposed his imitation game, now called the Turing test. In **1955–56**, Allen Newell, Herbert Simon and Cliff Shaw built the Logic Theorist, a program that proved mathematical theorems. The field got its name from the **1956** Dartmouth summer workshop, organized by John McCarthy, Marvin Minsky, Nathaniel Rochester and Claude Shannon, whose proposal coined the term "artificial intelligence".

### 1956–1974: Early enthusiasm

Two approaches grew side by side. *Symbolic AI* represented knowledge as symbols and rules and searched through possibilities; McCarthy created the LISP language for it in **1958**. *Connectionism* built learning machines inspired by neurons: Frank Rosenblatt's **perceptron** (1957–58) learned to classify simple images. In **1959**, Arthur Samuel's checkers program improved by playing against itself, and Samuel popularized the term "machine learning". Joseph Weizenbaum's **ELIZA** (1966) imitated a therapist with simple pattern matching, and users attributed far more understanding to it than it had. Predictions were bold: leading researchers forecast human-level AI within a generation. In **1969**, Minsky and Seymour Papert's book *Perceptrons* proved that a single-layer perceptron cannot learn some simple functions, such as XOR, and enthusiasm for neural networks faded.

### 1974–1980: The first AI winter

Progress fell far short of the promises. Problems that looked easy, such as translating language or understanding images, exploded in difficulty once programs left their toy examples: the *combinatorial explosion*. In the UK, the **1973** Lighthill report concluded that AI had failed to meet its goals, and government funding was cut sharply; US funding for undirected research also tightened. Researchers learned to avoid the very words "artificial intelligence".

### 1980–1987: The expert systems boom

*Expert systems* captured the knowledge of specialists as hundreds or thousands of if-then rules. XCON, used by Digital Equipment Corporation from **1980** to configure computer orders, reportedly saved the company millions of dollars a year. Japan launched its ambitious Fifth Generation Computer project in **1982**, and companies sold specialized LISP machines. Meanwhile, neural networks quietly returned: John Hopfield's networks (**1982**) and, in **1986**, the backpropagation paper by David Rumelhart, Geoffrey Hinton and Ronald Williams, which showed how to train networks with hidden layers (Part XIII).

### 1987–1993: The second AI winter

Expert systems proved brittle: they failed on cases their rules did not anticipate, and maintaining thousands of hand-written rules became expensive. The market for LISP machines collapsed in **1987** as ordinary workstations caught up, and much of the AI industry went with it. The Fifth Generation project ended without reaching its goals.

### 1993–2012: Statistical machine learning

The field rebuilt itself on probability, statistics and optimization, with careful evaluation on shared datasets. Key results: Yann LeCun's convolutional networks read handwritten digits (**1989**, and LeNet-5 with the MNIST dataset in **1998**); support vector machines (**1995**, Corinna Cortes and Vladimir Vapnik); long short-term memory networks (**1997**, Sepp Hochreiter and Jürgen Schmidhuber); random forests (**2001**, Leo Breiman). IBM's Deep Blue beat world chess champion Garry Kasparov in **1997**, using search and hand-tuned evaluation rather than learning. Machine learning moved into products: spam filters, search ranking, recommendations, fraud detection. Behind the scenes, the ingredients of the next boom accumulated: NVIDIA released CUDA for general-purpose GPU programming in **2007**, and the **ImageNet** dataset of millions of labeled images appeared in **2009**.

### 2012–2017: Deep learning

In **2012**, AlexNet, a convolutional network by Alex Krizhevsky, Ilya Sutskever and Geoffrey Hinton trained on GPUs, won the ImageNet competition with a top-5 error rate of about 15%, against about 26% for the runner-up. Within a few years deep learning dominated vision, speech and translation. Milestones followed quickly: word embeddings (word2vec, **2013**), deep reinforcement learning that played Atari games from pixels (**2013–15**), generative adversarial networks (**2014**), attention for translation (**2014**), residual networks with over 100 layers (**2015**), and DeepMind's AlphaGo defeating Go champion Lee Sedol 4–1 in **2016**, a decade earlier than many experts expected.

### 2017–2022: Transformers and foundation models

The **2017** paper "Attention Is All You Need" introduced the Transformer, an architecture that processes whole sequences in parallel and scales efficiently (chapter 14.6). Pretrained on huge text collections, Transformers became general-purpose *foundation models*: BERT and the first GPT (**2018**), GPT-2 (**2019**) and GPT-3 (**2020**, 175 billion parameters), which could perform new tasks from a few examples in its prompt. *Scaling laws* (**2020**) showed that performance improved predictably with model size, data and compute. In science, DeepMind's AlphaFold 2 predicted protein structures with near-experimental accuracy (**2020**). Image generation advanced through models linking text and images (**2021**) and diffusion models such as Stable Diffusion (**2022**).

### 2022–today: Generative AI

ChatGPT, released on **30 November 2022**, brought conversational AI to the public at unprecedented speed, and many companies and labs followed with assistants of their own, both closed and with openly released weights. Models became *multimodal*, working with text, images, audio and video. In **2024**, the Nobel Prizes recognized the field: physics for John Hopfield and Geoffrey Hinton's foundational work on neural networks, chemistry in part for Demis Hassabis and John Jumper's work on AlphaFold. From late **2024**, *reasoning models*, trained with reinforcement learning to work through problems step by step before answering, sharply improved results in mathematics and programming. Through **2025–26**, the focus has widened to *agents*: systems that use tools, write and run code, and carry out multi-step tasks with growing autonomy. Chapter [0.7](07-the-ai-landscape-today.md) describes the current landscape in detail.

## [L3] Why the field moves in cycles

**Ideas wait for their ingredients.** Reverse-mode differentiation, the mathematical core of backpropagation, was described by Seppo Linnainmaa in 1970 and proposed for neural networks by Paul Werbos in 1974; it was popularized in 1986, yet deep networks only won decisively in 2012, once GPUs and ImageNet supplied the compute and data. Many "breakthroughs" are old ideas meeting new resources.

**General methods that use computation tend to win.** In his 2019 essay ["The Bitter Lesson"](http://www.incompleteideas.net/IncIdeas/BitterLesson.html), Richard Sutton argued that across chess, Go, speech and vision, approaches built on human knowledge eventually lost to general methods (search and learning) that improve as computation grows. The lesson is bitter because hand-crafted knowledge feels like progress, and pays off in the short term.

**Shared benchmarks focus effort, then saturate.** MNIST, ImageNet and later language benchmarks let researchers compare methods fairly and drove rapid progress. Each eventually saturated or was gamed, and the field had to build harder ones.

**Hype follows a recognizable pattern.** Success on a toy problem is extrapolated to the real world; the real world brings combinatorial explosion, messy data and rare cases; promised timelines slip; funding retreats. Both winters followed this pattern. What differs today is that AI already earns large revenues in deployed products, which makes a full collapse less likely, though not impossible.

## [L5] Lessons for practitioners and leaders

1. **A demo is not a deployment.** ELIZA convinced users it understood them in 1966. Judge systems on your real data distribution, including rare and adversarial cases, never on curated examples.
2. **Hand-built knowledge is brittle.** Expert systems failed on cases their rules did not cover. Today's equivalent is a pile of prompt rules and special cases; prefer learned components with monitoring and a way to improve from feedback.
3. **Bet on methods that improve with more data and compute,** but price them: the most scalable method is not always the most economical one for a given budget.
4. **Plan for the trough.** Fund projects with measured, near-term value that would survive a cooling of the market, alongside longer bets.
5. **Old ideas come back.** AlphaGo combined 1950s-style search with modern learning; today's language models call calculators, databases and code interpreters, a revival of symbolic tools. Keep a broad toolkit.

## [L6] Open debates that history has not settled

- **Symbols or neurons?** The rivalry between symbolic AI and connectionism is seventy years old. Neural networks won perception and language, but reliable reasoning, planning and verification remain contested ground. *Neurosymbolic* approaches combine the two, and language models that call external tools can be seen as one practical form of that combination.
- **Will scaling continue?** Performance has improved predictably with scale, but limits are visible: the supply of high-quality text, the cost and energy of training, and diminishing returns on some tasks. Spending more computation at answer time (reasoning models) is one response; whether new paradigms are needed is debated.
- **Is another winter coming?** One side points to real revenues, wide adoption and steady capability gains; the other to high costs, unreliable agents and expectations that may again outrun results. History suggests watching the gap between promises and measured value.
- **Who invented what?** Many core ideas, including backpropagation, convolutional networks and attention, had several independent originators. Credit in AI history is contested, and careful work cites the earliest sources, not just the most famous.

## Milestones

A reference list of the events this series refers to most, newest first.

| Year | Milestone | Why it mattered |
| --- | --- | --- |
| 2024 | Nobel Prizes: physics to Hopfield and Hinton; chemistry in part to Hassabis and Jumper | Recognition of neural networks and of AlphaFold |
| 2024 | Reasoning models trained with reinforcement learning | Large gains in mathematics and programming |
| 2022 | ChatGPT released (30 November) | Generative AI reaches the general public |
| 2022 | Stable Diffusion | High-quality image generation with openly released weights |
| 2020 | GPT-3, scaling laws, AlphaFold 2 | Learning tasks from a prompt; predictable gains from scale; protein structures |
| 2018 | BERT and the first GPT | Pretrained Transformers transform language processing |
| 2017 | The Transformer | The architecture behind modern foundation models |
| 2016 | AlphaGo defeats Lee Sedol | Learning plus search masters Go |
| 2015 | Residual networks | Networks with over 100 layers become trainable |
| 2014 | GANs; attention for translation | Modern generative modeling; the seed of the Transformer |
| 2013 | word2vec; deep Q-networks | Learned word meanings; reinforcement learning from raw pixels |
| 2012 | AlexNet wins ImageNet | The start of the deep-learning boom |
| 2009 | ImageNet dataset | Labeled data at the scale deep learning needed |
| 2007 | NVIDIA CUDA | GPUs become programmable for general computation |
| 2001 | Random forests | Robust, accurate ensemble learning |
| 1998 | LeNet-5 and the MNIST dataset | Convolutional networks read handwriting |
| 1997 | Deep Blue defeats Kasparov; LSTM | Search beats a world champion; memory for recurrent networks |
| 1995 | Support vector machines | Margin-based learning with strong theory |
| 1987 | LISP machine market collapses | The second AI winter begins |
| 1986 | Backpropagation popularized | Multilayer neural networks become trainable |
| 1980 | XCON in use at DEC | Expert systems pay off commercially |
| 1973 | Lighthill report | The first AI winter begins in the UK |
| 1969 | *Perceptrons* by Minsky and Papert | The limits of single-layer networks |
| 1966 | ELIZA | The illusion of understanding |
| 1959 | Samuel's checkers program | A program that improves by playing; "machine learning" popularized |
| 1957–58 | Rosenblatt's perceptron | The first neural network that learns |
| 1956 | Dartmouth workshop | AI becomes a named field |
| 1950 | Turing's imitation game | A behavioral test for machine intelligence |
| 1943 | McCulloch–Pitts neuron | The first mathematical model of a neural network |

## Summary

- AI has moved in booms and winters: foundations (1943–56), early enthusiasm, a first winter (1974–80), expert systems, a second winter (1987–93), statistical ML, deep learning (from 2012), foundation models (from 2017) and generative AI (from 2022).
- Comebacks came when ideas met the data and compute they needed; neural networks waited decades.
- General methods that scale with computation have repeatedly beaten hand-crafted knowledge.
- Winters followed overpromising on toy successes; demos are not deployments.

## Exercises

1. **L1.** Pick one milestone from the table and explain, in three sentences, what changed because of it.
2. **L2.** For each AI winter, name the promise that was not kept and the technical reason it failed.
3. **L3.** Choose a method that waited years between invention and success (for example convolutional networks). What data and compute did it lack, and when did they arrive?
4. **L4.** Read Sutton's "The Bitter Lesson" and write the strongest counter-argument you can.
5. **L5.** A vendor promises fully autonomous customer support within six months. Using this chapter's lessons, list the questions you would ask before signing.
6. **L6.** Trace the history of one idea with several independent originators (backpropagation, convolution or attention), citing the earliest sources you can find.

## Interview questions

**L3. Why did deep learning take off around 2012, when neural networks are decades old?** Three ingredients arrived together: large labeled datasets (ImageNet), cheap parallel compute (GPUs programmable through CUDA), and practical techniques for training deep networks (such as better activations, initialization and regularization). AlexNet's large margin on ImageNet in 2012 made the shift undeniable.

**L5. What does AI history teach about evaluating a new AI product?** Judge it on your real data, including rare cases, not on demos; ask how it fails and how it improves; check whether its value survives realistic costs. Both AI winters followed impressive demonstrations that did not generalize.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1 | Michael Wooldridge, *A Brief History of Artificial Intelligence* (2020) | A short, readable history by a leading researcher |
| L2 | Nils Nilsson, *The Quest for Artificial Intelligence* (2010) | A detailed history by one of the field's pioneers |
| L3 | Richard Sutton, ["The Bitter Lesson"](http://www.incompleteideas.net/IncIdeas/BitterLesson.html) (2019) | A two-page essay on why general, scalable methods keep winning |
| L4 | Russell and Norvig, *Artificial Intelligence: A Modern Approach*, chapter 1 | The textbook history, linked to the technical ideas |
| L6 | Jürgen Schmidhuber, "Deep Learning in Neural Networks: An Overview", *Neural Networks* (2015) | A heavily referenced account of who first proposed which deep-learning idea |

---

[Contents](../README.md) · [Part 0](README.md) · [← 0.2 What AI is](02-what-ai-is.md) · [0.4 The map of the field →](04-the-map-of-the-field.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
