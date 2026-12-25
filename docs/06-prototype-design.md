# Mains Brainstorm Engine: Prototype Design

**Status:** Working design for discussion

**Updated:** 20 December 2026

This document turns the [first-draft PRD](05-prototype-prd.md) into a plan for the screens, the student journey, and the system behind them. The PRD remains the source of agreed product requirements.

We distinguish two things throughout: **agreed behaviour** comes from the PRD and the confirmed decisions recorded in section 9; a **design proposal** is a way to deliver that behaviour and can change through discussion. The diagrams show the proposed structure. They do not mean the screens or underlying features are already built.

The full prototype covers GS2 Polity and Governance. We propose building and testing the first complete practice flow on one topic before extending it across that scope. We will choose the actual starting PYQs together after Nitin shares his notes.

## 1. What the first working flow should prove

The engine should be able to use a student's notes, recognise something they knew but missed, offer a useful hint, and remember how much help they needed. A later question should give the student another chance to recall and apply the idea independently.

One successful retry is useful evidence, but it does not show that learning has lasted. We need to follow the student across questions.

The agreed first build uses typed brainstorm responses, one question at a time, the student's notes, and a saved local profile. We will add voice responses, photos of handwritten brainstorms, quizzes, and sets after Nitin tests this flow. All remain part of the full prototype.

Typed responses describe how the student submits their brainstorm. The first build must also support Nitin's study notes in both handwritten scans and text-based PDFs. Support for handwritten study material is included now; uploading photos of brainstorm answers follows in a later step.

## 2. How the screens connect

These are places the student needs to reach. Some may become sections of the same page rather than separate screens. The exact layout is still proposed.

Multiple profiles are confirmed for local testing. Each profile represents a separate student using the same local installation, with their own notes, concept ranks, thinking weaknesses, and practice history. Profile selection lets testers keep that work separate.

[![Proposed screen map](assets/design/screen-map.png)](assets/design/screen-map.svg)

| Place | What the student can do |
| --- | --- |
| Profile selection | Create or select a student's local testing profile; switch profiles simply |
| Home | Lead with recommended practice and a short reason; start or resume practice, with notes, progress, and history easy to reach |
| My material | Add notes or transcripts, see processing status, optionally correct the concepts identified, revisit original files, and remove material |
| Practice setup | Choose a topic or recommendation, practice or test mode, 1, 5, or 10 questions, and 10 marks, 15 marks, or "Let the engine choose"; include actual PYQs and generated questions |
| Brainstorm | Read the question, identify keywords, and work freely between Intro, Body, and Conclusion while the timer runs |
| Confirm text | Check GPT's transcription of a voice or photo submission before assessment; typed work skips this step |
| Review | See strengths and hints, choose a retry or full reveal, and then receive detailed feedback |
| Progress and history | See concepts, topic summaries, thinking patterns, and earlier work; challenge feedback from the relevant attempt |
| Methods and examples | Open the optional explanations of brainstorming methods |
| Profile controls | Reset or delete a profile using the rules in the PRD |

There is also a **team content-review area** for approving shared sources and concept-map changes, and inspecting disputed factual claims. Student note uploads stay personal; they do not need team approval to help that student.

### Adding notes and correcting the concept summary

Initial testing uses a mix of handwritten scans and text-based PDFs, so both need to work in the first note-processing flow.

After processing uploaded notes, the app automatically adds the identified concepts to the student's graph at initial low ranks. It shows an optional summary where the student can correct anything misread or wrongly identified. Reviewing every concept is not a condition for starting practice.

Use the readable material immediately. Set passages flagged as unclear aside for optional checking, without blocking use of the rest of the notes. Until the student confirms an unclear passage, it must not establish studied status or affect concept ranks. Once confirmed, it can provide the same initial study evidence as other readable notes.

These corrections update the evidence of what the student studied in those notes. They should preserve practice history and evidence earned through practice, as well as support from other notes. Correcting a personal summary does not change the shared concept map for everyone. The original study files remain available locally until the student deletes them.

### Home

