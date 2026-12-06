---
id: knowledge
name: Knowledge: claims, sources, verifications and lessons
kind: pattern and knowledge
description: Types for keeping track of what a team believes and why: claims, sources, verifications, assumptions, hypotheses and lessons learned, and the decisions that rely on them; with a glossary of common terms of evidence and reasoning.
part schema: The types Claim, Source, Verification, Assumption, Hypothesis and Lesson learned, the default type ADR, the type Term, their statuses and links.
part rules: Coverage rules at level report: every claim comes from a source, and every validated claim has a verification.
part content: A glossary of common terms of evidence, reasoning and learning.
part example: A worked example: should a cache be added, with claims, sources, checks, an assumption and a lesson.
---
Write a claim for each statement the work depends on, and link it to the source it comes from. When someone checks it,
add a verification that checks the claim, and set the claim to Validated or Rejected. Assumptions are taken as true
without proof; hypotheses are stated so that a test can show them wrong. Decisions rely on claims and assumptions:
when one of them turns out wrong, the links show which decisions to look at again. Lessons learned record what
experience taught, and what they were learned from.

The folder Diagrams holds the diagram of the worked example, which uses every type and link, and a concept map of each
glossary section. In a concept map, read each link from the upper term to the lower one: "Deduction is a kind of
Inference". The links are of the type relates to, with the relation as their label.

The Assumption type is the same as in the Economics template, so both can be used together. The rules report claims
without a source and validated claims that nobody checked. Glossary terms come in as Proposed.

## content TERM: Glossary/Evidence and sources
- **Claim**: A statement presented as true, which can be checked.
- **Fact**: A statement that has been checked and found true, as far as is known.
- **Opinion**: A view or judgement that is not based on proof.
- **Evidence**: Information that supports or weakens a claim.
- **Source**: Where information comes from, such as a document, a measurement, a dataset or a person.
- **Primary source**: A first-hand record, such as original data, a measurement or a direct account.
- **Secondary source**: A work that describes, summarises or interprets primary sources.
- **Citation**: A reference that identifies a source precisely enough for others to find it.
- **Provenance**: The record of where a piece of information or data came from and how it changed on the way.
- **Peer review**: Evaluation of work by others with expertise in the same field before it is accepted.
- **Single source of truth**: Keeping each piece of information in one authoritative place, of which everything else is a copy or a reference.
> Evidence | supports or weakens | Claim
> Fact | is a confirmed | Claim
> Opinion | is not based on | Evidence
> Evidence | comes from | Source
> Primary source | is a kind of | Source
> Secondary source | is a kind of | Source
> Secondary source | interprets | Primary source
> Citation | identifies | Source
> Provenance | records the origin of | Evidence
> Peer review | examines | Claim
> Single source of truth | names one authoritative | Source

## content TERM: Glossary/Reasoning
- **Premise**: A statement taken as a starting point of an argument.
- **Inference**: Reaching a conclusion from premises or evidence.
- **Deduction**: Reasoning from general premises to a conclusion that must be true if the premises are.
- **Induction**: Reasoning from observed cases to a general conclusion that is probable but not certain.
- **Abduction**: Reasoning from an observation to the explanation that would best account for it.
- **Assumption**: Something taken as true without proof, often to make progress possible.
- **Hypothesis**: A proposed explanation or prediction, stated so that observation or experiment can show it wrong.
- **Falsifiability**: The property of a statement that some possible observation could show it to be false.
- **Correlation**: A relationship in which two quantities tend to change together.
- **Causation**: A relationship in which a change in one thing brings about a change in another; correlation alone does not show it.
- **Confounding variable**: A factor that influences both quantities under study and so creates a false impression of a relationship between them.
- **Uncertainty**: How much is not known about a value or an outcome; it can often be estimated and stated.
> Inference | starts from | Premise
> Assumption | can serve as | Premise
> Deduction | is a kind of | Inference
> Induction | is a kind of | Inference
> Abduction | is a kind of | Inference
> Abduction | proposes | Hypothesis
> Hypothesis | needs | Falsifiability
> Uncertainty | remains in | Induction
> Correlation | does not show | Causation
> Confounding variable | creates a false | Correlation

## content TERM: Glossary/Checking and bias
- **Verification**: Checking that something meets its specification or that a claim holds.
- **Validation**: Checking that something meets the real need it is meant for.
- **Reproducibility**: Getting the same result when the same analysis is run again on the same data.
- **Replication**: Getting consistent results when a study or experiment is repeated with new data.
- **Sample**: A part of a population studied to learn about the whole.
- **Sampling bias**: A distortion that arises when a sample does not represent the population.
- **Cognitive bias**: A systematic pattern of error in human judgement.
- **Confirmation bias**: The tendency to look for, favour and remember information that supports what one already believes.
- **Survivorship bias**: Drawing conclusions only from cases that passed a selection, overlooking those that did not.
- **Anchoring**: The tendency to rely too much on the first piece of information when making estimates or decisions.
- **Base rate**: How common something is in general, which should be considered when judging a single case.
> Verification | differs from | Validation
> Replication | goes further than | Reproducibility
> Replication | strengthens | Verification
> Sampling bias | distorts | Sample
> Survivorship bias | is a kind of | Sampling bias
> Confirmation bias | is a kind of | Cognitive bias
> Anchoring | is a kind of | Cognitive bias
> Base rate | is often overlooked through | Cognitive bias
> Confirmation bias | can skew | Verification

## content TERM: Glossary/Learning and organising knowledge
- **Lesson learned**: Knowledge gained from experience that should change how future work is done.
- **Retrospective**: A regular meeting in which a team looks back at its recent work to decide what to keep and what to change.
- **Blameless review**: A review of an incident that looks for causes in systems and processes rather than in individuals.
- **Root cause analysis**: A method for finding the underlying cause of a problem rather than its symptoms.
- **Five whys**: A root cause technique that asks "why" repeatedly, about five times, to move from a symptom to its cause.
- **Tacit knowledge**: Knowledge that people have from experience but find hard to write down.
- **Explicit knowledge**: Knowledge that is written down or otherwise recorded so that others can use it.
- **Knowledge base**: An organised collection of information that people or programs can search and use.
- **Taxonomy**: A classification of things into a hierarchy of categories.
- **Ontology**: A formal description of the concepts of a domain and the relationships between them.
- **Glossary**: A list of terms of a field with their definitions, used to agree on meaning.
> Retrospective | produces | Lesson learned
> Blameless review | produces | Lesson learned
> Blameless review | often uses | Root cause analysis
> Five whys | is a technique of | Root cause analysis
> Lesson learned | is recorded as | Explicit knowledge
> Tacit knowledge | is written down as | Explicit knowledge
> Knowledge base | holds | Explicit knowledge
> Taxonomy | organises | Knowledge base
> Ontology | adds relationships to | Taxonomy
> Glossary | can be part of | Knowledge base
