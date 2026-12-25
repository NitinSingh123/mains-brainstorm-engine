# Anviksha entity engine

**Working model v0.1 for Nitin and Shashank**

Can Anviksha recognise the ideas in a student's rough notes and tell when the student has connected them to the question? We will compare manual and AI-generated knowledge graphs for **Parliament and State Legislatures** and **Self-Help Groups (SHGs) in development**.

**Start here.** Read the example below, then inspect the [same example as JSON](example.json). The JSON is a suggested way to exchange results. We can change the fields as we learn. Scoring, weights and ranks are outside this experiment.

## How the engine uses GPT and the graph together

GPT has two jobs. When [building the graph](#how-we-build-the-shared-knowledge-graph), it can propose ideas beyond the approved readings for team review. When a student submits a brainstorm, GPT should also be free to recognise valid reasoning the graph has missed.

**Proposed flow for each submitted brainstorm**

```mermaid
flowchart TD
    Q["Question and original brainstorm"] --> A["Independent GPT reasoning<br/>What works? What else could help?"]
    Q --> B["Graph matching<br/>Which ideas and links appear?"]
    G["Reviewed knowledge graph<br/>and source passages"] --> B
    A --> C["Compare both readings against<br/>the question and the student's words"]
    B --> C
    C --> D["Choose a strength and a useful hint"]
    P["Prior practice and notes<br/>when available"] --> D
    D --> E["Student retries or asks<br/>for full feedback"]
    E --> F["Explain the feedback and save<br/>what the student did with and without help"]
    C -.->|New idea or link| R["Team review before adding<br/>to the shared graph"]
```

1. **Independent GPT reasoning.** Give GPT only the question and the original response. Ask it to identify the student's argument, quote the words that support it and flag uncertainty. Then ask GPT to suggest other ways to answer the question, including connections across subjects. Keep those suggestions separate from what the student actually wrote.
2. **Graph matching.** Use the same question and response to find related entities, relationships and source passages. Separate ideas the student expressed from ideas the graph suggests as possible additions.
3. **Resolve disagreements.** Check each interpretation against the student's words and the question's demand. Credit a valid original argument even if the graph has no match. If a factual claim needs verification, check the sources separately. If the evidence is ambiguous, keep the interpretation open.
4. **Personalise the coaching.** Use prior attempts and any notes to choose a helpful cue. A first-time student can still receive a hint based on this attempt alone. Keep later improvements separate from the independent attempt.

The two readings can run in parallel. The key design choice is that GPT forms its own assessment before seeing graph matches. We still need to test whether separate calls improve feedback enough to justify the cost and delay.

## What we want to recognise

Imagine the question “How can self-help groups (SHGs) strengthen women's financial independence?” We wrote this example to illustrate the design. It is separate from the actual previous year questions used for testing.

| What the student writes | What we can reasonably infer |
| --- | --- |
| SHGs, credit, income | The student has named relevant ideas. Their connection is unclear. |
| SHGs → credit → own income | The arrows express a possible route to earning income. Control over that income remains unclear. |
| SHGs → credit → own income, but family controls spending | The student has distinguished earning money from deciding how to spend it. |
| She earns more but still needs permission to spend | The student has made the same distinction in everyday words. The link to SHGs still needs checking. |

For the second response, a useful hint would be “You showed how she could earn money. Who decides what happens to it?” The first step is to identify exactly what the student expressed. A graph can suggest the next question without supplying a missing connection on the student's behalf.

## What belongs in the graph

An **entity** is a distinct idea or thing. It becomes a **node** in the graph. A **relationship** is a labelled arrow between two nodes. **Properties** describe either one.

```mermaid
flowchart TD
    A["Self-help groups"] -->|can facilitate| B["Access to credit"]
    B -->|can help generate| C["Independent income"]
    C -->|can support| D["Financial independence"]
    E["Control over income"] -->|can strengthen| D
    F["Family control over spending"] -->|can limit| E
```

These arrows illustrate possible arguments. Each needs support before it enters the shared graph.

| Part | How we will handle it |
| --- | --- |
| Entity | Give each distinct idea a stable ID, a name, a short definition and an underlying type. Include fine distinctions such as earning income versus controlling it. Abstract ideas like dignity and agency also belong when their meaning and relevance are clear. |
| Words and aliases | Keep true synonyms and abbreviations such as SHG and self-help group under one ID. A keyword can suggest a match. Keep related concepts separate and flag uncertain merges for review. |
| Type and role | We will agree on initial types together. Possible types include concept, institution, law, judgement and programme. AI may propose new types for review. A concept like financial inclusion can be an outcome in one argument and a means in another. Record that role in context. |
| Relationship | Record the source entity, direction, meaning and target. Add explanations, conditions and examples where useful. Preserve qualifiers such as “can” and “only if”. |
| Argument | Keep a separate collection of reviewed arguments and counterarguments linked to the graph. Preserve meaningful chains of reasoning and their limits. GPT can also construct fresh arguments. |
| Previous year question (PYQ) | Give each real question its own node with original wording, year, paper, marks, directive, demand and source. Distinguish what the question mentions from ideas that could help answer it. Keep PYQs separate from learnable concepts. |

## How we build the shared knowledge graph

```mermaid
flowchart TD
    A["Approved syllabus, PYQs and readings"] --> B["Extract ideas and source passages"]
    C["Independent AI exploration"] --> D["Suggest additional ideas and links"]
    B --> E["Compare meanings and resolve aliases"]
    D --> E
    E --> F["Review claims, links and new types"]
    F -->|Approved| G["Shared knowledge graph"]
    F -->|Unclear| H["Keep for review"]
```

1. **Read the topic in three ways.** Break down the syllabus, extract ideas from the approved material and ask what an aspirant could use in a plausible answer. Explore relevant connections across papers. One entity can belong to several topics.
2. **Keep the origins visible.** For every entity and relationship, record how it was discovered, where the supporting evidence lives and its review status. A source reference should identify a document and page or section. An AI suggestion can later gain a source while retaining its original discovery history.
3. **Review before sharing.** Check proposed types, unclear duplicates, unsupported claims and new connections. An approved source can still be interpreted incorrectly. Review the extracted meaning as well as the source.

For the first experiment, we suggest expanding an interdisciplinary link when we can explain how it helps answer a plausible question. Record useful connections at the boundary without recursively mapping every adjacent subject. We can adjust that boundary after seeing the results and response times.

## How a brainstorm meets the graph

The graph is a reference for coaching. A student can make a good argument we have never recorded.

1. **Read the question and the full response.** Preserve phrases, indentation, arrows and branches. Distinguish words copied from the question from ideas added by the student.
2. **Find possible matches.** Look up names and aliases, then use the question and surrounding words to resolve meaning. Keep the exact student phrase beside each proposed match. Allow an uncertain match or no match.
3. **Check the connection.** Separate an isolated mention, a possible implied link, a clearly expressed link and an application to the question. Valid arrows and equivalent prose carry the same meaning. Check direction, conditions and negation.
4. **Look beyond the graph.** Consider original reasoning and new cross-topic links. Recognise valid contributions immediately. Verify uncertain facts separately. Retain personal discoveries in the student's profile and send proposed shared additions for team review.
5. **Use evidence for feedback.** After submission, acknowledge a strength and offer a hint tied to the student's reasoning. Keep the original response, any retry and the revealed explanation distinct. An omitted idea alone cannot establish a lasting weakness.

**Example of a disagreement.** Suppose a student writes “Group meetings → mothers speak in public → daughters see leadership as possible.” The graph may recognise only group participation. GPT can identify the proposed link between visible role models and aspirations. On a question about intergenerational empowerment, credit that reasoning and consider the new link for review. On a question about financial independence, ask the student to explain the economic connection before treating it as an answer to that demand.

## How Nitin and Shashank can compare results

| Stage | Proposed work |
| --- | --- |
| Prepare together | Agree on initial types, freeze the same source list for each topic and set aside unseen questions and brainstorm sheets. Keep those sheets out of graph creation. |
| Work independently | Nitin builds a manual graph. Shashank runs AI extraction on the same material, keeping independent AI suggestions identifiable. Save each first version before comparing. |
| Compare the graphs | Align equivalent meanings before counting differences. Review missing ideas, useful discoveries on either side, duplicates, overly broad or narrow nodes, incorrect links and missing evidence. Record disagreements and why we resolved them. |
| Compare actual matches | Run the same matching process on both graphs using the unseen sheets. Inspect the exact phrases behind matches, overlooked paraphrases, invented connections and valid original points. |
| Compare feedback | Give the same question, answer, reference pack and student history to GPT with and without graph support. Review the outputs without revealing which used the graph. Look for a more useful hint, a missed insight or a false correction. Record cost and response time. |

The manual graph is a starting reference. If AI finds a useful distinction the manual version missed, keep it after review. If both graphs recognise the right concepts but the feedback invents a link, investigate the matching or feedback step.

## Open for the next discussion

- What material will both sides use for each topic?
- Which entity types and relationship labels should we start with?
- Which real examples of shorthand, ambiguity and original reasoning should we reserve for testing?

## Reading behind the design

- [W3C SKOS Primer](https://www.w3.org/TR/skos-primer/) explains concept labels, aliases and links between concepts.
- [Microsoft GraphRAG indexing](https://microsoft.github.io/graphrag/index/default_dataflow/) describes extracting entities and relationships from source passages.
- [LlamaIndex property graphs](https://developers.llamaindex.ai/python/framework/module_guides/indexing/lpg_index_guide/) shows how to guide extraction with predefined types.
- [spaCy entity linking](https://spacy.io/api/entitylinker) illustrates finding candidates and resolving them in context.
- [Nielsen and colleagues on student understanding](https://aclanthology.org/L08-1166/) and [SemEval student response analysis](https://aclanthology.org/S13-2045/) provide examples of evaluating parts of student answers. We still need to test how well those ideas transfer to open-ended UPSC questions.

For the wider product, see the [PRD](../05-prototype-prd.md), [prototype design](../06-prototype-design.md) and [onboarding discussion](../07-onboarding-discussion.md).