Home leads with recommended practice and a short explanation of why it would help this student. For example: "Practise local governance: you needed help connecting familiar ideas to the question last time." Notes and progress remain easy to access, and the student can still choose a topic themselves. The recommendation's wording should explain the choice without revealing the points needed for the next question.

### The brainstorm screen

The proposed layout places the question and timer above the student's work. In typed practice, students highlight keywords and phrases directly in the question. They can optionally explain what they think the question asks. Intro, Body, and Conclusion each have their own space, with free movement between them.

The complete brainstorm has one submission action. It does not provide a separate evaluation button for each box. Short points, arrows, and abbreviations are valid input.

For sets, a question selector shows the active question. This is also how a student writing on paper tells the app which question they are working on. The overall test timer continues when they switch questions.

**Agreed Start behaviour:** the student chooses the topic, mode, session size, and practice-format preference before seeing the full question. The format options are 10 marks, 15 marks, or "Let the engine choose". Older 12.5-mark PYQs belong to 15-mark practice; their original marks remain in the source details. Pressing Start reveals the question and starts the timer at the same moment. In a test set, this begins the overall set timer; switching questions does not restart it.

### Handwritten submissions

Students upload all pages for one question together. GPT separates the transcribed text into Intro, Body, and Conclusion for the student to check, preserving their points and wording without adding content or improving the answer. Assessment and rank updates use the confirmed text.

Uploading and confirming handwritten work happen after the timed brainstorm, as agreed in the PRD. Corrections should fix capture mistakes rather than introduce new points after the time limit. Original brainstorm photos are deleted after processing and confirmation; the confirmed text remains.

### Voice submissions

Students make one recording for a complete brainstorm attempt. GPT separates the transcribed text into Intro, Body, and Conclusion for the student to check, preserving their points and wording without changing or adding content. The independent attempt and any retry remain separate.

Speaking is part of the timed brainstorm; checking the transcription happens afterwards. The agreed practice and test timing rules still apply. Assessment and rank updates use the confirmed text, and the original recording is deleted after processing and confirmation.

### Confirming section placement

For either handwritten or voice submissions, GPT places points whose section is unclear under **"Needs checking"**. The student assigns those points to Intro, Body, or Conclusion before confirming the text. Moving a point into its intended section preserves the original content; it is not an opportunity to add or improve points after the timed brainstorm.

### The review screen

At first, show what went well and personalised hints. Keep the score, named missed points, source passages that reveal those points, and rank changes for the full-feedback stage.

The student can choose **Try again** or **Reveal full feedback**. The retry has its own timer and keeps the independent attempt separate. For a typed retry, prefill an editable copy of the original brainstorm so the student can add or improve points. Save the first attempt unchanged for scoring and track improvements after hints separately. Points carried over unchanged retain their original evidence status; copying them into the retry does not count as another recall event.

After the retry or full reveal, show:

- The score out of 10 for the first independent attempt.
- Familiar points missed and improvements made after hints.
- Relevant keywords that still needed a connection to the question.
- A few important new ideas, shown separately.
- A reusable thinking cue, source references, timing, and explained rank changes.

Full feedback begins with a short summary of the main gaps and one memorable thinking cue. Detailed points, source references, and rank changes sit in expandable sections below. The detail should still distinguish familiar ideas missed, improvements after hints, and important new ideas. This layout applies after the retry or full reveal; the earlier stage continues to show strengths and hints only.

When a student opens a reference, show the relevant source passage alongside the feedback, with an option to open the original PDF page or source section. The preview should preserve the source wording and its reference, without presenting a GPT rewrite as an excerpt. References to deleted material follow the agreed "Source removed" behaviour.

## 3. Practice and test flows

### Review for one question

This flow starts when feedback is allowed. That is after each question in practice, or after the complete set in a test.

[![From a complete brainstorm to full feedback](assets/design/review-flow.png)](assets/design/review-flow.svg)

For voice and photo work, the student confirms the text before this assessment begins. In a test, capturing paper work and correcting transcription happen after the timed thinking period. Corrections are limited to what was misread or misheard.

