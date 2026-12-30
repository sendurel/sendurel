# Related work

No existing language combines all of this. The closest are listed below with the idea each contributes.

**Starting point**

- Paul Downen, [Above the Cut: Sequent Calculus as a High-Level Programming Language](https://pauldownen.com/publications/above-cut.pdf), [POPL 2027](https://popl27.sigplan.org/track/POPL-2027-popl-research-papers). Defines Coo, a source language over a polarized sequent-calculus core, with unified pattern and copattern matching. It lacks generics and delimited control, and its implementation is a reference interpreter.
- The paper's own section on future work lists what Coo leaves out: parametric polymorphism first, then delimited control, join points compiled to jumps, closures made before run time, and machine code. Checked on 14 December 2026.
- [Coo](https://github.com/pdownen/coo) is on GitHub, an interpreter in Haskell. Its example `handling.coo` divides with two continuations, an error path and a main path. That is a named exit without the name and without a type.

Each row of the table was read from the source that its name links to, or from the notes and papers below.

**Languages**

| Language | Idea shared with this design |
| --- | --- |
| [Koka](https://koka-lang.github.io/koka/doc/book.html) | Effect types and handlers as the organizing idea; Perceus, reference counting with reuse and no garbage collector |
| [Effekt](https://se.informatik.uni-tuebingen.de/publications/brachthaeuser20effekt.pdf) | Effects as capabilities and functions that are second-class, so effect-generic code needs no effect variables |
| [OCaml 5](https://ocaml.org/manual/effects.html) | One-shot effect handlers: a continuation is resumed once, and a second resume is an error at run time |
| [Flix](https://flix.dev/) | User-defined effects and handlers, with Datalog constraints as first-class values |
| [Verse](https://verselang.github.io/book/08_failure) | Functional logic programming; a branch is taken when an expression succeeds, so failure drives control flow |
| [Rust](https://doc.rust-lang.org/book/) | Ownership; recoverable errors as values of `Result` |
| [Swift](https://github.com/apple/swift-evolution/blob/main/proposals/0413-typed-throws.md) | Typed errors, `throws(E)`; an error comes back in a register, and the caller checks it after the call |
| [Zig](https://ziglang.org/learn/overview/) | Error return traces, made without unwinding the stack; a function that allocates takes an allocator as a parameter |
| Lean 4 | Reference counting with reuse of memory; local mutation, early return and loops compiled to pure code |
| [Midori](https://joeduffyblog.com/2016/02/07/the-error-model/) | Recoverable errors, which stand in the signature, apart from bugs, which tear down the process |
| Rattle | One default instance with named ones beside it; generic code compiled once; a compiler that works on demand |
| Futhark | Unique arrays changed in place in a pure language; parallel sums over an associative operator |
| Duo | A research language built directly on the sequent calculus: data and codata, producers and consumers, with algebraic subtyping for inference |
| Wybe | Everything a unit reads or produces appears in its checked interface; state passed implicitly without globals; in-out arguments |

The register of a Swift error is described in [Swift Error Handling Implementation](https://mikeash.com/pyblog/friday-qa-2017-08-25-swift-error-handling-implementation.html), written for Swift 4.

## Notes on kept functions and the rest variable

Checked on 10 December 2026, when `keep` types and the rest variable were decided.

- **Effekt** makes functions second-class and turns one into a value by boxing it. The type of the box says what it closes over, and a generic function names its parameters there, as in `A => C at {f, g}`. `keep` is the same step here. The difference is that a `keep` type lists exits and effects, and a variable stands for the unknown part.
- **Koka** gives a function an effect row with an open tail, as in `<exn|e>`. An exception is one effect in the row, so one variable covers everything. Here exits and effects are written apart, so the position of the rest variable says which part it means.
- **Swift** passes only the error side through, with an ordinary type parameter: `throws(E)` on both the parameter and the function.
- A count from the Koka repository, reported in the paper on modal effect types: of 520 effectful functions, 86 use more than one effect variable. One variable is the common case.

## Notes on tail calls

Checked on 10 December 2026. Rust reserves `become` for an explicit tail call, and the feature is still unstable there. Clang has the `musttail` attribute for the same purpose. Both mark the call and reject it when it cannot be a jump, which is the form taken here.

## Notes from Wybe and Duo

**Wybe** ([Schachte, 2026](https://www.mdpi.com/2674-113x/5/2/14)) is a research language from the University of Melbourne. Its goals overlap with this design more than any other language in the table.

- **Interface integrity.** Everything a unit reads or produces, including globals, I/O and state, must match the interface the compiler checks. Effects and exits in signatures follow the same principle.
- **Declared in public, inferred in private.** Public procedures state their types and the rest is inferred. This design has the same rule.
- **Resources.** Wybe passes state implicitly, without globals, through what it calls resources. They are this design's providers under another name. The keyword clashes: Wybe's `use` means "needs", while `use` here means "owns and closes".
- **Irrelevance insensitivity.** Client code should not depend on choices such as whether a value is stored or computed. The parentheses rule for pure dot calls follows it. It is a useful test for any new feature.
- **A warning about in-place reuse.** Wybe updates memory in place when its analysis proves that safe. Its own benchmarks show both outcomes: a naive list reverse becomes fast, and a fixed-size array is copied on every assignment. In this design, in-place reuse is a rule decided by an exact reference count at run time, not by an analysis, and `@inplace` lets the compiler prove it for a chosen variable.
- **Taken from it:** in-out arguments, described under State and borrowing.
- **Prompted by it:** Wybe functions can run backwards, which is how its patterns work. This design could not match `opaque data` outside its module. Record patterns over functions and view patterns now close that gap, described under Patterns over opaque types.

**Duo** ([documentation](https://duo-lang.github.io/documentation/print.html)) comes from the University of Tübingen and is the nearest relative in foundations.

- **The calculus is exposed.** Producers, consumers, commands, the cut and the mu binders are all surface syntax. This design hides them, so Duo shows what the unhidden version reads like.
- **Algebraic subtyping.** Inference uses union and intersection types solved by bi-unification. Exit sets and effect sets are ordered the same way, where fewer is a subtype of more, so this is the leading candidate for inferring them.
- **Structural refinement.** A type can be narrowed to some of its constructors. Applied to exits, a function could be inferred to raise only `Timeout` out of all of `DbError`, with no new type declared.
- **Evaluation order per type.** Duo sets it in the kind of each type. This design is strict, with `{ }` and `lazy` for delay.
- Duo is at version 0.1 with minimal I/O. It is a research vehicle.

**Dua** is an unrelated object-oriented language built on LLVM. It is noted only because the name is taken.

**Papers and books**

- Augustsson and others, [*The Verse Calculus: A Core Calculus for Deterministic Functional Logic Programming*](https://doi.org/10.1145/3607845) (ICFP 2023). The calculus under Verse.
- Levy, *Call-by-Push-Value: Decomposing Call-by-Value and Call-by-Name*. The value and computation split behind polarity.
- Wadler, *A Taste of Linear Logic*. Resources used exactly once.
- Shivers and Fisher, *Multi-return Function Calls* (2004). Several return points per call.
- Downen, Maurer, Ariola and Peyton Jones, *Sequent Calculus as a Compiler Intermediate Language* (2016), and Maurer et al., *Compiling without Continuations* (2017). Join points in GHC.
- Reinking, Xie, de Moura and Leijen, *Perceus* (2021). Reference counting with in-place reuse.
- Ullrich and de Moura, [*Counting Immutable Beans: Reference Counting Optimized for Purely Functional Programming*](https://arxiv.org/abs/1908.05647) (IFL 2019). Built in Lean 4. An exact count allows updates in place; `reset` and `reuse` take the memory of a value that is not shared; borrowed references skip the counting. The same idea as the memory model here.
- Ullrich and de Moura, [*'do' Unchained: Embracing Local Imperativity in a Purely Functional Language*](https://icfp22.sigplan.org/details/icfp-2022-papers/20/-do-Unchained-Embracing-Local-Imperativity-in-a-Purely-Functional-Language) (ICFP 2022, a functional pearl). Local mutation, early return and iteration, each translated to pure code. It is what a `var`, a `return` in a loop and a `for` are here.
- Abadi and Cardelli, *A Theory of Objects* (1996). Objects as a primitive calculus.
- Duffy, *The Error Model* (2016). The Midori approach to errors and bugs.

## Notes from Rattle

[Rattle](https://github.com/anthropics/rattle) is a research preview from Anthropic: a Rust-like language whose functions carry contracts, proved in a proof assistant down to the executable. Read from its repository on 19 December 2026.

- **It differs in aim.** Rattle proves programs. Sendurel keeps proofs out, and reports overflow and a wrong index as a bug at run time.
- **Its first open question is an effect system.** It states IO, panics and termination with a mark each, and asks whether effects in the surface language could unify them. The `needs` clause and named exits do.
- **Named impls.** One default impl stands next to the type or the trait, and any crate may add impls with a name. The name is part of a type that depends on it, as in `Set<Reversed<ByX>>`, so two orders of one type cannot be mixed. It is an answer to wrapping a library type that lacks a given. Named givens come from it.
- **Generic code is compiled once,** as here, and a copy for a type is an optimization. It follows Swift.
- **Its compiler works on demand,** with early cutoff and a result kept until what it read changes.
- **It tests its back end against its interpreter** with generated programs, and says in one page what a checked build promises and what it trusts.

## Notes from Futhark

[Futhark](https://futhark-lang.org/) is a purely functional language from the University of Copenhagen for fast work on arrays, mostly on graphics cards. Read from its site on 25 December 2026.

- **It is parallel by meaning.** `map`, `reduce` and `scan` may run in parallel, and the compiler picks how much to use. Here a program asks for it with `par`.
- **`reduce` needs an associative operator,** which it cannot check. The laws of `Monoid` try it on generated values.
- **Holes.** `???` stands for unwritten code, and the checker warns at each with its type.
- **It joins chains of `map` into one loop,** and moves checks out of loops.
- **It checks its intermediate code after every pass,** always.

## Notes from the literature survey

Checked on 14 December 2026, in a survey of Downen's publications, of Coo, and of the papers of POPL '26 and POPL 2027.

Every work below was seen in a source opened that day. The line after it says what it shares with this design. It decides nothing.

**The sequent calculus as a language and as a compiler's form**

- Curien and Herbelin, *The Duality of Computation* (ICFP 2000). The calculus of producers, consumers and cuts that Dual Core and the sequent form descend from.
- Schuster, Müller, Ostermann and Brachthäuser, [*Compiling Classical Sequent Calculus to Stock Hardware: The Duality of Compilation*](https://se.cs.uni-tuebingen.de/publications/schuster25compiling/) (OOPSLA 2025). AxCut, a typed sequent-calculus form translated directly to machine code. *Above the Cut* names it as Dual Core's way to native code. The nearest relative of the native code page.
- Binder, Tzschentke, Müller and Ostermann, [*Grokking the Sequent Calculus*](https://pl.cs.uni-tuebingen.de/publications/binder24grokking/) (ICFP 2024). An introduction to the calculus as an intermediate form, for compiler writers.
- Ohori, *The Logical Abstract Machine* (1999) and *A Proof Theory for Machine Code* (2007). Machine code read as sequent proofs.
- Downen, Ariola, Peyton Jones and Eisenberg, [*Kinds Are Calling Conventions*](https://pauldownen.com/publications/kacc.pdf) (ICFP 2020), and Downen, [*Call-By-Unboxed-Value*](https://pauldownen.com/publications/cbuv.pdf) (ICFP 2024). Arity, representation and evaluation convention in the kind of a type. An exit list is a convention of the same sort.
- Sullivan, Downen and Ariola, [*Closure Conversion in Little Pieces*](https://pauldownen.com/publications/cbpvcc.pdf) (PPDP 2023). Only a suspended computation stored in a value needs a closure, which is the line between a borrowed function and a kept one.

**Data, codata and objects**

- Hagino, *Codatatypes in ML* (1989). Codata defined by its destructors.
- Abel, Pientka, Thibodeau and Setzer, [*Copatterns: Programming Infinite Structures by Observations*](https://www.cse.chalmers.se/~abela/popl13.pdf) (POPL 2013). The origin of copattern matching.
- Downen, Sullivan, Ariola and Peyton Jones, [*Codata in Action*](https://pauldownen.com/publications/esop2019.pdf) (ESOP 2019). Codata as the common ground of functional and object-oriented programming.
- [*CoScheme: Compositional Copatterns in Scheme*](https://pauldownen.com/publications/coscheme.pdf) (TFP 2025), from Downen's group. Copattern clauses that compose, with `self` bound late, so that inheritance is composition. Prior art for forwarding `self`.
- Ostermann, Binder, Skupin, Süberkrüb and Downen, [*Introduction and Elimination, Left and Right*](https://doi.org/10.1145/3547637) (ICFP 2022). The design space between match-style and call-style constructs for data and codata.

**Delimited control**

- Downen and Ariola, [*A Systematic Approach to Delimited Control with Multiple Prompts*](https://pauldownen.com/publications/systematic-multiple-prompts.pdf) (ESOP 2012), [*Delimited Control and Computational Effects*](https://pauldownen.com/publications/delimited-control-effects.pdf) (JFP 2014) and [*Compositional Semantics for Composable Continuations*](https://pauldownen.com/publications/compositional-continuations.pdf) (ICFP 2014). A prompt as a continuation variable that is bound dynamically, with named prompts. A formal reading of an operation that asks the nearest provider.

**How handlers run**

- Bruggeman, Waddell and Dybvig, [*Representing Control in the Presence of One-Shot Continuations*](https://doi.org/10.1145/231379.231395) (PLDI 1996). A stack of segments, where a continuation used once is moved and one used again is copied. The decision that the stack is a list of segments has the same shape.
- Sivaramakrishnan, Dolan, White, Kelly, Jaffer and Madhavapeddy, *Retrofitting Effect Handlers onto OCaml* (PLDI 2021). The paper behind the OCaml 5 row above.
- Ma, Ge, Lee and Zhang, [*Lexical Effect Handlers, Directly*](https://cs.uwaterloo.ca/~yizhou/papers/lexa-oopsla2024.pdf) (OOPSLA 2024), and Ma, Ge, Jung and Zhang, *Zero-Overhead Lexical Effect Handlers* (OOPSLA 2025). Handlers compiled to stack switching. The first reports programs that go from quadratic to linear time, which is the cost the plan requires of a clause that passes an operation on.
- Xie, Brachthäuser, Hillerström, Schuster and Leijen, *Effect Handlers, Evidently* (ICFP 2020). An operation finds its handler through evidence that is passed along.
- Leijen, [*Algebraic Effect Handlers with Resources and Deep Finalization*](https://www.microsoft.com/en-us/research/publication/algebraic-effect-handlers-resources-deep-finalization) (2018). Cleanup that runs when a clause never resumes, and a cheap path for a clause that resumes once in tail position.
- Phipps-Costin, Rossberg, Guha, Leijen, Hillerström, Sivaramakrishnan, Pretnar and Lindley, [*Continuing WebAssembly with Effect Handlers*](https://arxiv.org/abs/2308.08347) (2023). Typed continuations in WebAssembly, a candidate for the hosted targets.

**Handlers, linearity and memory**

- Tang, Hillerström, Lindley and Morris, [*Soundly Handling Linearity*](https://arxiv.org/abs/2307.09383) (POPL 2024). Control-flow linearity: a continuation is used in accordance with the linear resources it holds. It is the question of the marker for a handler that resumes more than once.
- Mathiasen, Timany and Birkedal, [*Yarrow: Reconciling Effect Handlers and Region-Based Memory Management*](https://arxiv.org/abs/2607.15876) (POPL 2027). Handlers together with memory regions, with one-shot and multi-shot handlers.
- de Vilhena and Leroy, [*You Only Get One Shot: A Separation Logic for One-Shot Undelimited Continuations*](https://xavierleroy.org/publi/call1cc-logic.pdf) (POPL 2027). The one-shot limit keeps local reasoning.
- Liell-Cock and Staton, [*Cambria: Resource Abstraction for Parametrized Algebraic Effects and Handlers*](https://www.cs.ox.ac.uk/people/samuel.staton/papers/popl2027-cambria.pdf) (POPL 2027). Effects whose operations hand out abstract resources.
- Tofte and Talpin, *Region-Based Memory Management* (1997). The origin of regions, for the arena of the memory model.

**Value semantics, second-class values and modes**

- Racordon, Shabalin, Zheng, Abrahams and Saeta, [*Implementation Strategies for Mutable Value Semantics*](https://research.google/pubs/mutable-value-semantics/) (Journal of Object Technology, 2022). Values that are never shared and are changed in place part by part, with references only at function boundaries. It describes value semantics by default, in-out arguments and second-class borrows together.
- Osvald, Essertel, Wu, González Alayón and Rompf, [*Gentrification Gone too Far? Affordable 2nd-Class Values for Fun and (Co-)Effect*](https://doi.org/10.1145/2983990.2984009) (OOPSLA 2016). Second-class values that live no longer than their stack frame. An exit, a borrow and a block are such values.
- Lorenzen, White, Dolan, Eisenberg and Lindley, *Oxidizing OCaml with Modal Memory Management* (ICFP 2024). Locality and uniqueness with no lifetime variables.

**Effect systems and inference**

- Plotkin and Pretnar, *Handlers of Algebraic Effects* (ESOP 2009). The origin of effect handlers.
- Brachthäuser, Schuster and Ostermann, *Effects as Capabilities: Effect Handlers and Lightweight Effect Polymorphism* (OOPSLA 2020). The paper behind the Effekt row above.
- Biernacki, Piróg, Polesiuk and Sieczkowski, *Abstracting Algebraic Effects* (POPL 2019), and Xie, Cong, Ikemori and Leijen, *First-Class Names for Effect Handlers* (OOPSLA 2022). Which handler answers an operation, when a function is handed a block that uses effects.
- Tang and Lindley, [*Rows and Capabilities as Modal Effects*](https://doi.org/10.1145/3776674) (POPL 2026). Effect systems based on rows and on capabilities in one framework. This design has a rest variable and second-class functions, one of each kind.
- Chau and Parreaux, [*The Simple Essence of Boolean-Algebraic Subtyping*](https://doi.org/10.1145/3776689) (POPL 2026), and Zullo, [*Let Generalization, Polymorphic Recursion, and Variable Minimization in Boolean-Kinded Type Systems*](https://doi.org/10.1145/3776644) (POPL 2026). Two current lines of inference for sets in types, beside the plain sets the static rules propose.

**Compile-time code**

- Lee, Xie, Kiselyov and Yallop, [*Handling Scope Checks: A Comparative Framework for Dynamic Scope Extrusion Checks*](https://doi.org/10.1145/3776681) (POPL 2026). Generated code that leaves the scope of its variables when handlers and metaprogramming meet. It bears on quoted code.
