# 0.7 The AI Landscape Today

[Contents](../README.md) · [Part 0](README.md) · [← 0.6 Learning as function approximation](06-learning-as-function-approximation.md) · [0.8 Roles and careers →](08-roles-and-careers.md) · [Code](code/)

The AI industry is a stack: chips at the bottom, then data centers, then foundation models, then platforms and tools, then applications. As of late 2026, a few labs train the most capable closed models, open-weight models trail them closely, and capability is still rising quickly. **Last reviewed:** Nov 27, 2026. This chapter changes faster than any other in the series; facts below are dated and sourced.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1–L2 | The big idea, model families, snapshot | Describe the industry's layers and today's main kinds of models |
| L3 | + Open versus closed weights | Weigh open-weight against closed models for a project |
| L4 | + Compute | Explain what limits training and serving at scale |
| L5 | + Adoption and economics | Use current data to inform strategy and build-versus-buy decisions |
| L6 | + Open questions | Track the field yourself and judge new claims |

## [L1] The big idea

![The AI industry is a stack: chips at the bottom, applications at the top. The AI industry stack · 5 layers](images/07-1-the-ai-industry-is-a-stack.png)

*The AI industry stack · 5 layers*

Value and power are spread across the layers. Chipmakers and cloud providers supply computing power; a small number of labs spend billions of dollars training the largest models; platform companies make those models usable; and thousands of companies build applications on top. Most organizations work in the top two layers, calling models through an API or running open-weight models on rented hardware.

## [L1–L2] Model families today

Today's models fall into a handful of families. The first two dominate public attention; the rest quietly power many products.

| Family | What it does | Typical uses | Covered in |
| --- | --- | --- | --- |
| Large language models | Read and write text, follow instructions | Writing, question answering, summarizing, coding | 16.7–16.11 |
| Reasoning models | Spend extra computation working through a problem before answering | Mathematics, programming, planning, analysis | 16.12 |
| Multimodal models | Take in (and increasingly produce) images, audio and video as well as text | Reading documents and charts, voice conversations | 14.8, 16.15 |
| Image and video generators | Create images or video from a description | Design, marketing, media | 16.5, 16.15 |
| Speech models | Turn speech into text and text into speech | Transcription, voice assistants | 14.8 |
| Embedding models | Turn text or images into vectors that capture meaning | Search, recommendations, retrieval for chat assistants | 17.3 |
| Scientific models | Predict protein structures, material properties, weather | Drug discovery, materials science, forecasting | 0.3, 14.9 |
| Agents | Models that use tools over many steps to complete tasks | Coding agents, research assistants, computer use | 17.5, 19.5 |
| Robotics and world models | Perceive and act in the physical world, or simulate it | Warehouses, manufacturing, training robots in simulation | 15.8, 15.9 |

## [L2] A snapshot of the frontier, November 2026

Industry, not academia, now builds almost all frontier models: according to Stanford's 2026 AI Index, industry produced over 90% of the notable frontier models released in 2025 ([summary](https://www.digit.in/features/general/stanford-ai-index-2026-report-5-key-insights-on-ai-adoption-and-competency.html)). A sample of flagship releases from the month this chapter was last reviewed:

| Lab | Model | Released |
| --- | --- | --- |
| OpenAI | GPT-6.2 Astra and GPT-6.2 Sol | 17 November 2026 |
| Alibaba | Qwen4-Max | 16 November 2026 |
| Google | Gemini 4 Carbon (general availability) | 10 November 2026 |
| Anthropic | Claude Fable 5.2 | 9 November 2026 |
| Mistral AI | Mistral Large 4 | 29 October 2026 |