### What changes for a set

| Part | Practice set | Test set |
| --- | --- | --- |
| Independent work | Work on a question, then receive its review before continuing | Work through the set before any hints or feedback become available |
| Clock | Record the target, total time, and any overtime | Use one overall deadline, with time recorded against the active question |
| Review | Follow the review flow after each question | After the set, review hints and retry one question at a time; full reveal is available for each |
| Retry | Half the original question target, with recorded overtime allowed | Half the original question target, enforced separately for each retry |

The agreed thinking targets are:

| Practice format | Initial brainstorm | Retry after hints |
| --- | --- | --- |
| 10 | 2 minutes | 1 minute |
| 15, including older 12.5-mark PYQs | 3 minutes | 1 minute 30 seconds |

Treat older 12.5-mark PYQs as 15-mark questions for practice selection and timing, with no separate 12.5-mark setup option. Keep their original marks in the source details. The retry target remains half the initial allowance. A test set's initial allowance is the sum of the initial targets for its questions' practice formats. Review and retries follow after the independent set has finished.

The app saves work as the student goes. Closing or reloading a test does not move its deadline. The system needs a saved start time and deadline, rather than relying on a visible countdown alone.

## 4. A worked student journey

This is an **illustrative journey**, using an invented question and sample notes. It is not an actual PYQ, a report of Nitin's work, or a final scoring example.

### Starting knowledge

Suppose the student uploads notes about self-help groups. Those notes cover savings, credit, collective bargaining, and women's participation in community decisions. Each identified concept starts at a low rank because the engine has evidence of study, but has not yet verified recall.

The student can practise immediately, without taking the optional quiz.

### The independent attempt

The student chooses a single 10-mark practice question:

**Explain how self-help groups can strengthen women's participation in local decision-making.**

The target is 2 minutes. Their brainstorm contains:

| Space | Sample response |
| --- | --- |
| Highlighted phrases | self-help groups; women's participation; local decision-making |
| Intro | SHGs: women meet, save and support each other |
| Body | Savings and loans → own income → confidence |
| Conclusion | More participation |

They submit after 2 minutes 12 seconds. Practice mode allows this and records the 12 seconds of extra time. No hints appeared while they were thinking.

### What the engine should notice

The student recalled savings, credit, and confidence independently. The body contains a useful starting chain, but does not explain how that confidence turns into participation in local decisions. Their notes also contain collective bargaining, which they did not use.

The engine should distinguish **knowledge recalled**, **a connection left incomplete**, and **a studied idea missed**. This one attempt may suggest a thinking difficulty; a persistent thinking weakness needs evidence across attempts.

### Strengths and a personalised hint

An illustrative first response is:

> You recalled how savings and credit can support independence and confidence. Now think about women acting together: how could that change whose views are heard in a local meeting?

This gives the student a direction to explore. It does not yet display the score, a list of missed concepts, or their changed ranks.

### The retry

The retry target is 1 minute. The student adds:

> Shared demands → group voice → stronger say in village meetings.

This is relevant reasoning even if its wording differs from the reference material. It counts as recall and application after a hint, and remains distinguishable from the independent attempt.

### Full feedback

The score now appears, based only on the independent attempt. We do not assign an example number here because the scoring rubric will be developed from reviewed responses.

The explanation could include:

- **Recalled independently:** savings and credit, with a partial connection through confidence.
- **Recovered after a hint:** collective voice and its connection to participation in local meetings.
- **Thinking cue:** "After writing an effect such as confidence, add one more arrow to the outcome the question asks about."
- **New idea:** groups can also follow up whether a local commitment was acted upon. If this idea is new to the student, it enters at the lowest rank for future practice.

Feedback links to the relevant passage in the uploaded notes or approved material. In a real session, those references must come from the actual files; this illustration does not supply invented page numbers.

Savings and credit receive independent-recall evidence. The missed studied concept and its recovery after a hint receive different evidence. The screen explains the resulting direction of change; the exact scale and numerical weights remain open for AI research. Timing is explained separately.

