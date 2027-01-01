# Anviksha | Feedback retrieval experiment

**Can a knowledge graph help a student recall and use their own notes better than a good passage search?** We will compare six ways of storing and finding knowledge. The simplest approach that delivers consistently useful feedback can win.

## What good feedback looks like

The student has 150 words to explain whether microfinance through women’s self-help groups (SHGs) can break the cycle of gender inequality, poverty and malnutrition. Their outline mentions financial autonomy, purchasing power and a balanced diet.

```mermaid
flowchart LR
 A["Student recalls financial autonomy"] --> B["Notes discuss participation in decisions"] --> C["Hint connects earnings to diet"]
```

**Example hint** — “You went beyond calories and thought about diet quality. If a woman earns more through an SHG, who decides how that money is spent? How could that change what her family eats?”

The student supplied the starting point. Page 158 of the AM Polity notes discusses economic independence and decision-making. Applying that idea to food choices is a suggested connection. The page does not document an SHG outcome.

## Six approaches to compare

| Approach | What we store and retrieve |
| --- | --- |
| A · Passage search | Keep original passages. Combine keyword and meaning-based search. Keep this baseline in every round. |
| B · Open-ended graph | A small model chooses concepts and links freely. Require supporting text for every claim about the notes. |
| C · Guided graph | The same model uses the seven questions on page 2. It may discover other useful links. |
| D · Educational graph | Extract keyphrases, resolve concepts, filter by meaning and merge page-level graphs. Similarity alone cannot prove causation. |
| E · Specialised extraction | Use NuExtract with a template for claims, conditions and evidence. Validate and merge the results before graph retrieval. |
| F · Passages and selected links | Search original text, then use selected relationships to find relevant evidence across sections. Return the source passages. |

**What would justify a graph?** It should repeatedly find something useful that A misses or help the mentor give a better hint at reasonable cost. More nodes alone earn no credit. No approach has won yet.

# How we store the notes

```mermaid
flowchart LR
 A["Upload notes"] --> B["Index sections and passages"] --> C["Deepen relevant topics during practice"] --> D["Reuse verified work"]
```

## 01 · Share concepts and protect student work

Give common concepts a shared identity. Keep each student’s notes, examples, connections and learning history private. Apply access checks before retrieval. Only approved shared material can contribute shared content. This boundary applies even without a graph.

## 02 · Preserve passages and vary the detail

Compare concepts alone, detailed extraction and our preferred middle ground of selected educationally useful relationships. Keep the original passage and page for every approach. A graph should always lead back to evidence.

## 03 · Record why a relationship matters

Ask seven questions. Does it explain how or why? Could it support an answer? Does it connect ideas? Does it expose a limitation or condition? Does it add evidence or an example? Could it reveal a recall gap? Would losing it change the meaning?

Allow independent discoveries. Save the reason for each selected link alongside its source, wording, direction, conditions and any uncertainty.

## 04 · Separate three kinds of knowledge

| Layer | Example and treatment |
| --- | --- |
| Explicit | “Financial autonomy” appears in the notes. Record exposure. Practice must establish recall. |
| Inferred | Autonomy may influence food choices. Keep the supporting context and confidence. Never assume the student studied that link. |
| Additional | A new dairy enterprise example supplied by the model stays outside the student’s studied material. |

## 05 · Preserve document structure

Group by document, section and meaning. Keep page references, tables, diagrams and handwritten arrows where readable. Compare with fixed-size passages. Set unclear text aside for checking.

## 06 · Merge duplicates without losing the student’s words

Merge true equivalents, retain distinct arguments and all sources, and flag conflicts. Prefer the student’s own sound expressions in hints. Repetition across files does not prove mastery.

## 07 · Build progressively

Index passages and broad topics on upload. Extract deeper links as topics come up and reuse them. Compare against doing everything upfront, including the first wait, repeat visits and missed connections.

# How we choose a useful hint

## 08 · Search three ways before combining results

