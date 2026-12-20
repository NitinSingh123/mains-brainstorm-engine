# Mains Brainstorm Engine: Prototype PRD

**Status:** First draft — version 0.1

**Updated:** 20 December 2026

This product requirements document (PRD) explains the idea and the first working prototype. It sets out what the student should experience, how the engine learns about them, and how we will judge whether it helps. It is the current product direction; the older design documents remain useful background. The existing code will need to be assessed against these requirements.

Some things are deliberately open, particularly the detailed brainstorming methods from Write Smart and the exact scoring and ranking rules. They are listed at the end rather than filled in with assumptions.

### A quick way through this document

Start with the diagrams to get the shape of the product, then use the links to read the detail you need. Click any diagram to open a larger version.

- [The whole idea at a glance](#the-whole-idea-at-a-glance)
- [Worked example: social capital and women's empowerment](#a-method-from-mains-preparation)
- [From syllabus to small, teachable concepts](#breaking-the-syllabus-into-concepts)
- [What becomes shared knowledge](#what-becomes-shared-knowledge)
- [What a concept rank means](#concept-ranks)
- [How the student profile learns](#how-the-student-profile-learns)
- [What a thinking weakness means](#thinking-weaknesses)
- [One question from start to submission](#one-question-from-start-to-submission)
- [Hints, retry, and full feedback](#hints-retry-and-full-feedback)
- [When feedback appears in each mode](#when-feedback-appears-in-each-mode)
- [What remains open](#13-what-remains-open)
- [AI research for the broader product](#ai-research-for-the-broader-product)

## 1. What we are trying to solve

UPSC, the Union Public Service Commission, conducts India's Civil Services Examination. Mains is its written examination stage. This prototype focuses on part of General Studies Paper II, or GS2: Polity, which concerns the Constitution and government institutions, and Governance, which concerns how public decisions and services work. The paper structure is set out in [UPSC's examination outline](https://upsc.gov.in/uploads/2026/05/Civil-Services-Preliminary-Examination-2025-Notice-E.pdf#page=24).

A student can study a topic, understand their notes, and still struggle to bring the right points to mind when a Mains question appears. They may recognise the subject but miss the question's demand, overlook an angle, or fail to connect something they know to the question in front of them.

Reading feedback does not necessarily solve this. Advice can feel useful at the time and still be difficult to remember in the exam.

We want to build a personalised brainstorming app that learns what a student has studied, what they can recall, and how they approach questions. It should use that understanding to give useful practice and feedback that the student can gradually internalise.

The important outcome is that the student can independently recall more relevant points and make better connections on a new question. Their experience should improve as the app accumulates evidence about them.

Students at any stage of preparation can use the prototype.

Some terms used throughout this document:

| Term | Meaning in this product |
| --- | --- |
| Syllabus | The areas UPSC expects candidates to prepare |
| PYQ | A previous year question: an actual question asked in a past UPSC examination |
| Concept | A small idea that a student can study, recall, and use in an answer, such as digital literacy or collective bargaining |
| Personal knowledge graph | A connected record of those ideas, how they relate to each other, and the evidence of what this student knows |
| Engine | The GPT-powered part of the app that uses study material and student history to generate questions and coaching |

## 2. The larger idea and the first prototype

The larger product will combine UPSC knowledge, a personal understanding of each student, and coaching in how to think through a question. Over time, it may support more syllabus areas, languages, sources, and more advanced models.

The first prototype will be a smaller working version of that same personalised experience.

### The whole idea at a glance

Three kinds of context help GPT coach the student. Each practice attempt then adds evidence about that student, making the next session more personal.

[![The whole idea at a glance](assets/prd/product-overview.png)](assets/prd/product-overview.svg)

| Area | First prototype |
| --- | --- |
| Syllabus | All of GS2 Polity and Governance |
| Language | English |
| Current affairs | Out of scope |
| AI | GPT; no separate OCR models, other AI models, or custom ML models |
| First place it runs | Locally on a development laptop |
| Students | Multiple separate local profiles, with simple creation and switching |
| Questions | Actual UPSC PYQs from 2013 to 2026 and GPT-generated UPSC-style questions |
| Brainstorm input | Typed text, voice, and photos of handwritten points |
| Study-material uploads | PDFs, JPG/PNG images, Word files (.docx), plain text, and transcripts |
| Practice formats | One question, a set of 5, or a set of 10 |
| Modes | Practice and test |
| Video study material | Uploaded or pasted transcripts |

The practice scope includes the governance aspects of self-help groups (SHGs), non-governmental organisations (NGOs), and welfare schemes. Standalone Social Justice and International Relations are outside this prototype's practice scope.

That scope guides which questions we offer for practice. A relevant answer can still draw on connected knowledge from other parts of the syllabus. For example, a question selected for GS2 Polity practice may benefit from economic reasoning usually studied alongside GS3. The engine should assess how a point answers the question, including useful connections across syllabus areas.

Hosting the app for a small group of students comes after the local core flow works well. Hindi, mixed-language input, video links, current affairs, and possible future work with ML engineers are outside this prototype.

There is no fixed delivery date. We will clarify the requirements, build in steps, and test as we go.

## 3. What brainstorming means here

Brainstorming means reading a question, recognising what matters in it, and bringing relevant points and connections to mind within a limited time.

Students should be able to use short points, keywords, arrows, and abbreviations. They do not need to write full sentences or a finished answer.

The app should help them develop skills such as:

- Finding the important words and relationships in a question.
- Understanding what the question expects them to address.
- Breaking a broad keyword into smaller, useful ideas.
- Considering relevant angles, such as political, social, historical, legal, economic, or environmental ones.
- Connecting known concepts to the particular question.
- Thinking of useful material for the Intro, Body, and Conclusion.

The detailed methods and the circumstances in which each method is useful still need work. Write Smart material from Saarthi IAS will inform this work when available. We will also develop and review methods together.

### A method from Mains preparation

Take this illustrative question: **How can social capital empower women?**

Social capital means the relationships, trust, and mutual support people can draw on. A self-help group, or SHG, is one setting in which women may build those relationships and act together. This example draws on Mains preparation experience: breaking a broad idea into smaller parts before connecting it to the question.

The first step is to spot the relationship: **social capital can support women's empowerment**. The next is to unpack the broad word *empowerment*: **what would change in a woman's life if she were more empowered?** That question opens up several possible dimensions.

[![Breaking women's empowerment into dimensions](assets/prd/womens-empowerment-dimensions.png)](assets/prd/womens-empowerment-dimensions.svg)

Each dimension gives the student a more specific question to think about:

| Dimension | What it means | A connection the student could explore |
| --- | --- | --- |
| Financial independence | Being able to earn and exercise control over money | How could group savings, credit, or shared enterprise support control over income? |
| Reproductive autonomy | Having a meaningful say in whether and when to have children | Could trusted networks provide information and support for making informed choices? |
| Agency | Having the confidence and ability to act on one's choices | Could participation in a group help a woman speak up and act on a decision? |
| Decision-making ability | Having a say in household and community decisions | How might support from a group help a woman's views be heard? |
| Influence on future generations | Being able to shape children's opportunities and expectations | Could a support network help women advocate for their daughters' education? |
| Collective bargaining power | Being able to negotiate with others as a group | How could acting together strengthen a woman's voice with buyers, employers, or local institutions? |

The student then connects social capital to the dimensions that fit the question. A short brainstorm might include:

- **Group savings and credit → support for an income activity → greater control over earnings.**
- **Women negotiate together → stronger collective voice → greater bargaining power.**

These are illustrative lines of reasoning. The student still needs to make a defensible connection and support it with what they have studied. The dimensions give them places to look for relevant points; the engine should judge the relevance and reasoning in what they actually write.

The reusable method is: **identify the relationship → break down the outcome → connect the cause to each relevant part of that outcome**.

If a student only writes about income, the engine can help them revisit what empowerment means in other parts of a woman's life. If they list several dimensions but do not connect them to social capital, the feedback should help them build those links. This makes the feedback a thinking step they can practise again on a different question.

The prototype will include a small optional section with brainstorming methods and worked examples. Most teaching and reinforcement should happen through personalised feedback after practice.

## 4. Building the shared UPSC context

The engine needs a common foundation for understanding the syllabus, the way UPSC asks questions, and the level of material that is useful in an answer.

We will collect and upload the core material. The engine can also find relevant online sources, which we will review and approve before they enter the shared knowledge used by students.

The shared context will draw from:

- The UPSC syllabus pointers within Polity and Governance.
- All relevant actual PYQs within that scope from 2013 to 2026, inclusive.
- Standard textbooks.
- Coaching material and topic analysis.
- Relevant online UPSC material reviewed and approved by the team.
- Reviewed brainstorming methods and examples, including the Write Smart material when available.

Current affairs collection and updates are excluded for now.

The sources should remain identifiable so feedback can point back to a document, page, or section. PYQ coverage is fixed at 2013 to 2026, inclusive.

#### Starting source collection

We will begin with the following material:

- M. Laxmikanth's Polity and Governance material.
- D. D. Basu's Constitution reference material.
- The bare text of the Constitution of India.
- Relevant Class 11 and Class 12 NCERT textbooks.
- Shubhra Ranjan's GS2 coaching material.
- Atish Mathur's Magna Carta GS2 material.
- UPSC PYQ solutions.

This is enough for the starting collection. We will record the exact titles, editions, files, and the source of each PYQ solution as the material is added. The Write Smart material will be added separately for brainstorming methods when available. Further online sources still go through team review before entering the shared knowledge.

If sources disagree on a factual point, the engine flags the disputed claim for team review before presenting it as a correction or teaching point. Relevant student reasoning can still receive credit, with unverified factual claims handled separately.

Actual PYQs should retain their original wording and source reference. Generated questions should be clearly identified as generated UPSC-style practice questions.

### Breaking the syllabus into concepts

The UPSC syllabus describes broad areas. A label such as *e-governance* is useful for organising preparation, but it is too broad to tell us exactly what a student knows or needs to practise.

We need to break each area into smaller topics and then into **micro-concepts**: ideas specific enough to recognise in notes, test through a question, and revisit through feedback.

Several sources feed this work. The syllabus sets the boundaries. PYQs show how UPSC has asked about the area and which connections candidates have needed to make. Coaching material and standard books provide structure and explanations. Our own deep dive and analysis help refine the structure, identify missing ideas, and remove duplication.

[![What feeds the development of the concept map](assets/prd/concept-map-development.png)](assets/prd/concept-map-development.svg)

GPT helps turn these inputs into a proposed map. We review and refine it before it becomes shared knowledge.

#### Example: breaking down e-governance

The GS2 syllabus includes e-governance and its applications, successes, limitations, and potential, within the broader area of governance, transparency, and accountability. This example uses that syllabus area from [UPSC's Civil Services Examination 2025 notice, page 33](https://upsc.gov.in/uploads/2026/05/Civil-Services-Preliminary-Examination-2025-Notice-E.pdf#page=33).

In simple terms, e-governance is the use of digital systems in government work and public services. An illustrative breakdown could look like this:

[![Breaking e-governance into topics and micro-concepts](assets/prd/egovernance-micro-concepts.png)](assets/prd/egovernance-micro-concepts.svg)

One path through the diagram is **e-governance → access and inclusion → digital literacy**. Digital literacy here means being able to use a digital service. A student might understand why putting a service online is useful but overlook the difficulty some people face in using it.

Another path is **e-governance → accountability → digital audit trails**. An audit trail is a record of actions taken in a system, which can help someone trace what happened to an application or decision.

The engine can now distinguish those two areas of knowledge. It might find digital literacy in a student's notes, see them recall it independently, and build evidence of strength there. The same student may need more practice with the relevance of audit trails to accountability.

This is our proposed learning structure for the example. UPSC supplies the broad syllabus area; the smaller topic names and boundaries are developed and reviewed by us. The exact shared map will grow through that review process. Concepts can also have useful connections across branches: application tracking, for example, can matter for both service delivery and accountability.

The same approach applies elsewhere. Federalism can be broken into areas such as the Governor's role, and then into concepts such as assent to Bills. Each level should be represented, with the detailed concept ranks informing the broader topic view.

GPT can suggest new micro-concepts as it works through the material. Additions go through team review before becoming part of the shared concept map.

Students can also make valid connections that the shared material does not contain. The engine should credit that reasoning and automatically add relevant new concepts to that student's personal graph. Adding the concept to the shared map for everyone still requires team review.

This shared review process is separate from question generation. GPT can generate practice questions directly from the approved material and the student's graph. We can review samples during testing; individual generated questions do not need prior approval.

### What becomes shared knowledge

Source approval and student learning are different paths. A student's useful new idea can enter their own graph immediately. Sharing it with everyone requires team review.

[![What becomes shared knowledge](assets/prd/shared-and-personal-knowledge.png)](assets/prd/shared-and-personal-knowledge.svg)

## 5. Understanding each student

Every profile will have its own notes, concept ranks, thinking weaknesses, and practice history. Activity in one profile must not change another student's progress.

### Study material and the optional quiz

Students can upload notes to help the app understand what they have studied. The prototype will accept PDFs, JPG/PNG images, Word files (.docx), plain text, and uploaded or pasted video transcripts. Images and PDFs can contain handwritten notes. File-size and page limits will be decided during testing.

A concept found in a student's notes starts at a low rank. It counts as evidence that the student has studied it, while quizzes and brainstorming provide stronger evidence of what they can recall and use.

Students can start brainstorming immediately. A diagnostic quiz is optional, and the engine will continue learning about them through practice.

Quizzes will use both MCQs and short answers in the student's own words. Short answers should carry more weight because they demonstrate recall and understanding. MCQs check basic familiarity and earn a smaller rank increase.

### Concept ranks

**A concept rank is the app's current view of how well one student knows and can use one particular idea.** We use the word *rank* to mean that concept's strength within the student's profile.

Each student has a separate rank for each concept. For example, a student may be comfortable explaining digital literacy but struggle to use the idea of an audit trail in an answer. A single label such as "good at e-governance" would hide that difference.

Ranks help the student see specific weak areas. They also help the engine choose useful questions, decide how much help to offer, and bring missed ideas back into practice.

The rank comes from evidence. Finding a concept in uploaded notes suggests that the student has studied it, so it starts at a low rank. Recalling it in a quiz or brainstorm gives stronger evidence. Connecting it clearly to the question gives more evidence than writing its name alone. The engine also records whether the student needed a hint or a reveal.

#### An example of a rank changing

Suppose a student's notes explain that limited digital literacy can make online public services difficult to use.

1. **The notes are uploaded.** Digital literacy receives an initial low rank because the app has evidence of study, but has not yet tested recall.
2. **The student writes "digital literacy" in a relevant brainstorm.** They earn some credit for recalling the concept.
3. **They add "online application → difficult to use without digital skills → some citizens remain excluded".** That earns more credit because they connect the concept to the question.
4. **On another question, they need a hint to recover the same idea.** The initial miss lowers the rank. Recovering the idea after a hint earns a smaller improvement than recalling it independently.
5. **Later, they use the concept well on a new question without help.** That provides stronger evidence and earns a larger improvement.

The exact numerical changes remain open. The principle is that ranks follow what the student demonstrates, with the amount of help kept visible.

#### What changes a rank

| Evidence | Effect on the concept rank |
| --- | --- |
| Concept found in uploaded notes | Give it an initial low rank |
| New concept introduced in full feedback | Add it at the lowest rank for future practice |
| Familiar concept missed during a brainstorm | Lower its rank to reflect the missed recall |
| A relevant keyword recalled | Give partial recall credit |
| A concept connected clearly to the question | Give more credit than a keyword alone |
| Correct recall without help | Give the largest improvement |
| Correct recall after a hint | Give a smaller improvement |
| Understanding after a reveal | Give very little credit; test recall again later |
| Correct recall within the practice target time | Give a small additional benefit over slower correct recall |
| MCQ answered correctly | Give less credit than a successful short answer |

The difference between timely and slower correct recall should stay small in practice mode. Timing should also be explained separately in the feedback.

Ranks must not fall simply because time has passed. A concept that has not been practised recently should become a higher revision priority. Its rank changes after the engine observes the student's recall.

The engine should assess concepts relevant to the question being attempted. A question on one part of a topic does not test everything the student knows about the whole topic.

Specific concepts also inform the broader topic view. For e-governance, that view should help the student see both their stronger areas and the micro-concepts that still need work. We still need to decide how those detailed ranks will be combined.

The brainstorm score and concept ranks serve different purposes. The **score** summarises one attempt at one question. **Concept ranks** carry evidence about individual ideas across many attempts.

The exact rank scale, numerical changes, and method of combining smaller concepts into broader topic ranks remain open. The ordering of the evidence above is a requirement even before those numbers are chosen.

### How the student profile learns

Every practice attempt helps the engine answer two simple questions: **what could this student recall, and how did they approach the question?** It uses both to make the next round of coaching more useful.

[![How the student profile learns](assets/prd/student-profile-learning.png)](assets/prd/student-profile-learning.svg)

Notes provide the starting context. Practice then provides evidence of both knowledge and thinking. The detailed rules for independent recall, hints, and retries are described in the rank table above and the feedback flow below.

### Thinking weaknesses

**A thinking weakness is a recurring difficulty in how a student turns a question into relevant answer ideas.** It concerns their approach to the question, such as how they interpret it, break it down, and connect ideas.

A student can have useful knowledge and still struggle with this process. In the women's empowerment example, they may know about savings groups, collective bargaining, and women's role in household decisions, but repeatedly think only about loans and income when a question uses the word *empowerment*.

There are different things the engine needs to understand:

| What is happening | What the student may need |
| --- | --- |
| They have not studied collective bargaining | Learn the concept, then revisit it in later practice |
| They have studied it but cannot bring it to mind | A recall cue and further opportunities to retrieve it |
| They can recall it, but struggle to connect it to empowerment | Help with the thinking step that links the concept to the question |

Concept ranks capture the evidence about the idea itself. The separate thinking record captures patterns in how the student uses ideas across questions and topics.

The following examples illustrate the kinds of patterns we want to understand. The initial list and hint wording will be refined using Write Smart material and real student attempts.

| Thinking pattern | What it might look like | A useful personalised prompt |
| --- | --- | --- |
| Leaves a keyword too broad | Treats empowerment mainly as earning money, even when other relevant dimensions are familiar | "What else would change in an empowered woman's life?" |
| Names a concept without showing the link | Writes "SHGs" and "bargaining power" but leaves the relationship unexplained | "What becomes possible when women negotiate together?" |
| Misses part of the question's demand | Gives examples of empowerment but does not explain how social capital contributes to them | "What connection is the question asking you to explain?" |
| Repeatedly uses only one angle | Falls back on financial points across questions where other angles are relevant | "Beyond income, which choices or relationships could change?" |

The engine should look for recurring patterns across attempts before treating them as a persistent weakness. It should use the student's actual responses as evidence and revisit its view when later attempts show improvement.

For example, feedback might explain: **"You identified the main keywords, but several points stopped at naming an idea. Next time, add one arrow showing how each idea changes the outcome in the question."** That gives the student a small thinking action they can practise again.

On later questions, the engine should look for the student making those connections independently. That is how we learn whether the coaching is becoming part of their approach. Concept knowledge and thinking patterns can both improve over time, and each should influence future hints and feedback.

### Choosing what to practise

Students can choose a topic themselves or use the engine's recommendations.

Recommendations should give more practice to weak concepts, revisit concepts that have not been tested recently, and occasionally check stronger concepts. The engine should keep strengthening weaker areas while maintaining evidence about stronger ones.

## 6. The student journey

### One question from start to submission

Students can go straight into practice. Within a question, they move freely between the three spaces and receive feedback only after submitting the whole brainstorm, at the time allowed by their mode.

[![One question from start to submission](assets/prd/question-journey.png)](assets/prd/question-journey.svg)

Typed work skips the transcription check. Voice and photo work must be checked before evaluation or rank updates. [See the feedback flow](#hints-retry-and-full-feedback) and [the timing rules](#7-practice-tests-and-timing).

### Start or return

The student creates or selects a local profile. They can add notes, take an optional quiz, inspect their progress, or start practice directly.

They choose a topic or accept a recommendation, then choose practice or test mode and a session size of 1, 5, or 10 questions.

Questions can be actual PYQs or generated UPSC-style questions. Generated questions should draw on PYQ patterns, the syllabus, approved material, and the student's graph, giving more opportunities to practise weak concepts.

### Read the question and think independently

The student identifies the important keywords or phrases. They can optionally write a short explanation of what they think the question asks. Skipping that explanation should not create friction or reduce credit.

There are separate spaces for Intro, Body, and Conclusion. The student can move freely between them.

The engine waits for the complete brainstorm before giving feedback. It should not correct keyword selection, explain the question, or provide hints during the student's independent attempt.

### Submit in the preferred format

The student can type, speak, or upload a photo of handwritten points using GPT's input capabilities.

For voice and photos, the app shows an editable text version. The student checks and corrects it before the engine evaluates the work or updates ranks.

Feedback and rank updates must use the confirmed text. Only confirmed textual versions of the submitted work should remain in the end; original brainstorm photos and recordings should be deleted after processing and confirmation. The independent attempt and retry must remain distinguishable so the engine can explain the credit given to each.

This rule concerns brainstorm submission media. Original uploaded study files stay on the laptop until the student deletes them, so feedback references can open the relevant pages for revision. These study files are kept separately from the photos and recordings submitted as brainstorm attempts.

### Receive hints, retry, or reveal

Once feedback is due, the engine first shows what the student did well and gives personalised hints, prioritising relevant concepts the student has studied but failed to recall. The student gets another chance to add or improve points. The score, missed points, and concept-rank changes stay hidden at this stage.

There is also a direct option to reveal the full feedback without completing the retry.

After the retry, or when the student chooses to reveal, the engine shows the score, explains the missed points and concept-rank changes, and introduces a few important new points separately. New concepts introduced this way enter the student's graph at the lowest rank and are tested again later.

The app then updates the student's progress based on their independent response, the hints they needed, their retry, and the revealed material.

## 7. Practice, tests, and timing

| Behaviour | Practice mode | Test mode |
| --- | --- | --- |
| Session sizes | 1, 5, or 10 questions | 1, 5, or 10 questions |
| Time allowance | A target the student can exceed | An enforced limit |
| Extra time | Show and record it | Timed work stops at the limit |
| Feedback in a set | After each completed question | After the whole set |
| Closing or reloading the app | Restore saved work and the session | Restore saved work; the test clock keeps running while away |

A 10-mark question has a target of **2 minutes**. A 15-mark question has a target of **3 minutes**. The target covers the initial brainstorm, including keyword selection and the Intro, Body, and Conclusion.

The second attempt after hints has its own target, set at half the initial allowance: **1 minute for a 10-mark question** and **1 minute 30 seconds for a 15-mark question**.

Retries follow the same mode rules. In practice mode, students can continue beyond the retry target and the extra time is recorded. In test mode, the retry stops at its own time limit. The initial attempt and retry remain separate in the practice history so their timing and the help used can be understood.

For a test set, those allowances add up into one overall time limit. Students can distribute the time freely across questions. The engine records time spent on each question and uses it in feedback.

For paper-based sets, students select the active question in the app and switch it as they move between questions. The app records time against the selected question, accumulating time across visits. Switching questions does not pause or reset the overall test timer.

In practice, the student can extend the time. The app records the full time taken and explains timing separately, without cutting off their thinking.

In test mode, uploading handwritten work and checking photo or voice transcriptions happen after the timed brainstorm and do not use the test allowance. Students may correct misread or misheard content at this point, but may not add new points after time has expired.

The app should autosave work and restore an interrupted session. Reloading or closing the app must not pause a test or give it a new deadline.

### When feedback appears in each mode

Both modes support 1, 5, or 10 questions. The main difference is when the student sees feedback and whether the time limit can be exceeded.

[![When feedback appears in each mode](assets/prd/practice-and-test.png)](assets/prd/practice-and-test.svg)

In practice, a target can be exceeded and the extra time is recorded. In tests, the shared deadline is enforced. Uploading handwritten work and checking transcriptions happen outside the timed test work, with corrections limited to capture errors.

## 8. What useful feedback should contain

### Hints, retry, and full feedback

This flow begins when feedback is due: after each question in practice, or after the complete set in a test. First, show what the student did well and personalised hints to help them recover familiar knowledge. Show the score, missed points, and rank changes only after the retry or when they choose to reveal full feedback.

After a test set, students review one question at a time. For each question, they can try again after seeing the hints or choose to reveal full feedback directly. Each retry has the question's own retry time limit described above.

[![Hints, retry, and full feedback](assets/prd/feedback-and-recall.png)](assets/prd/feedback-and-recall.svg)

Independent recall earns the most credit. Hinted recall earns less, and seeing a reveal earns very little. A relevant keyword earns some credit; a clear connection to the question earns more.

Feedback is the main product experience. A student should feel that the engine understands their preparation and gives them something they can use on a later question.

It should explain:

- What they identified correctly and connected well.
- Which familiar, relevant points they failed to recall.
- Where they named a concept but did not connect it to the question's requirement.
- Which thinking step or recurring weakness affected their approach.
- What they added independently and what required help.
- A few important new points, clearly separated from familiar knowledge they missed.
- How their concept ranks changed and the evidence for those changes.
- What their timing suggests about their practice.

For now, include a simple brainstorm-quality score out of 10 for both 10-mark and 15-mark questions. The score reflects only the first independent attempt. Explain improvements after hints separately, so the student can distinguish what they recalled independently from what they recovered with help. Those later improvements still contribute to concept ranks according to the help needed. This scale is provisional and can change as we learn from testing. The main emphasis stays on the personalised explanation; refining the score is a lower priority. We will develop the detailed scoring rubric together using Nitin's first few reviewed brainstorm responses.

Feedback should link missed points, factual corrections, and new points to the relevant page or section of the student's notes or approved material. Students should be able to revisit these references during revision.

The engine must accept relevant original reasoning even if it differs from a reference answer. A reference is not an exhaustive list of acceptable points. The student should not see an administrative label saying that their concept is outside approved material.

Factual claims that cannot be verified should be flagged separately from the credit given for relevant reasoning. The engine should not invent support for a correction or imply that a source says something it does not say.

### Challenging feedback

A student can challenge feedback if they think the engine misunderstood them or assessed a point incorrectly.

The engine should recheck the original confirmed response. If it made a mistake, it must correct both the feedback and the related concept-rank changes.

## 9. Seeing progress and managing a profile

Students should have both an expandable topic-and-concept view and a visual map of connected concepts.

They should be able to see their specific concept ranks, how those relate to broader topics, their thinking weaknesses, and their practice history. The views should help them understand what needs work and connect that understanding to useful practice.

The local prototype will include basic controls to remove uploaded notes and delete or reset a profile. Creating and switching profiles should remain simple.

Resetting a profile keeps its uploaded notes, clears practice history and thinking weaknesses, and rebuilds the initial low concept ranks from those notes. It gives the student a fresh start with their existing study material.

Removing a note keeps the student's practice history and ranks earned through practice. If a concept was marked as studied only because of that note, remove that initial status. Other notes and practice evidence can still support the concept.

If earlier feedback refers to a deleted note, keep the feedback and label the reference **"Source removed"**, so the student understands why it can no longer be opened.

## 10. Speed, cost, and local data

During prototype testing, a wait of up to about a minute is acceptable for useful personalised hints or feedback. We will measure response times and optimise after observing the actual experience.

There is no fixed monthly GPT budget yet. Keep running costs low and track usage during testing so we can estimate a sensible budget. Make usage, cost per session, and response time visible to the team during testing.

The prototype should preserve a student's submitted work when processing fails, so a failed AI request does not force them to repeat their brainstorm. A failed request is not evidence about their knowledge.

Profiles and source material will be managed locally in this stage. GPT still needs the relevant input to process a request; running the app locally does not mean AI processing happens on the laptop. Student data and credentials must stay out of the Git repository.

Model choice and the technical approach to providing approved context will be decided during implementation, with cost and quality measured against the same sample work.

## 11. How we will judge the prototype

Initial testing should show a meaningful benefit when using the app with real student notes and new questions.

We will start with Nitin's own notes and brainstorm responses. He will review whether the engine understands the material and his responses, and whether its hints and feedback are useful and personalised. This gives us an initial way to find and correct problems before testing with other students.

We will choose the initial PYQs together after Nitin shares his notes.

We will decide how to compare the app with ordinary ChatGPT after the first working flow is ready.

After testing the local flow with Nitin, we will decide the criteria for inviting a small student group, including the feedback quality, personalisation, and reliability we need to see.

The prototype should demonstrate that it:

- Understands the relevant content of the student's notes well enough to use it in coaching.
- Gives hints that reflect that student's preparation and weaknesses.
- Helps the student recover relevant points they had studied but missed.
- Helps them recall and connect more useful points on later, unseen questions.
- Gives feedback and thinking cues the student can remember during later practice.
- Feels more personal and useful than a normal ChatGPT conversation.

Increasing ranks alone is not enough to show that this works. We need to examine the student's responses on new questions and the help they needed.

During testing, record the relevant points and connections in independent attempts, what changed after hints, whether feedback is applied on later questions, our corrections to the evaluation, response times, and GPT usage and cost. We have not fixed numerical success thresholds yet.

### Behaviour to verify in the local prototype

| Area | What must work |
| --- | --- |
| Profiles | Notes, ranks, weaknesses, and history remain separate across profiles |
| Shared sources | Unapproved online material does not enter the shared knowledge |
| New concepts | Relevant additions can enter a personal graph; shared additions wait for team review |
| Question generation | Questions are generated directly; the team can review samples during testing |
| Independent thinking | No feedback or hints appear before the complete initial brainstorm is submitted |
| Input confirmation | Voice and photos are checked as editable text before evaluation or rank changes |
| Recall credit | Keywords earn some credit; relevant connections earn more; independent recall earns more than prompted recall |
| Revision | Weak and overdue concepts return, stronger concepts are still revisited, and time alone does not lower ranks |
| Modes and sets | The agreed timing and feedback behaviour works for sessions of 1, 5, and 10 questions |
| Test interruptions | Work is restored after a reload and the test deadline does not move |
| Feedback choices | Students can retry after hints or reveal the full feedback directly |
| References | Feedback points to the relevant source page or section |
| Original reasoning | Valid relevant reasoning earns credit even when it differs from the reference |
| Challenges | An evaluation mistake can be corrected along with its rank changes |
| Progress | Both the topic list and connected-concept map reflect the student's profile |
| Data controls | Notes can be removed and profiles can be reset or deleted |
| Removed notes | Practice history and practice-earned ranks remain; unsupported initial studied status is removed; earlier feedback labels the deleted source as "Source removed" |
| Submission media | Original brainstorm photos and recordings do not remain after processing and confirmation |

These checks establish that the agreed behaviours work. Team review and repeated practice are still needed to assess whether the coaching is useful.

## 12. Suggested build order

This is a proposed order for building the agreed prototype. It does not remove any feature from the scope above or commit us to dates.

1. **Prepare the foundation.** List the syllabus boundaries, source collection, and PYQs. Create and review the initial concept structure and representative examples for evaluation.
2. **Make one complete question work.** Build the local profile flow and a typed brainstorm with keyword selection, the three spaces, personalised hints, a retry, full feedback, references, and rank changes.
3. **Strengthen the personal context.** Connect note uploads, quizzes, thinking weaknesses, recommendations, progress views, and feedback challenges. Test with separate profiles and new questions.
4. **Complete the input and session options.** Add voice and photo confirmation, practice and test sets, time tracking, autosave, and recovery. Verify that timing and capture rules work together.
5. **Review the whole local experience.** Finish the optional methods section, review controls and data controls, inspect costs and response times, and test whether feedback helps on later questions.

Features in these steps depend on one another and may be developed together. Once the local core flow is useful and reliable, plan the separate step of hosting it for a small student group.

## 13. What remains open

The following decisions need further work. They should not be treated as settled requirements from the older prototype documents.

| Open item | What we need to decide |
| --- | --- |
| Content mapping and collection | Map the agreed Polity and Governance practice scope to specific syllabus lines; record source titles, editions, and files; investigate cross-topic and hard-to-classify questions through the AI research below |
| Brainstorming methods | Review the Write Smart material; define the initial methods, worked examples, thinking weaknesses, and useful hint styles |
| Evaluation and score | Develop the detailed rubric together using Nitin's first few reviewed brainstorm responses; revisit the provisional score out of 10 when useful. The score reflects the independent attempt; improvements after hints are explained separately. Show strengths and hints first, then score, missed points, and rank changes after retry or full reveal |
| Rank rules — AI research | Keep the exact rank scale and update weights open for AI research. Use the agreed recall principles as the starting point; also investigate how concept ranks inform broader topic ranks |
| Input and timing details | Decide study-file size and page limits during testing; design the capture-and-correction flow around a test cutoff |
| Testing decisions | Start with Nitin's notes and brainstorm responses, reviewed by him. Choose the initial PYQs together after he shares his notes. Decide the comparison with ordinary ChatGPT after the first working flow is ready. Define the criteria for inviting a small student group after local testing with Nitin |

There is also no fixed monthly budget or deadline. These will be revisited using what we learn from local testing.

### AI research for the broader product

These six areas are starting points for our AI and ML research. They cover the larger product as it grows across more topics, material, and students. The prototype remains GPT-only. Research can also explore specialised models for later versions, using the evidence and practice data we collect along the way.

The shared goal is to understand each student more accurately and help them think and recall better on new questions. For each area, we should begin with a clear example, compare possible approaches, and examine whether the extra complexity produces a useful improvement.

#### 1. How should we represent what a student knows?

We need to work out what each interaction tells us about a student's knowledge. Uploaded notes, an MCQ, an independent brainstorm, and a response after a hint provide different kinds of evidence. We also need to understand how much confidence to place in a rank after one attempt compared with several attempts on different questions.

For example, two students might both write "collective bargaining". One recalls it independently and explains its relevance. The other writes it only after a strong hint. Their profiles should capture that difference, even though the same words appear in both responses.

The exact rank scale and update weights remain open for AI research. The agreed principles set the direction: independent recall earns the most credit, recall after a hint earns less, and understanding a revealed point earns very little. Research should explore how to combine this evidence, account for question difficulty, and connect micro-concept strength to broader topic strength. A useful starting point is [knowledge tracing](https://arxiv.org/abs/2201.06953), which studies how to estimate student knowledge from practice history. Our current rule remains: time passing can increase revision priority, while rank changes follow observed recall.

**A useful first step:** Propose a student model and show how it changes through a few example practice histories, including misses, hints, successful recall, and corrections to an assessment.

#### 2. How should the engine build and use context?

We need to decide how to organise the shared material, connect it to each student's notes, and select what the engine needs for a particular question. This includes recognising when different phrases refer to the same concept, preserving source references, and finding useful links between topics.

For example, a question on digital exclusion may need the syllabus demand, relevant PYQ patterns, approved material on access barriers, the student's own notes on digital literacy, and evidence that they repeatedly overlook access issues. A large collection of unrelated notes would be less useful than those specific pieces.

Research should compare ways to build and maintain the concept map and assemble this context. As the product grows, it should also examine how new or conflicting material is reviewed and introduced. [Context retrieval](https://developers.openai.com/api/docs/guides/retrieval) is one area to explore; the choice of tools and any additional models remains a separate design decision.

**An open research question: how should we handle connected and hard-to-classify questions?**

UPSC questions can bring several syllabus areas together. Some have an obvious starting topic but leave room for arguments from other areas; others are difficult to place in a single syllabus bucket. We need to understand how the engine should represent and work with these questions.

For example, an answer about effective local self-government could connect political powers, economic constraints, and public service delivery. A short argument such as **limited local revenue → difficulty hiring staff → weaker service delivery** may be useful because it explains a constraint relevant to the question. Its value comes from that connection, even if parts of the idea are usually studied under a different paper.

We should investigate how one question can connect to several topics, how to handle questions with no clear primary topic, and how to find useful context across those links. We also need to distinguish relevant connections from unrelated information, decide how cross-topic evidence contributes to the student's profile, and determine which adjacent material needs to be added and reviewed. These remain research questions; the prototype's practice scope stays as defined above.

**A useful first step:** Take one topic and compare the feedback produced using general material, relevant student notes, and notes plus practice history. Inspect the sources used, the quality of the feedback, and the cost.

#### 3. How can we make assessment dependable?

The engine's assessment drives its feedback, ranks, and recommendations. We need to investigate how accurately it recognises relevant points, distinguishes a keyword from an explained connection, checks factual claims, and accepts valid original reasoning.

For example, "digital skills needed → online-only services can exclude some users" may express a useful connection in very few words. The engine should recognise that meaning when a student uses arrows, abbreviations, or full sentences. It should also avoid filling in reasoning the student did not express. Research on [LLM judges](https://arxiv.org/abs/2306.05685) provides useful starting points for checking issues such as favouring longer responses.

**A useful first step:** Build a small set of brainstorms that we review together, with clear examples of the credit each point deserves. Compare GPT's assessments with those judgements and record the errors. This can later help us evaluate specialised assessment models as well.

#### 4. Which coaching helps a student think better?

We need to understand which hints and thinking prompts help a particular student retrieve and connect ideas. A useful hint depends on why they are struggling: the idea may be unfamiliar, temporarily forgotten, or difficult for them to apply to the question.

For example, a student who repeatedly treats empowerment only as income may benefit from being asked what other choices an empowered woman can make. A student who already identifies several dimensions may instead need help explaining how social capital contributes to each one.

Research should explore how to identify these patterns, choose the amount of help, and check whether the student later uses the thinking method independently. Work on [balancing help and independent thinking](https://www.cs.cmu.edu/~bmclaren/pubs/KoedingerEtAl-IsItBetterToGiveThanToReceive-CogSci2008.pdf) is relevant here.

**A useful first step:** Compare a few hint sequences for the same response, then check what the student can do on a later question without those hints.

#### 5. What should the student practise next?

We need a way to choose useful questions from both PYQs and generated practice. The choice should consider weak concepts, stronger concepts due for a check, areas with little evidence, thinking weaknesses, and question difficulty.

For example, after a student uses a concept successfully following a hint, a later question could test that concept in a different setting. This would help us see whether they can retrieve and apply it independently. At the same time, their practice should continue to revisit other parts of the syllabus.

Research should examine how to generate questions with a clear purpose and how to choose a useful mix over many sessions. As real practice data grows, we can investigate models that learn which question is most helpful for which student.

**A useful first step:** Propose a simple question-selection approach, demonstrate it on a few student histories, and define how we would compare it with a more advanced recommendation model later.

#### 6. How will we know the student is actually improving?

We need evidence that the coaching improves later independent performance. An immediate retry shows what the student can do with help. Later, unseen questions let us examine what they have retained and whether their approach has improved.

For example, after receiving feedback about breaking down empowerment, can the student unpack a different broad idea, such as accountability, without being reminded? We should also check whether familiar concepts return more readily on new questions.

This requires deciding what to record from the beginning: the question, confirmed response, concepts being tested, hints shown, retry, timing, assessment corrections, and rank changes. Keeping track of the model and prompt used will help us understand changes in results. These records should follow the agreed data-retention rules.

**A useful first step:** Design a small comparison of ordinary GPT feedback and personalised coaching, using later questions to check learning. This evaluation and data plan should also identify what evidence would support training useful student, assessment, or recommendation models in the future. [Evaluation guidance](https://developers.openai.com/api/docs/guides/evaluation-best-practices) can help structure the comparison.

Across all six areas, we should track quality, response time, and running cost. A more advanced model earns its place when testing shows a worthwhile improvement for students.

## Planning references

These links informed the discussion. Listing them here does not approve them as part of the app's shared study material.

- [UPSC's Civil Services Examination 2025 notice](https://upsc.gov.in/uploads/2026/05/Civil-Services-Preliminary-Examination-2025-Notice-E.pdf#page=33) provides the official GS2 syllabus area used in the e-governance breakdown. The micro-concept structure in this PRD is illustrative and will be reviewed by us.
- [Vision IAS Polity and Governance](https://cdn.visionias.in/value_added_material/1a4b2-mains-365---polity-and-governance.pdf) provides an example of material organised into smaller topics alongside syllabus-wise PYQs.
- [OpenAI's GPT-6.3 Astra documentation](https://developers.openai.com/api/docs/models/gpt-6.3-astra) documents text, image, and audio input support. This supports the feasibility of the input requirement; it does not establish accuracy on our students' handwriting or select the final model.
- [OpenAI's document-understanding guidance](https://developers.openai.com/cookbook/examples/multimodal/document_and_multimodal_understanding_tips) discusses direct interpretation of handwritten and scanned material. We still need to test real notes, abbreviations, and arrows.