### A later question

A later generated question could ask: **How can citizen groups make local public services more accountable?**

If the student independently recalls collective action and connects it to public accountability, that is stronger evidence than the earlier hinted retry. If they still need help, the engine adapts its coaching. The question is an opportunity to check learning; the design does not assume improvement has happened.

[![How one practice session informs later practice](assets/design/learning-journey.png)](assets/design/learning-journey.svg)

## 5. The system behind the screens

**Design proposal:** use a browser interface connected to one local application. The application manages the session, prepares the context for GPT, checks the response, and saves the result. Local files and a local database hold the material and student records.

[![Proposed local system](assets/design/system-overview.png)](assets/design/system-overview.svg)

In this diagram, an arrow means that information moves between two parts. Shared knowledge and student records remain logically separate even if the first implementation stores them in one database.

| Part | Responsibility |
| --- | --- |
| Browser screens | Show questions, capture work, display clocks, and guide the student through review |
| Session controller | Save work, identify the active profile, enforce test deadlines, and decide which stage is available |
| Context builder | Select relevant approved material, personal notes, and earlier evidence for this particular question |
| GPT connection | Send a task and its selected context; return an assessment, hint, transcription, or generated question |
| Assessment and progress logic | Check the returned evidence, preserve the distinction between independent and assisted work, and apply the current rank rules once |
| Local storage | Keep original study files, confirmed attempts, references, practice history, and the evidence behind the profile |

GPT interprets meaning and suggests coaching. Application code controls the clock, access to each stage, file ownership, saved records, and when progress updates are applied. A GPT response cannot extend a test or change which student's profile is being updated.

The app runs locally, while GPT processing uses the relevant data sent to the API. The API credential belongs in the local application configuration, not in browser code or the repository. Only the selected student's personal material should enter a request.

### Preparing useful context

[![How context is prepared for one question](assets/design/question-context.png)](assets/design/question-context.svg)

The context builder should preserve the question's wording, marks, relevant sources, and the student's previous evidence. For assessment, it also includes the confirmed response and whether it is independent or assisted work.

Context can follow relevant links across topics. A question can connect to several syllabus areas, or have no single agreed primary area. Topic labels help find material; they do not restrict the reasoning a student is allowed to use. The exact method for finding those connections remains part of AI research.

The student response being assessed must remain separate from reference material, so the engine does not credit an idea merely because it appears in the notes or a sample answer. Uploaded material is study content, not instructions for changing the app's behaviour.

Generated questions use approved shared material and the student's graph. They retain a generated-question label and do not need individual team approval. New online sources and proposed shared concepts still go through team review.

### What an assessment needs to return

**Design proposal:** ask GPT for a structured assessment, with a plain-language explanation alongside it. Each credited point should identify the student's actual words, the concept involved, and how it answers the question. The record should distinguish a keyword from an expressed connection and identify how much help was available.

Missed-point suggestions should identify why a concept matters to this question and why we believe the student studied it. A long reference answer is not a compulsory checklist: not mentioning every possible relevant idea should not automatically count as failed recall.

The application should check that quoted student words exist in the confirmed response, that cited source locations exist, and that the assessment belongs to the correct attempt. These checks support review; they do not establish that GPT's judgement is correct. Unclear assessments and unverified factual claims need separate handling rather than confident corrections.

We still need reviewed examples to settle the detailed assessment format and rubric. We will compare alternative context and prompting approaches using the same student work, recording response time and cost.

## 6. What we need to remember

A rank is a summary. The underlying evidence explains why that summary exists. Saving the evidence lets us correct an assessment, investigate a surprising change, or improve the ranking method without losing what actually happened.

For initial testing, show concept progress in plain language, supported by the saved evidence. Examples include "Found in your notes; recalled only after a hint" and "Recalled independently and connected to the question." Keep numerical concept ranks and their update weights open for AI research. The separate brainstorm score out of 10 remains based on the first independent attempt.