Sources: [November 2026 release log](https://moststarred.com/learn/ai-models/launches-2026-11); [Durability Curve release tracker](https://durabilitycurve.com/chart/); [Wikipedia: Mistral AI](https://en.wikipedia.org/wiki/Mistral_AI).

Among models with downloadable weights, independent trackers in mid-November 2026 ranked Moonshot AI's Kimi K3.1 Pro first ([BenchLM, 10 November](https://benchlm.ai/best/open-source-llm-comparison); [LLM Reference, 14 November](https://www.llmreference.com/best/open-source)), with models from DeepSeek, Zhipu (GLM), Alibaba (Qwen) and Xiaomi close behind. Treat any ranking as a snapshot: new flagships appear almost monthly, and the leaders change with them.

## [L3] Open versus closed weights

Three terms are often confused:

- **Closed models** are available only through the provider's API or apps; the weights stay private.
- **Open-weight models** publish their trained weights for download, under licenses that range from fully permissive (such as Apache 2.0 or MIT) to restrictive (limits on commercial use or on large companies).
- **Open-source AI**, in the strict sense of the Open Source Initiative's definition, also requires enough information about the training data and code for others to reproduce or substantially modify the system. Few frontier-scale models meet it.

**How close are they?** In April 2026, Artificial Analysis measured the best open-weight models within 3 to 6 points of the leading proprietary models on its intelligence index ([source](https://artificialanalysis.ai/articles/recent-open-weights-model-launches)). The gap has narrowed sharply since 2023, and in some domains, such as coding, open models now compete with closed ones.

| Factor | Closed model via API | Open-weight model, self-hosted |
| --- | --- | --- |
| Peak capability | Usually the highest available | Close behind, and sometimes level |
| Data control | Data goes to the provider, governed by contract | Can run entirely on your own infrastructure |
| Customization | Limited to what the provider offers | Full fine-tuning, distillation, inspection |
| Cost structure | Pay per token; no fixed costs | Hardware and staff costs; cheapest at high, steady volume |
| Operations | The provider handles serving and upgrades | You handle serving, scaling, security and updates |
| Licensing | Terms of service | Varies widely; read the license before building |
| Safety controls | Provider-side safeguards and policies | You are responsible for safeguards |
| Lock-in | Higher | Lower |

Many organizations use both: a closed frontier model for the hardest tasks, and open-weight models for high-volume, privacy-sensitive or specialized work.

## [L4] Compute: the chips and data centers underneath

Computing power is the scarcest input of frontier AI, and in late 2026 its market is shifting from one dominant supplier toward several.

- **NVIDIA GPUs** still dominate training and general-purpose inference, protected as much by their software ecosystem (CUDA, networking, libraries) as by the silicon. NVIDIA's Vera Rubin platform, successor to Blackwell, is in full production, with racks running at major clouds including CoreWeave, Google Cloud, Microsoft Azure, Oracle Cloud and Nebius ([Semiconductor Engineering](https://semiengineering.com/can-gpus-continue-to-dominate-ai-compute/)).
- **Custom accelerators** built by the cloud companies have taken about 20% of installed AI compute over the past three years, according to the same analysis. Google's TPUs are the most mature: its seventh generation, Ironwood, is designed first for inference, and in 2026 Google announced an eighth generation split into a training chip (TPU 8t) and an inference chip (TPU 8i) ([Tech Insider](https://tech-insider.org/nvidia-rubin-vs-google-tpu-8-ai-chip-race-2026)). Google now sells TPU capacity widely beyond its own services; Anthropic, for example, committed to up to one million TPUs ([Tom's Hardware](https://www.tomshardware.com/uk/tech-industry/semiconductors/custom-ai-asics-examined-from-broadcom-to-mtia)). Amazon (Trainium), Microsoft (Maia) and Meta (MTIA) have their own chips, and AMD's Instinct GPUs are the main merchant alternative to NVIDIA.

**What actually limits performance.** For training, the bottleneck is connecting tens of thousands of chips so they can work as one: interconnect bandwidth and reliability matter as much as raw speed. For inference, the bottleneck is usually memory bandwidth, because generating each token requires reading the model's weights, so high-bandwidth memory (HBM) is central to every modern accelerator. Chapters 13.10, 16.10 and 18.8 cover these mechanics.

**The physical limits.** Electricity supply, cooling and the time to build data centers now constrain how fast compute can grow, and energy use and environmental cost have become central questions in AI policy.

## [L5] Adoption and economics

Stanford's 2026 AI Index, published in April 2026, is the most comprehensive independent snapshot of the field. Its headline: capability is not plateauing ([AI Index 2026](https://hai.stanford.edu/ai-index/2026-ai-index-report)).

- **Capability.** On SWE-bench Verified, a benchmark of real software-engineering tasks, top scores rose from 60% to near 100% in a single year. Models met or exceeded human baselines on PhD-level science questions and competition mathematics, while still failing some simple tasks, such as reading analog clocks ([The Decoder](https://the-decoder.com/?p=34331)).
- **Adoption.** Organizational adoption of AI reached 88%, and four in five university students use generative AI.
- **Geography.** The gap between the leading US and Chinese models has nearly closed: as of March 2026, the top US model led China's best by just 2.7%.
- **Measurement.** Benchmarks struggle to keep up as models hit their ceilings, and some are flawed; one popular mathematics benchmark was found to have a 42% error rate ([MIT Technology Review](https://www.technologyreview.com/2026/04/13/1135675/want-to-understand-the-current-state-of-ai-check-out-these-charts/)).
- **Trust.** Public trust is lagging: in the United States, only 31% of people surveyed trust their government to regulate AI.

**Prices.** Prices for a given level of capability keep falling, while flagship prices vary widely. In one November 2026 comparison, Google's Gemini 4 Hydrogen was listed at $1.50 per million input tokens and $7.50 per million output tokens, while Anthropic's Claude Fable 5.2 was listed at $8 and $40 ([live comparison](https://dev.to/m1kulya/9-frontier-ai-models-tested-live-nov-2026-pricing-inversions-thinking-token-traps--1k2h)). Reasoning models can also consume many hidden "thinking" tokens, so the true cost per task can differ greatly from the list price per token.

**What this means for decisions.**

- Start with an API model to prove value quickly; move high-volume or sensitive workloads to open-weight or smaller models once the task is understood (19.6, 19.7).
- Do not choose models by public benchmarks alone; they saturate and can be flawed. Build a small evaluation set from your own tasks and rerun it whenever you consider a new model (17.7).
- Measure cost per completed task, not per token.
- Expect your chosen model to be superseded within months; design so that models can be swapped (19.4).

## [L6] Open questions

- **Returns to scale.** Capability is still rising quickly, but the cost of each step is rising too. Whether gains come mainly from bigger models, more reasoning computation at answer time, better data, or new ideas is debated.
- **Agent reliability.** Models now solve hard, self-contained tasks, yet long multi-step work in messy real environments remains error-prone. Reliability, not peak capability, may decide how much work agents actually take on.
- **Open versus closed.** Open weights spread capability and enable research and independence; they also make safeguards harder to enforce. How to balance these is contested among researchers and governments.
- **Work and skills.** The 2026 AI Index reported that employment of software developers aged 22 to 25 fell by about 20% in one year ([summary](https://www.digit.in/features/general/stanford-ai-index-2026-report-5-key-insights-on-ai-adoption-and-competency.html)); how much of this is caused by AI, and how labor markets will adjust, is an active research question.
- **Measurement.** Benchmarks are saturating and some are flawed, and many of the most capable models disclose the least about how they were trained. Better, independent evaluation is a recognized gap.

## How to keep this chapter current yourself

| Source | What it tracks | How often |
| --- | --- | --- |
| [Stanford AI Index](https://hai.stanford.edu/ai-index/2026-ai-index-report) | Capability, investment, adoption, policy, public opinion | Yearly |
| Epoch AI | Training compute, model sizes, hardware and cost trends | Continuously |
| Artificial Analysis | Model quality, speed and price across providers | Continuously |
| LMArena | Human preference rankings from blind comparisons | Continuously |
| Hugging Face | New open-weight model releases | Daily |
| Labs' own release notes and model cards | What each model can do, its limits and its safeguards | At each release |

A simple routine: once a month, scan release notes and one tracker; once a quarter, rerun your own evaluation set on the leading candidates; once a year, read the AI Index.

## Summary

- The AI industry is a stack: chips, data centers, foundation models, platforms and applications.
- Model families include language, reasoning, multimodal, generative media, speech, embedding, scientific and agentic models.
- Industry builds nearly all frontier models; new flagships ship almost monthly, and open-weight models trail the closed frontier by a small margin.
- NVIDIA dominates compute, but custom accelerators such as Google's TPUs are taking a growing share; power and cooling are now real limits.
- Capability is still accelerating and adoption is broad, while benchmarks, trust and governance lag behind.
- Decide with your own evaluations and cost per task, and design so models can be swapped.

## Exercises

1. **L1.** Place five AI products you know in the stack diagram. Which layer does each company mainly compete in?
2. **L2.** Pick one model family from the table and find a product that uses it. What would break if the model were twice as slow?
3. **L3.** For a hospital's internal document assistant, argue for a closed API model and then for an open-weight model. Which would you choose, and what would change your mind?
4. **L4.** Explain why generating text is usually limited by memory bandwidth rather than arithmetic speed.
5. **L5.** Build a ten-task evaluation set from your own work, and compare two current models on quality and cost per completed task.
6. **L6.** Update the snapshot table with the latest flagship from each lab, citing your sources and dates. What changed since November 2026?

## Interview questions

**L3. When would you choose an open-weight model over a closed API?** When data must stay on your infrastructure, when volume is high and steady enough that self-hosting is cheaper, when you need deep customization, or when you must avoid dependence on one vendor. Otherwise an API is usually faster to value. A strong answer mentions licenses and the cost of operating models yourself.

**L5. How do you pick a model for a new product?** Define the task and success metric; shortlist a few models across price points; evaluate them on a test set built from real cases; compare quality, latency and cost per completed task; and keep the choice swappable, because better options arrive every few months.

## Sources

All figures in this chapter come from the sources linked in each section, accessed on the review date above: Stanford HAI's 2026 AI Index and coverage of it (The Decoder, MIT Technology Review, Digit), Artificial Analysis, Semiconductor Engineering, Tech Insider, Tom's Hardware, Wikipedia, and model-release trackers (Most Starred, Durability Curve, BenchLM, LLM Reference, a DEV Community price comparison). Trackers run by small independent sites can contain errors; cross-check any number you rely on.

---

[Contents](../README.md) · [Part 0](README.md) · [← 0.6 Learning as function approximation](06-learning-as-function-approximation.md) · [0.8 Roles and careers →](08-roles-and-careers.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
