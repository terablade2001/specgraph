---
id: business
name: Business: goals, stakeholders, capabilities and measures
kind: pattern and knowledge
description: Types for modelling why an organisation does something: goals, stakeholders, capabilities, value propositions, processes, key performance indicators and business rules, traced to business requirements; with a glossary of common business terms.
part schema: The types Goal, Stakeholder, Capability, Value proposition, Business process, KPI and Business rule, the default type B-REQ, the type Term, their statuses and links.
part rules: Coverage rules at level report: every business requirement serves a goal, and every KPI measures one.
part content: A glossary of common business and strategy terms.
part example: A worked example: answering customer requests, with one element of every type and every link.
---
Start from the goals: what the organisation wants to reach, and how progress is measured (a KPI measures a goal).
Business requirements (B-REQ) say what is needed to reach a goal and serve it. Stakeholders are linked to what matters
to them; capabilities say what the organisation must be able to do, business processes how it does it, and business
rules the statements that constrain it. A value proposition says what a group of customers gains, and capabilities
enable it.

The folder Diagrams holds the diagram of the worked example, which uses every type and link, and a concept map of each
glossary section. In a concept map, read each link from the upper term to the lower one: "Customer is a kind of
Stakeholder". The links are of the type relates to, with the relation as their label.

The rules report business requirements that serve no goal and measures that measure nothing. Glossary terms come in as
Proposed: adapt the wording to the organisation and approve them.

Methods are named only where they are widely known; their names belong to their owners.

## content TERM: Glossary/Strategy
- **Mission**: A short statement of why an organisation exists and whom it serves.
- **Vision**: A description of the future an organisation wants to bring about.
- **Strategy**: A chosen way to reach long-term goals, saying what to do and, as importantly, what not to do.
- **Goal**: An outcome an organisation wants to reach.
- **Objective**: A specific, time-bound step toward a goal, stated so that its achievement can be checked.
- **OKR (objectives and key results)**: A goal-setting method that pairs each qualitative objective with a few measurable key results.
- **Initiative**: A set of activities started to reach an objective.
- **Roadmap**: A plan that shows the intended order and timing of work toward goals, at a coarse level.
- **Competitive advantage**: Something that lets an organisation serve its customers better or at lower cost than its rivals, and that is hard to copy.
- **Core competency**: A combination of skills and knowledge central to what an organisation does well.
- **SWOT analysis**: Listing an organisation's strengths and weaknesses (internal) and its opportunities and threats (external), to inform strategy.
> Vision | builds on | Mission
> Strategy | is a chosen way toward | Vision
> SWOT analysis | informs | Strategy
> Strategy | aims at | Competitive advantage
> Core competency | is a source of | Competitive advantage
> Strategy | sets | Goal
> Objective | is a step toward | Goal
> OKR (objectives and key results) | pairs key results with | Objective
> Initiative | is started to reach | Objective
> Roadmap | orders and times | Initiative

## content TERM: Glossary/Customers and value
- **Stakeholder**: A person, group or organisation that affects or is affected by a decision or a piece of work.
- **Customer**: Whoever pays for a product or service; not always the same as the user.
- **User**: Whoever uses a product or service directly.
- **Market segment**: A group of customers with similar needs or characteristics, served in a similar way.
- **Value proposition**: The benefit a product or service promises to a group of customers, and why they would choose it over alternatives.
- **Business model**: How an organisation creates value, delivers it to customers and earns money from it.
- **Business Model Canvas**: A one-page template that describes a business model in nine building blocks, such as customer segments, value propositions, channels and revenue streams.
- **Revenue stream**: A way in which an organisation earns money from a customer segment, such as sales, subscriptions or fees.
- **Channel**: The way an organisation reaches its customers, to sell to them, deliver to them or support them.
- **Customer journey**: The steps a customer goes through when becoming aware of, buying and using a product or service.
- **Net Promoter Score**: A measure of customer loyalty based on how likely customers say they are to recommend a product or company.
- **Churn**: The share of customers who stop buying or using a product in a given period.
> Customer | is a kind of | Stakeholder
> User | is a kind of | Stakeholder
> Market segment | groups | Customer
> Value proposition | is promised to | Market segment
> Business model | delivers | Value proposition
> Business Model Canvas | describes | Business model
> Revenue stream | is part of | Business model
> Channel | reaches | Customer
> Customer journey | is the path of | Customer
> Net Promoter Score | measures the loyalty of | Customer
> Churn | counts the loss of | Customer

## content TERM: Glossary/Operations
- **Capability**: Something an organisation is able to do, described independently of who does it or how.
- **Business process**: A repeatable sequence of activities that turns inputs into a result for a customer, inside or outside the organisation.
- **Process owner**: The person responsible for how a business process is designed and how well it performs.
- **Value stream**: The sequence of activities that delivers value to a customer, from request to delivery.
- **Business rule**: A statement that defines or constrains some aspect of the business, independent of any system that enforces it.
- **Policy**: A rule or principle an organisation sets to guide decisions and actions.
- **Lead time**: The time from a customer's request to its fulfilment.
- **Cycle time**: The time it takes to complete one unit of work once work on it has started.
- **Bottleneck**: The part of a system or process with the least capacity, which limits the performance or output of the whole.
- **Service level agreement (SLA)**: An agreement between a provider and a customer on the level of service to be delivered, such as availability or response time, and what happens if it is not met.
- **Outsourcing**: Having an outside organisation perform work that could be done inside.
> Business process | realises | Capability
> Process owner | is responsible for | Business process
> Value stream | runs through | Business process
> Business rule | constrains | Business process
> Business rule | makes concrete | Policy
> Lead time | is measured along | Value stream
> Cycle time | is measured in | Business process
> Bottleneck | limits | Value stream
> Service level agreement (SLA) | can set a target for | Lead time
> Outsourcing | hands to an outside organisation | Business process

## content TERM: Glossary/Measuring and requirements
- **KPI (key performance indicator)**: A measure that shows how well an organisation is progressing toward a goal.
- **Leading indicator**: A measure that changes before the outcome it predicts.
- **Lagging indicator**: A measure that shows an outcome after it has happened.
- **Baseline**: The value of a measure at the start, against which change is judged.
- **Target**: The value of a measure an organisation aims to reach by a given time.
- **Business requirement**: A statement of what an organisation needs in order to reach a goal, independent of any solution.
- **Business case**: A reasoned argument, usually with costs, benefits and risks, for starting a piece of work.
- **Scope**: What a piece of work includes and, as importantly, what it leaves out.
- **Milestone**: A point in time that marks the completion of an important stage of work.
- **Deliverable**: A product, result or document that a piece of work must hand over.
- **Use case**: A description of how a user interacts with a system to reach a goal.
- **User story**: A short description of a need from a user's point of view, often in the form "as a role I want something so that some benefit".
- **Acceptance criterion**: A condition that a result must meet to be accepted by a customer or user.
> Leading indicator | is a kind of | KPI (key performance indicator)
> Lagging indicator | is a kind of | KPI (key performance indicator)
> KPI (key performance indicator) | starts from | Baseline
> KPI (key performance indicator) | aims at | Target
> Business case | argues for the work in | Scope
> Scope | includes | Business requirement
> Scope | includes | Deliverable
> Milestone | can mark the hand-over of | Deliverable
> Use case | details | Business requirement
> User story | details | Business requirement
> Acceptance criterion | is a condition of | User story
