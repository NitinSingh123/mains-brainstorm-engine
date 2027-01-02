# Anviksha · Experiment guide for Shashank

**[Download the complete experiment kit (ZIP, 13 MB)](./Anviksha-Shashank.zip?raw=true)**

The ZIP includes all 116 study pages in PDF and JSONL, the 12 questions, these instructions, the source map and checksums. Use one copy of each page for indexing. Keep the question bank outside the index.

[Timed questions](./Questions.pdf) · [Question CSV](./questions.csv) · [Source pages](./sources.md) · [Experiment design](../feedback-experiment/)


**Goal** — Find out which method gives the most useful short feedback from the supplied notes. Nitin handles all UPSC judgments. You run the comparison.

## 1. Collect 12 brainstorms

Use six questions on Judiciary and Judicial Reforms and six on NGOs and Civil Society. Each set has three past UPSC questions and three generated questions.

Allow 2 minutes for 10 marks and 3 minutes for 15 marks or an older 12.5-mark question. No notes during the attempt. Keywords, arrows and unfinished ideas are fine. Save each original response unchanged. Finish all 12 before showing any feedback.

## 2. Run the same inputs through six methods

Use the same supplied passages, questions, original responses, feedback model, evidence budget and feedback prompt. Keep question solutions out of the index. Choose the implementation. Discuss changes to the six methods with Nitin and record them briefly.

| Method | What to try |
|---|---|
| A | Search passages by keywords and meaning. |
| B | Let a small model choose concepts and links freely. |
| C | Guide the same model with the seven considerations below. |
| D | Extract keyphrases, link concepts and merge page-level graphs using lightweight language tools. |
| E | Use a specialised extractor such as NuExtract with a fixed template. |
| F | Combine A with selected graph links and retrieve the original passages. |

**Extraction prompt for B** — Extract concepts and relationships supported by this passage. Preserve conditions and limitations. Return subject, relation, object, supporting quote and page ID. Skip unsupported claims.

**Add for C** — Prefer links that explain how or why, support an answer point, connect ideas, preserve a counterargument or condition, supply an example, reveal a possible recall gap or prevent a misleading interpretation. Allow other useful discoveries grounded in the passage.

## 3. Use one feedback prompt

> Read the question and outline. Recognise one specific strength where earned. If the outline covers the demand sufficiently, say so and stop. Otherwise develop the student's own idea first. Offer at most two useful suggestions and one short recall cue, all within 95 words. Accept shorthand and alternative valid arguments. Use only the supplied passages for factual additions and cite their IDs. Distinguish what the student wrote from what the notes contain. Never assume the student studied or forgot a passage.

**Example from the SHG pilot** — “You mentioned financial autonomy and diet quality. If a woman earns more, who decides how that income is spent?” Avoid crediting the student with examples found only in the notes. Check that each citation supports the claim.

## 4. Return one results file and a separate answer key

Give Nitin 12 groups of six replies, shuffled within each question. Include the question, original brainstorm, anonymous reply ID, feedback and cited passages. Keep the mapping from reply IDs to methods separate until review. Record time and cost where available.

Nitin will rate question understanding, personalisation, educational value, accuracy and simplicity using Good, Needs improvement or Poor. He will flag critical errors and choose the best two replies or none. No scoring or UPSC preparation is required from you.

[Open the feedback evaluation rubric](feedback-evaluation-rubric.md) for rating examples, critical errors and blind review steps.
