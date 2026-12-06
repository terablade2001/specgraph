---
id: economics
name: Economics: costs, benefits, budgets and assumptions
kind: pattern and knowledge
description: Types for weighing options and decisions by their costs, benefits, budgets, resources and the assumptions behind the numbers; with a glossary of common economic and cost terms.
part schema: The types Cost, Benefit, Budget, Resource, Assumption and Option, the default type ADR, the type Term, their statuses and links.
part rules: Coverage rules at level report: every cost and every benefit belongs to something.
part content: A glossary of common terms of economics, cost and estimation.
part example: A worked example: buy or build a tool for a manual task, with costs, benefits, a budget and resources.
---
Attach costs and benefits to the options of a question or to a decision (cost of, benefit of), so that options can be
compared on the same terms. Give each an amount, a unit (a currency, person-days, hours) and a period. Costs can be
charged to a budget; work needs resources. Every estimate rests on assumptions: write them down and link what relies on
them, so that a changed assumption shows which numbers and decisions to look at again.

The folder Diagrams holds the diagram of the worked example, which uses every type and link, and a concept map of each
glossary section. In a concept map, read each link from the upper term to the lower one: "Forecast is a kind of
Estimate". The links are of the type relates to, with the relation as their label.

The Option type is the same as in the IBIS template, so both can be used together. The rules report costs and benefits
that belong to nothing. Glossary terms come in as Proposed.

The numbers in a model are estimates. Methods are named only where they are widely known.

## content TERM: Glossary/Basic ideas
- **Scarcity**: Resources are limited while wants are not, so every use of a resource means giving up another.
- **Opportunity cost**: The value of the best alternative given up when making a choice.
- **Trade-off**: Gaining more of one thing at the cost of less of another, such as speed against memory or cost against quality.
- **Marginal cost**: The extra cost of producing one more unit.
- **Marginal benefit**: The extra benefit of one more unit.
- **Diminishing returns**: Each additional unit of input adds less output than the one before, when other inputs stay fixed.
- **Economies of scale**: Lower cost per unit as the amount produced grows, because fixed costs are spread over more units.
- **Supply and demand**: The model in which the price of a good settles where the quantity buyers want equals the quantity sellers offer.
- **Price elasticity of demand**: How much the quantity demanded changes when the price changes, in relative terms.
- **Externality**: A cost or benefit of an activity that falls on people who are not part of it.
- **Inflation**: A general rise in prices over time, which lowers what an amount of money can buy.
- **Incentive**: Something that motivates a person or organisation to act in a certain way.
> Scarcity | forces | Trade-off
> Opportunity cost | measures what is given up in | Trade-off
> Incentive | influences the choice in | Trade-off
> Marginal benefit | is weighed against | Marginal cost
> Diminishing returns | lowers | Marginal benefit
> Economies of scale | contrasts with | Diminishing returns
> Price elasticity of demand | describes demand in | Supply and demand
> Externality | is not priced in | Supply and demand
> Inflation | raises the prices set by | Supply and demand
> Scarcity | underlies | Supply and demand

