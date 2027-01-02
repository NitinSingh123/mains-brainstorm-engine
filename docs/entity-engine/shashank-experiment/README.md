# Anviksha · Experiment guide for Shashank

**[Download the complete experiment kit (ZIP, 13 MB)](./Anviksha-Shashank.zip?raw=true)**

The ZIP includes all 116 study pages in PDF and JSONL, the 12 questions, the shared rubrics, run prompts, these instructions, the source map and checksums. Use one copy of each page for indexing. Keep the question bank outside the index.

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

Use the [seven-part answer rubric](answer-evaluation.md) and [shared prompts and verification checks](run-prompts.md) for every method. Freeze one demand framework and three sets of searches per question. Start with a 3,000-token evidence budget. Keep every attempt independent.

Generate a full diagnosis, a retry hint and a short reveal. Compare the multi-stage pipeline with a single-pass control separately. The current experiment uses textual feedback only.

## 4. Return one results file and a separate answer key

Give Nitin 12 groups of six replies, shuffled within each question. Include the question, original brainstorm, anonymous reply ID, hint, reveal, detailed diagnosis and cited passages. Keep the mapping from reply IDs to methods separate until review. Record time and cost where available.

Nitin will rate question understanding, personalisation, educational value, accuracy and simplicity using Good, Needs improvement or Poor. He will flag critical errors and choose the best two replies or none. No scoring or UPSC preparation is required from you.

[Open the feedback evaluation rubric](feedback-evaluation-rubric.md) for rating examples, critical errors and blind review steps.
