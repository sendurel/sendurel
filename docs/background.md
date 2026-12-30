# Background: calculi and logics

Notes from the discussion that led to the design. They explain where the core ideas come from. Nothing here is a rule of the language.

## The sequent calculus

A proof system from Gerhard Gentzen in the 1930s. Each step works on a sequent, `A, B ⊢ C`, read "from A and B, C follows". Every connective has a rule for the left side, how to use it, and a rule for the right side, how to prove it.

Read as a programming language:

- The right side of `⊢` is a producer, a value.
- The left side is a consumer, a continuation.
- A cut connects a producer to a consumer. Eliminating cuts is running the program.

This reading has a line of work of its own. Curien and Herbelin's calculus of 2000 writes a program as a producer, a consumer and a command that cuts them. Wadler showed in 2003 that call-by-value and call-by-name are dual in such a calculus. Downen and Ariola's tutorial of 2018 introduces the whole line, and Binder and others wrote an introduction for compiler writers in 2024. Reading, below, has the titles.

## How first-class a continuation is

The structural rules on the right of `⊢` decide how continuations may be used. It is a dial, not a fixed property.

| Logic | Conclusions | Continuations |
| --- | --- | --- |
| Classical (LK) | Several, freely copied and dropped | First-class and multi-shot, as with `callcc` |
| Intuitionistic (LJ) | Exactly one | A single return that cannot be named |
| Linear or affine on the right | Several, each used at most once | One-shot |

The design sits between the last two. Exits are second-class, captured continuations are linear, and multi-shot ones are allowed only where no cleanup is pending. See the three kinds of continuation in the [compilation model](internals/01-compilation-model.md).

- **The classical row.** Filinski noticed in 1989 that values and continuations are dual. Griffin in 1990 and Parigot in 1992 read control operators as classical logic. Coo, the language of *Above the Cut*, sits in this row: a continuation there may be stored, used twice or never used.
- **The last row.** Bruggeman, Waddell and Dybvig showed in 1996 that a continuation used once is also cheaper to run. It is moved, where one that may be used again is copied.

## Results and continuations are the same thing

A function that returns a result union is interchangeable with a function that takes two continuations. Returning a union means writing a tag that the caller then tests. Passing two continuations means jumping straight to the right branch. When a constructor meets a match, the cut is eliminated and only the jump is left. This is the basis for named exits and for the exit calling convention.

## Call-by-push-value

Paul Blain Levy's calculus from around 1999: a value is, a computation does.

- Value types are inert data, including thunks.
- Computation types describe behavior: return a value, pop an argument, or wait to be asked for a field.
- A function is a computation, not a value. To pass one around it is suspended first.
- Strict and lazy evaluation both embed in it.

In the design, value types are data and computation types are codata. A multi-exit function is a computation with several return shapes.

## Codata, copatterns and polarity

- Codata defined by its destructors goes back to Hagino's work on ML in 1989.
- Copattern matching builds a codata value with one clause for each observation. It is from Abel, Pientka, Thibodeau and Setzer in 2013.
- Polarity is the name of the split. A positive type is defined by how its values are built, and a negative type by how they are used. Zeilberger in 2008 and Munch-Maccagnoni in 2009 are the references that *Above the Cut* gives.

In the design, `data` is the positive side and `codata` the negative side.

## Linear logic

Girard's logic from 1987 treats assumptions as resources that are used exactly once. Copying and dropping become explicit permissions.

- A one-shot continuation is a linear variable. "Must resume or abort" is linear, "may be dropped" is affine, and multi-shot is unrestricted.
- A `use` resource is a linear value whose only consumer is its cleanup.
- Consuming a union is the same as offering a choice of two continuations, which is a De Morgan law in this logic.

Rust's ownership is the affine variant. Session types come from the same place.

## Delimited control

A handler marks the point up to which an operation captures the rest of the work. That is delimited control. The two first accounts that *Above the Cut* cites are Felleisen and others in 1988 and Danvy and Filinski in 1990.

Downen and Ariola gave it a reading in the sequent calculus, in 2012 and 2014. The delimiter is a continuation variable that is bound dynamically, and several named delimiters are several such variables. *Above the Cut* names this as the way to add delimited control to Coo.

In the design a provider is found by scope and not by a binding in the text, which is the same idea. This is a way to read the design. The sequent form does not write a provider this way.

## Other models of computation

All of these compute the same things. They differ in what they make primitive.

| Model | Primitive | Where it shows up in the design |
| --- | --- | --- |
| Lambda calculus | Function application | Ordinary functions |
| Sequent calculus | A producer meeting a consumer | The core and the intermediate code |
| Combinatory logic | A few fixed combinators, no variables | Not used |
| Process calculi and actors | Messages between processes | Tasks and channels; session types as a library |
| Interaction nets | Local graph rewriting | Not used |
| Term rewriting | Rewrite rules on expressions | Not used directly |
| Logic programming | Proof search | The search effect and unification |
| Concatenative calculi | Composition of stack transformers | Not used |
| Object calculi | Objects with self, method call and method update | Codata with self-reference |

An object in the object calculi is codata plus self-reference, late binding and usually mutable state.

## Reading

- Paul Downen, *Above the Cut: Sequent Calculus as a High-Level Programming Language*, POPL 2027.
- Paul Blain Levy, *Call-by-Push-Value: Decomposing Call-by-Value and Call-by-Name*.
- Philip Wadler, *A Taste of Linear Logic*.
- Olin Shivers and David Fisher, *Multi-return function call*, 2004.

Each was checked in a source, not recalled.

- Curien and Herbelin, *The Duality of Computation*, ICFP 2000.
- Wadler, *Call-by-value is Dual to Call-by-name*, ICFP 2003.
- Downen and Ariola, [*A Tutorial on Computational Classical Logic and the Sequent Calculus*](https://pauldownen.com/publications/sequent-intro.pdf), JFP 2018.
- Binder, Tzschentke, Müller and Ostermann, [*Grokking the Sequent Calculus*](https://pl.cs.uni-tuebingen.de/publications/binder24grokking/), ICFP 2024.
- Filinski, *Declarative Continuations and Categorical Duality*, 1989.
- Griffin, *A Formulae-as-Types Notion of Control*, POPL 1990.
- Parigot, *λμ-Calculus: An Algorithmic Interpretation of Classical Natural Deduction*, 1992.
- Hagino, *Codatatypes in ML*, 1989.
- Abel, Pientka, Thibodeau and Setzer, [*Copatterns: Programming Infinite Structures by Observations*](https://www.cse.chalmers.se/~abela/popl13.pdf), POPL 2013.
- Zeilberger, *On the Unity of Duality*, 2008.
- Munch-Maccagnoni, *Focalization and Classical Realisability*, CSL 2009.
- Girard, *Linear Logic*, 1987.
- Danvy and Filinski, *Abstracting Control*, 1990.
- Downen and Ariola, [*Delimited Control and Computational Effects*](https://pauldownen.com/publications/delimited-control-effects.pdf), JFP 2014.
- Bruggeman, Waddell and Dybvig, [*Representing Control in the Presence of One-Shot Continuations*](https://doi.org/10.1145/231379.231395), PLDI 1996.