## content TERM: Glossary/Costs
- **Fixed cost**: A cost that does not change with the amount produced, within a range, such as rent.
- **Variable cost**: A cost that changes with the amount produced, such as materials.
- **Direct cost**: A cost that can be traced to one product, project or activity.
- **Indirect cost**: A cost shared by several products or activities, such as administration; also called overhead.
- **Unit cost**: The total cost divided by the number of units produced.
- **Sunk cost**: A cost already spent that cannot be recovered; it should not influence future decisions.
- **Capital expenditure (CapEx)**: Spending on assets that are used for several years, such as equipment.
- **Operating expenditure (OpEx)**: Spending on running the business day to day, such as salaries and services.
- **Depreciation**: Spreading the cost of a physical asset over the years it is used.
- **Amortization**: Spreading a cost or the repayment of a loan over a period; also used for intangible assets.
- **Total cost of ownership (TCO)**: All costs of an asset over its life: buying, running, maintaining and disposing of it.
- **Life-cycle cost**: The total cost of a product or system from its conception to its disposal.
- **Cost of delay**: The value lost by finishing something later rather than sooner.
- **Make-or-buy decision**: Choosing between producing something inside the organisation and buying it from outside.
> Fixed cost | contrasts with | Variable cost
> Direct cost | contrasts with | Indirect cost
> Unit cost | includes a share of | Fixed cost
> Unit cost | includes | Variable cost
> Depreciation | spreads | Capital expenditure (CapEx)
> Amortization | is the counterpart for intangible assets of | Depreciation
> Operating expenditure (OpEx) | contrasts with | Capital expenditure (CapEx)
> Total cost of ownership (TCO) | includes | Capital expenditure (CapEx)
> Total cost of ownership (TCO) | includes | Operating expenditure (OpEx)
> Life-cycle cost | covers more stages than | Total cost of ownership (TCO)
> Make-or-buy decision | compares | Total cost of ownership (TCO)
> Sunk cost | should not count in | Make-or-buy decision
> Cost of delay | counts in | Make-or-buy decision

## content TERM: Glossary/Value over time
- **Time value of money**: An amount of money now is worth more than the same amount later, because it can be invested or used meanwhile.
- **Cash flow**: The money coming into and going out of an organisation or project over a period.
- **Discount rate**: The rate used to convert future amounts of money into their value today.
- **Net present value (NPV)**: The sum of all future cash flows of a project, each discounted to today, minus the initial investment.
- **Internal rate of return (IRR)**: The discount rate at which the net present value of a project is zero.
- **Return on investment (ROI)**: The gain from an investment relative to its cost, usually as a percentage.
- **Payback period**: The time it takes for an investment's returns to repay its cost.
- **Break-even point**: The volume or time at which total revenue equals total cost, so there is neither profit nor loss.
- **Profit margin**: Profit as a share of revenue.
> Time value of money | is expressed by | Discount rate
> Net present value (NPV) | uses | Discount rate
> Net present value (NPV) | sums | Cash flow
> Internal rate of return (IRR) | is the rate that sets to zero | Net present value (NPV)
> Return on investment (ROI) | is computed from | Cash flow
> Payback period | is read from | Cash flow
> Profit margin | is zero at | Break-even point
> Break-even point | can be found from | Cash flow

## content TERM: Glossary/Budgets and estimates
- **Budget**: An amount of money or another resource set aside for a purpose and a period.
- **Forecast**: An estimate of future values, such as costs or revenue, based on what is known now.
- **Variance**: The difference between a planned or budgeted value and the actual one.
- **Contingency**: An amount added to an estimate or budget to cover risks that may happen.
- **Estimate**: An approximate judgement of a quantity, such as cost or effort, made with incomplete information.
- **Three-point estimate**: An estimate from an optimistic, a most likely and a pessimistic value; the PERT method weights them as (optimistic + 4 x most likely + pessimistic) / 6.
- **Cost-benefit analysis**: Comparing the expected costs and benefits of options, often in money, to choose between them.
- **Sensitivity analysis**: Checking how much a result changes when one input or assumption changes.
- **Resource**: Anything limited that work needs, such as people, time, money, equipment or material.
- **Brooks's law**: The observation that adding people to a late software project makes it later, because new people need time to become productive and communication grows.
> Forecast | informs | Budget
> Variance | compares the actual value with | Budget
> Contingency | is added to | Budget
> Contingency | is added to | Estimate
> Forecast | is a kind of | Estimate
> Three-point estimate | is a kind of | Estimate
> Cost-benefit analysis | uses | Estimate
> Sensitivity analysis | checks the result of | Cost-benefit analysis
> Budget | sets aside | Resource
> Brooks's law | warns against adding | Resource
