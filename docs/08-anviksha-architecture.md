# Anviksha | Architecture and design decisions

**Working decision record · PDF pilot · GS II**

Anviksha helps a student use what they have already studied. The first question we ask is whether their answer meets the question’s demands. The second is whether a familiar fact, example or way of thinking would make the answer better. A sufficient answer can end with a brief explanation of what worked.

## What we chose

| Decision | Reason | Current implementation |
|---|---|---|
| Preserve the original PDF and search its passages independently | An extraction step can miss a valid point such as joint liability | Local PDF, page, passage and source IDs. Removal takes a passage out of search. |
| Find the question’s demands first | A list of related concepts cannot tell us what was necessary | Independent interpretation, then an answer-only check for likely gaps |
| Search by question, response and gap | The three searches can find different parts of the material | Keyword and semantic rankings combined per path, then interleaved and deduplicated |
| Allow general reasoning alongside notes | Valid original arguments may be absent from the notes | A separate claim check plus seven-part feedback, with inspectable source passages |
| Separate evaluation from mentoring | K sometimes hid a correction in the final feedback | Save a complete review first. A separate policy decides what to show before retry. |
| Preserve both attempts | A student may improve with help | Immutable first response, editable retry copy, change explanation and outcome |
| Keep student data private | Two students can use the same question with different preparation | Shared question bank. Separate PDFs, passages, drafts, results and history per profile. |
| Defer marks and exact rank weights | The pilot is testing the usefulness of feedback | Qualitative practice history, no predicted exam marks |

## How the app works

~~~mermaid
flowchart TD
    P[PDF] --> A[Keep original and page text]
    P --> S[Scan a page locally]
    S --> C[Student checks transcription]
    C --> A
    A --> L[(Personal passage library)]
    Q[Question] --> D[Identify demands independently]
    D --> G[Check the answer for gaps]
    R[Typed response] --> G
    G --> X[Search by question, response and gap]
    L --> X
    X --> V[Compare claims with relevant excerpts]
    V --> F[Save full diagnosis and corrections]
    F --> M[Choose how much help to give]
    H[(Previous practice)] --> M
    M --> T{Retry useful?}
    T -->|Yes| I[Strength and hint]
    I -->|Edit a copy or skip| B[Reveal original feedback]
    T -->|No| B
    B --> H
~~~

The app can start without notes. With notes, the student can choose a pilot question, supply their own or generate one from a topic in the library. The shared set contains 20 SHG questions, including previous questions and original prompts. Other topics are available through custom or generated questions.

### The student journey

1. Choose a local profile. Add PDFs under **My notes**. Search an exact phrase and open the original page to check it. Text-poor pages wait for the student to review the local transcription.
2. Choose **Brainstorm** or **Full answer**. The full question appears when practice starts. A brainstorm gets two minutes for 10 marks and three for 12.5 or 15 marks. Practice continues into overtime. Full answers are self-timed. Time is separate from content quality.
3. Highlight keywords and move freely between Intro, Body and Conclusion. The app saves the draft and start time. Full answers can also be pasted into Body.
4. Submit once. If there is a significant gap, read the strength and retry hint. Edit a copy with half the brainstorm target or reveal immediately. A sufficient answer goes directly to review.
5. Read the concise explanation. Open the seven sections, original passage and first attempt as needed. Progress records whether an answer was sufficient on the first attempt, improved after help, was revealed, or needs another check.

### What the evaluator checks

| Area | What a good review does |
|---|---|
| Introduction | Checks context. A demand answered here counts once. |
| Demands | Separates explicit tasks, necessary implicit tasks and optional enrichment. Accepts other defensible lines of reasoning. |
| Breadth | Checks distinct relevant points. For brainstorming, 5–6 per explicit task and 2–3 per implicit task are flexible aims. Respect the word limit for full answers. |
| Reasoning and evidence | Checks factual claims, placement, causal links and examples. Short fragments are acceptable in outlines. The 60–70% substantiation aim never justifies filler. |
| Way forward | Requests action only when useful or explicitly asked for. |
| Conclusion | Checks whether the closing judgment answers the central question. |
| Presentation | Reviews only what is visible in typed work. No claims about handwriting. |