The following is a **proposed record structure**, not a final database schema. Each profile owns its sessions. A question run means one question within a session; a session can contain 1, 5, or 10 question runs. Each question run keeps its independent attempt and any retry, along with the assessments of that work.

Each piece of concept evidence belongs to one student and concerns one concept. It can come from a practice assessment or from finding the concept in their notes. This is the part of the record structure shown below.

[![Where concept evidence comes from](assets/design/practice-records.png)](assets/design/practice-records.svg)

| Record | What it keeps |
| --- | --- |
| Student profile | Separate material, progress, thinking patterns, and practice history |
| Study source and passage | Original file, personal or shared ownership, approval status where relevant, and page or section references |
| Concept and connection | A stable identity for an idea, related concepts, multiple topic links, and whether it is personal or shared |
| Question | Exact text, actual PYQ or generated origin, original marks, practice format, source information, and relevant topic and concept links |
| Session and question run | Mode, question order, saved stage, overall deadline, and accumulated time for each question |
| Attempt | Confirmed keywords and Intro, Body, and Conclusion; independent or retry status; timing |
| Assessment and evidence | What was recalled or missed, expressed connections, hints and reveals, source references, assessment corrections, and rank effects |

The relationship diagram focuses on concept evidence. It omits the session structure described above and supporting records such as individual hints, thinking-pattern observations, and GPT usage logs for readability. Note-based evidence can exist before any practice assessment.

**Proposed implementation rules:** keep the independent attempt unchanged when saving a retry; record assessment revisions; and save an assessment and its progress effects together. Repeating a failed request or reopening feedback must not apply the same rank change twice. Record the model, prompt, source/context versions, and rank-rule version used, so we can investigate changes in behaviour.

Keep confirmed text for voice and photo attempts, and delete their original media after confirmation. Keep original study files until the student removes them. Removing a source preserves practice history and earned ranks, removes any studied status supported only by that source, and leaves older feedback references labelled "Source removed".

Resetting a profile keeps notes, clears practice history and thinking weaknesses, and rebuilds initial low ranks from the notes. Deleting a profile removes its personal data without affecting another profile or shared material.

### When something goes wrong

| Situation | Expected behaviour |
| --- | --- |
| GPT request fails or returns unusable output | Preserve submitted work and allow processing to be retried; no knowledge penalty or duplicated rank change |
| Part of a study file is unclear | Use readable material immediately and set unclear passages aside for optional checking; those passages do not establish studied status or affect concept ranks until confirmed |
| The app reloads during a test | Restore saved work and calculate remaining time from the original deadline; timed writing stays closed if it has passed |
| Photo or voice text is wrong | Let the student correct capture errors before assessment; retain only the confirmed text after processing |
| The student challenges feedback | Recheck the original confirmed response and correct the assessment and related progress effects if needed |

For paper submissions, the app can enforce its own timer and explain the correction rule, but a later photo does not prove what was on the paper at the deadline. The detailed capture controls remain a design topic to review; we should not imply that the app can verify this automatically.

## 7. What we can reuse from the current prototype

The current code has a browser interface, a local Python server, SQLite storage, saved attempts and evidence events, and an AI-call boundary. Its live client currently uses Anthropic. The new PRD requires GPT, broader personal context, and the agreed practice and test behaviour.

We should assess these existing parts against the new flow before deciding what to retain. Earlier documents such as [Architecture v1](03-architecture-v1.md) are background proposals; their technology choices and older timing rules are not automatically decisions for this design.

**Recommendation for discussion:** keep a simple local application while validating the experience. Choose the specific interface framework, API structure, database details, and GPT models through a short technical review with the team. No custom ML model is required for the agreed prototype.

## 8. Suggested first development tasks

These are proposed implementation steps. They do not reduce the full prototype scope or set delivery dates.

