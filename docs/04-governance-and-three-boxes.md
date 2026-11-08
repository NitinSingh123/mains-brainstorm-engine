# Governance pack and the three-box brainstorm

## What changed
- **Three boxes (Intro / Body / Conclusion)** replace the single text box. A **running clock** counts up from the moment the brainstorm opens, against a soft target (150 s for 10 marks, 180 s for 15, 210 s for 20). It never cuts you off. Time spent focused in each box is recorded.
- **Per-box feedback.**
  - Intro and Conclusion are checked against short checklists (frames the question, concrete anchor; concrete way forward, balanced close, links back, broader frame). These are generic answer-writing skills, so naming them is not a spoiler. A map can override them with `intro_expectations` / `conclusion_expectations`.
  - Body is judged against the question's map. Gaps still come as hints that use the question's own trigger words; the map's content is not revealed until the end.
  - Time feedback: over/under target, where the time went, and "you spent 0:05 on a Conclusion that is missing its main point".
- **Personalisation.** Repeated misses of the same Intro/Conclusion item become a "habit" (shown in the box, with a concrete sentence shape, and in the profile). Body hints get more explicit after repeated misses and, from level 2, point to the heading in the student's own notes that covers the area (never quoting it).
- **Trust rules.** The model must quote the student's own words for every checklist item it calls met; code rejects the claim if the quote is not in that box. The box of each point is found by code, not taken from the model.
- **Notes upload:** .txt, .md, .docx (no extra package), text-based .pdf (needs `pip install pypdf`).
- **Syllabus view:** the GS-II governance lines (official wording, see `knowledge/governance/syllabus.yaml`) split into 8 practice topics. PYQs you paste or load are tagged to topics by keyword, laid against your notes: topic coverage in notes, words that recur in the PYQs but never appear in your notes, directive-word counts, which PYQs are ready to practise.

## What it cannot do yet
- A PYQ is practisable only when a reviewed **question map** exists for it. Only one map exists (Governor). Maps for the governance PYQs are the next job: send the PYQs and they get drafted (marked `verified: false`) for your review.
- Without an API key the judging is keyword matching; Intro/Conclusion checks in demo mode are crude. Real judgement needs live mode, and live mode has not been run against the real API yet.
- Topic tagging and "notes coverage" are word matching, not understanding. Scanned/handwritten notes need OCR (not built).
- Syllabus topic split and keywords are ours, not UPSC's; re-check the syllabus wording against the latest notice.