Keep the first screen short. Strengthen the student's own example before adding another. Show critical corrections even when they fall outside the normal two suggestions. Explain a transferable technique only when it earns its space. Treat missing evidence as uncertainty. Model output and source selection still require human review.

### Worked example from Q5

A student credits RBI with initiating the SHG–Bank Linkage Programme. The diagnosis should identify the attribution error and save the correction that NABARD initiated the pilot in 1992. In the pilot material, page 52 of GOVERNANCE .pdf supports this correction.

| Prior evidence | What the retry screen should do |
|---|---|
| No comparable history | Flag the attribution and offer a short check. |
| Needed help recently | Use the familiar cue, for example “Who did what, and when?” |
| Two matching unaided successes | Ask the student to verify the attribution first. |
| Correct today | Avoid reteaching the attribution. Address another genuine gap if present. |

The correction must still appear on reveal. The retry result describes any change separately. A single error is an observation, and a single successful retry does not prove durable learning.

## Why we chose this starting point

The SHG smoke tests reused eight simulated answers. H used general reasoning. I added notes. J added previous practice. K added a teaching policy. With K, the two histories received appropriately different hints in 12 of 12 paired checks, compared with one borderline case in J. In two of eight K reviews of the incorrect attribution, the final feedback omitted the correct institution. That failure motivated the separation between diagnosis and display.

These checks measure instruction following. The same questions recur, the comparison was unblinded and nobody sat a delayed recall test. Both note sets fitted within the evidence budget. We have no evidence yet that graph retrieval beats hybrid passage search at scale or that this policy improves exam performance.

## Implementation choices for this build

- The original app remains available through run.py. The new entry point is ./anviksha. A Python loopback server serves the browser and serialises inference. SQLite stores student data under the ignored students/anviksha directory. Use one active browser tab per profile.
- The local default uses the existing Qwen3 4B MLX installation. The earlier GPT experiments do not establish equal quality for this model. A separate, explicitly configured GPT adapter is available. It sends selected text to OpenAI and needs a personal API key. No key is required for local use.
- PDFKit reads page text. Pages with fewer than 30 characters are held back. Apple Vision attempts local English OCR on request. Confirm only accurate text. Some handwriting will fail. Mixed text and image pages may miss handwritten annotations. Limits are 50 MB, 600 pages and three million extracted characters per PDF.
- Retrieval uses page-bounded passages, BM25-style lexical ranking, averaged Apple English word vectors and reciprocal rank fusion. Search falls back to keywords if vectors are unavailable. It scans the profile's index in memory. The evidence text budget is 3,000 local tokenizer units. The GPT adapter uses a conservative 3,000 UTF-8 byte ceiling. These are pilot limits.
- The model identifies one focus concept and skill. The policy looks at the two most recent matching completed attempts, using skill and concept-word overlap. Demand checks can transfer across topics. This is an approximate practice record. It does not implement a validated mastery graph. Recommendations are simple prompts to revisit earlier concepts.
- Each model review is provisional. Source IDs are restricted to retrieved passages. The app cannot guarantee entailment, accuracy, complete detection of all factual errors or zero leakage from generated text. The selected evidence and original pages are inspectable.
- Reset clears practice and keeps PDFs. Removing a PDF deletes its indexed text and leaves prior feedback and references marked “Source removed”. Delete a profile to remove its remaining history. Local profiles are for convenience, with no login or encryption layer. Keep the server on localhost.
- The pilot covers one typed question in practice mode. Exam sets, forced time limits, voice and photo submissions, shared graph generation, challenge adjudication, numerical ranks, quizzes and hosting remain outside this build.

## What to check next

Compare the saved first answer with a new question several days later. Record whether a relevant concept was recalled without assistance, whether an incorrect claim recurred, and which hint the student found useful. Compare a similar question without the saved cue. This checks the outcome that the simulated answers cannot measure.