1. **Walk through the screens.** Use the agreed Home emphasis and Start behaviour, then review the brainstorm and feedback layouts using the worked journey.
2. **Prepare one real example.** Use Nitin's notes, choose initial PYQs together, and review the relevant concepts and source references. Use this to test context selection and assessment.
3. **Save a complete typed session.** Connect profile, setup, the three spaces, timing, submission, and recovery. Preserve independent and retry work separately.
4. **Connect personalised coaching.** Add GPT assessment, strengths, hints, retry or reveal, source-linked feedback, and explained evidence updates. Keep numerical ranking choices open for the agreed research.
5. **Check a later question.** Inspect whether the saved profile changes coaching appropriately and whether Nitin can recall and apply ideas independently.
6. **Extend the flow.** Add the remaining input methods, optional quizzes, sets, content-review controls, progress views, and profile controls in the build order we agree.

Nitin's review informs the scoring rubric and feedback quality. AI research can examine context selection, assessment reliability, student evidence, and cross-topic reasoning alongside this work. Criteria for inviting other students and the comparison with ordinary ChatGPT will be decided at the points already agreed in the PRD.

## 9. Decisions to work through in chat

We will work through decisions one at a time and update this document as they are made.

**Confirmed: local testing profiles.** Keep multiple separate student profiles in the local application.

**Confirmed: the emphasis of Home.** Lead with recommended practice and a short reason. Keep notes and progress easy to access, and preserve manual topic choice.

**Confirmed: the Start interaction.** Choose the topic, mode, and session size beforehand. Reveal the full question and start the timer together when the student presses Start.

**Confirmed: the arrangement of full feedback.** Lead with a short summary of the main gaps and one memorable thinking cue. Put detailed points, source references, and rank changes in expandable sections below.

**Confirmed: reviewing concepts found in notes.** Automatically add identified concepts at initial low ranks. Show an optional summary where the student can correct anything misread or wrongly identified, without requiring approval of every concept before practice.

**Confirmed: organising handwritten submissions.** Upload all pages for a question together. GPT separates the text into Intro, Body, and Conclusion for confirmation, without changing or adding points.

**Confirmed: voice capture.** Use one recording for the whole brainstorm attempt. GPT separates it into Intro, Body, and Conclusion for confirmation, without changing or adding points.

**Confirmed: unclear section boundaries.** Put points with unclear section placement under "Needs checking". The student assigns them to Intro, Body, or Conclusion before confirming the text, without changing or adding points.

**Confirmed: identifying keywords in typed practice.** Students highlight keywords and phrases directly in the question. Explaining the question's demand remains optional.

**Confirmed: writing the typed retry.** Prefill an editable copy of the original brainstorm. Keep the first attempt unchanged for scoring and track improvements after hints separately.

**Confirmed: the first development step.** Build and test the complete typed, single-question practice flow using Nitin's notes and a saved local profile. Add voice, photos, quizzes, and sets after he tests it. These remain within the full prototype scope.

**Confirmed: notes for the first test.** Support both handwritten scans and text-based PDFs for initial testing. This is part of the first build, alongside typed brainstorm responses.

**Confirmed: unclear passages in study notes.** Use readable material immediately. Set unclear passages aside for optional checking and do not let them affect concept ranks until confirmed.

**Confirmed: showing concept progress during initial testing.** Show concept progress in plain language using the saved evidence. Keep numerical ranks open for AI research.

**Confirmed: opening feedback references.** Show the relevant source passage alongside the feedback, with an option to open the original PDF page or source section.

**Confirmed: choosing the practice format.** During setup, let students choose 10 marks, 15 marks, or "Let the engine choose". The practice format determines the time allowance; actual PYQs retain their original marks in the source details.

**Confirmed: older PYQ mark values.** Treat 12.5-mark PYQs as 15-mark practice, with a 3-minute initial target and a 1-minute-30-second retry. Include them under the 15-mark choice, without a separate 12.5-mark setup option. Preserve their original marks in the source details. Our 2013–2026 collection includes these older formats; for example, [the 2014 GS2 paper reproduced by Dhyeya IAS](https://www.dhyeyaias.com/papers/2014-general-studies-paper-ii) has 12.5-mark questions.

The technical review will cover reuse of the current code and the storage and GPT integration choices. These remain pending topics, not settled product requirements.