```mermaid
flowchart LR
 A["Question demands"] --> D["Merge evidence"]
 B["Student’s own ideas"] --> D
 C["Learning history"] --> D
 D --> E["Rank and check sufficiency"]
```

Read the question independently. Identify what must be explained and allow different valid arguments. Separately search for the student’s ideas and relevant past practice. Keep the origin of each result. Repeat selected cases with one path removed to measure its contribution.

## 09 · Rank for educational value

Assess question relevance, recall gap, personal familiarity, educational value, feasibility within the word limit, future recall potential, source reliability and redundancy. Keep weights open. Compare this method with ranking by meaning alone and by a language model alone.

## 10 · Use affordable models in the working system

Test small general-purpose models such as Qwen3 4B or 8B, NuExtract 2B or 8B for structured extraction, and lightweight keyword and embedding tools. Use frontier models only for benchmarks. Record actual versions, settings and costs. No custom training is required for the first test.

## 14 · Start from what the student already knows

First ask whether the student’s own points could support an adequate answer. Credit shorthand and original arguments. Avoid filling gaps on their behalf. If the answer is sufficient, recognise it and stop.

```mermaid
flowchart LR
 A["Identify a real gap"] --> B["Give one familiar cue"] --> C["Retry or reveal"] --> D["At most three suggestions"]
```

Develop an existing idea first. Then recover relevant material from the student’s notes. Where useful, separate reminders from other essential points. Keep feedback short and give one reusable thinking cue.

**Compare two policies.** One uses only the student’s material and withholds unsupported corrections. The other permits verified external help for a factual error or an essential missing dimension. Keep optional enrichment out unless requested. Neither policy treats student notes as proof of truth.

**A useful test of restraint** — Include a strong brainstorm where the best response is simply to recognise that the student has enough. A system that always recommends more has missed the goal.

# How we run the experiment

## 11 · Narrow the field in four rounds

```mermaid
flowchart LR
 A["1 Compare six approaches"] --> B["2 Optimise top three"] --> C["3 Test retrieval on top two"] --> D["4 Compare final feedback"]
```

Keep A throughout, even outside the shortlist. Check feedback in every round. Round 2 varies extraction detail, passage size, timing and models. Round 3 tests search paths and ranking. Revisit an eliminated method if a later change could materially alter its result.

## 12 · Use Nitin’s materials

Start with supplied coaching notes, then add overlapping sources, handwriting, revision sheets and finally the combined collection as available. Check selected handwritten passages against a verified transcript to separate reading errors from extraction errors.

## 13 · Build a reference without pretending it is complete

Combine Nitin’s review of selected passages, a broader AI reference and question-specific expectations. Verify valid discoveries missing from the reference. Judge extraction, retrieval and feedback separately. Feedback matters most.

## 15 · Compare feedback blind

Show pairs in random order. Nitin can prefer either, both or neither and optionally explain why. Judge relevance, personalisation, recall value, reasoning, restraint, accuracy, simplicity and mentor quality. Reveal method, cost and retrieval details only after review. Later, check actual recall on new questions.

## 16 · Control first, optimise second

First hold notes, question, response, history, feedback model, instructions and context budget constant across A–F. Vary extraction, storage and retrieval. Then tune shortlisted systems individually and report the phases separately.

Keep three benchmarks throughout — ordinary GPT, the same GPT with Anviksha guidance, and guided GPT with hybrid passage search. The third uses A. Label any model differences so they cannot be mistaken for retrieval gains.

## 17 · Decide whether the improvement is worth the cost

Track processing cost per 1,000 pages, storage per student, cost per session, response time and maintenance effort. Compare gains over A. Leave thresholds open. A preferred hint is early evidence, not proof of lasting learning.

## 18 · Start with SHGs and protect the final test

Run the same SHG brainstorm through all six approaches. Then test Parliament and ordinances, keeping earlier graphs for independent evaluation. Reserve one unseen topic, its notes and questions until the shortlist is fixed.

**First action** — Nitin supplies the SHG notes. Freeze the files and original attempt, mark a few useful passages, then run A first. Save the retrieved pages, hints, time and cost for each method before blind review.
