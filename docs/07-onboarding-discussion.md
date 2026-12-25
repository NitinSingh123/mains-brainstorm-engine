# Anviksha: Easy Onboarding

**Working discussion note.** Ways to bring a student's preparation into Anviksha and become a useful companion throughout preparation. Implementation order, tracker levels and testing criteria remain open.

## 1. What we want to solve

Students have years of preparation spread across paper notebooks, PDFs, books and apps. Scanning handwritten notes is the biggest friction.

**A student should be able to start practising immediately. Anviksha should offer several easy ways to share their preparation and gradually learn what they can recall.**

Onboarding continues throughout use. Students can add topics, take another quiz or bring fresh material from their apps and notebooks whenever useful. Each contribution improves the existing profile.

## 2. Different ways students can bring their knowledge

Students can choose and combine these routes. Sharing an entire notebook remains optional.

1. **Select books, coaching material and studied topics.** For example: “I have studied Parliament from Laxmikanth.” Ask which parts they covered. This gives starting clues about exposure; it does not establish recall.
2. **Describe preparation in text or voice.** Students can explain what they have studied, revised or find difficult. Anviksha creates an editable summary. This is an alternative to selecting books and answering optional onboarding questions.
3. **Bring material from note-taking apps.** Investigate OneNote, Apple Notes, Goodnotes and Notability. Use supported connections or exports and shared files. Students can bring selected new material later too; ongoing syncing depends on each app's capabilities.
4. **Upload existing digital material.** Accept PDFs, typed notes, coaching handouts and uploaded or pasted video transcripts. Students can choose relevant material instead of organising their whole collection first.
5. **Add handwritten notes gradually.** During revision or after checking an answer, optionally photograph a relevant page or passage. A quick typed or dictated example also works. Larger uploads remain available to students who prefer them.
6. **Take optional quizzes anytime.** Students can quiz themselves for revision, learning or fun, without first uploading notes. Use short answers to check recall and understanding, with MCQs checking familiarity. Give more weight to short-answer evidence.
7. **Learn through normal brainstorming practice.** Retain the facts, examples and connections students use, and whether they needed hints. After full feedback, optionally ask about one missed concept: **Studied before / New to me / Not sure**.

Explain the benefit of adding notes clearly: **feedback can refer to the student's own facts, examples, connections and source passages.**

## 3. How these inputs come together

```mermaid
flowchart TD
    A["Tell us<br/>Books and topics<br/>Text or voice"]
    B["Share material<br/>Apps and files<br/>Handwritten pages"]
    C["Practise<br/>Brainstorms<br/>Optional quizzes"]
    P["Growing personal<br/>knowledge profile"]
    F["Personalised feedback<br/>and future practice"]
    A --> P
    B --> P
    C --> P
    P --> F
```

| What we have | What it tells us |
|---|---|
| The student says they studied a topic | Reported exposure, awaiting verification. |
| The topic appears in their notes | Material available for personalised feedback; recall remains untested. |
| The student recalls and applies it | Evidence of ability, with independent and hinted recall kept separate. |

Anviksha should suggest concept links and retain available source references. Unclear passages wait for checking. A missing point alone does not establish a lasting weakness. Exact concept-rank rules remain open.

## 4. When the student gives us very little context

**No notes and no quiz is a supported starting point.** Offer a topic and a question, then use reviewed UPSC material and the student's response to give relevant feedback.

- Personalise around the points and connections they actually express. Keep untested topics marked as untested, and avoid claiming to know unseen notes or forgotten material.
- Save what each attempt and retry demonstrates. Even without uploads, practice gradually makes future feedback more personal.
- After full feedback, offer one small optional next step, such as the familiarity check in Section 2. Adding notes should have a clear benefit, without blocking further practice.

If they give no response at all, Anviksha can still explain the question and a worked method. Personalisation remains limited until the student shares something or practises.

The timer starts with the question; feedback follows submission. Keep the original attempt unchanged.

<details>
<summary><strong>Open a worked example: no notes and no quiz</strong></summary>

- **First attempt:** On self-help groups (SHGs), the student recalls savings, loans and income.
- **Hint:** Follow the income point into decision-making. Record whether the student develops the connection with help.
- **Later:** A related question checks whether they now make that connection independently. Anviksha can learn from this even if they never share a notebook.

</details>

## 5. Becoming part of the student's preparation routine

Fit into activities students already do: revision, short quizzes, brainstorming and checking missed points. Each return should offer one useful next activity based on their current topic and earlier practice.

```mermaid
flowchart TD
    A["Study or revise<br/>Add context if useful"]
    B["Brainstorm or take<br/>an optional quiz"]
    C["Personalised feedback<br/>and one next step"]
    A --> B
    B --> C
    C --> A
```

**A simple tracker could show the following. The messages below are illustrative:**

| What the student sees | Example message |
|---|---|
| How much Anviksha understands their preparation | We have practice evidence for Parliament; other topics are still untested. |
| Meaningful practice | You are attempting independently and returning to earlier gaps. |
| Observed improvement | You used an earlier thinking cue on a new question without help. |

Suggest a clear next step, such as one related question. Keep these indicators separate from subject-concept ranks. Exact levels remain open. Upload volume and app opens alone should not determine good use.

**The aim is to earn a lasting place in the student's routine by making practice, revision and recall more useful over time.**

## 6. What we should test next

For a proposed pilot, give GPT a small, reviewed GS2 Polity and Governance reference pack. Start with Nitin, then a small round with 4-6 experienced aspirants.

- **Without notes or quizzes:** Is feedback useful and increasingly personal across sessions? Keep GPT's output separate from expert corrections.
- **A few days later:** Can they apply the concept or thinking cue independently on a related question?
- **With optional pages afterwards:** Compare feedback for the saved original response with and without those pages, keeping other inputs unchanged. Hide which version used notes from the reviewer. Record the student's effort in sharing them.
- **In normal preparation:** Do students choose to return, and does the tracker help them choose a useful next activity?

<details>
<summary><strong>Questions for our meeting</strong></summary>

- Which input routes should we try first?
- What would count as useful feedback for someone who skips every optional input?
- Which tracker messages would help students improve how they practise?

</details>
