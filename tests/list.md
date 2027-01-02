# Test programs

The programs of the test suite, one row for each. `python3 tests/list.py` writes this page from the first line of each program, so edit that line and not this page. [The rules for a test file](README.md) are a page of their own.

A name that ends in `/` is a folder with its own manifest, because the program needs several modules.

## The language

One folder for each topic. `samples/` has one or more files for each part of the language, each wider than one topic, and `diff/` generated expressions.

### `assembly`

| Id | File | What it shows |
| --- | --- | --- |
| T-3200 | `blocks.sndl` | Blocks of assembly with operands in a function, on both processors |
| T-1902 | `cpu_features.sndl` | A function that needs a feature of the processor, and what the program knows after it asked |
| T-1900 | `whole_function.sndl` | Functions written in assembly, on both processors |

### `calls`

| Id | File | What it shows |
| --- | --- | --- |
| T-060 | `block_return.sndl` | Return and exit in a block leave the enclosing function |
| T-3456 | `block_return_measure.sndl` | Return in the block of a library function leaves the function |
| T-059 | `blocks.sndl` | Blocks in braces, with and without parameters |
| T-061 | `builder.sndl` | A small document builder written as an effect with scoped words |
| T-300 | `call_forms.sndl` | A rest parameter, a spread, defaults and statement functions |
| T-054 | `call_lookup.sndl` | X.f(a) and f(x, a) reach the same function, found through the type |
| T-1240 | `call_type_arguments.sndl` | Written type arguments, a rest of a type variable, and a spread where the item type chooses the function |
| T-265 | `default_at_call.sndl` | A default argument evaluated at the call: an optional comparer and an optional locale |
| T-1241 | `default_scope.sndl` | A local `less` does not change the default of `sort` |
| T-053 | `dot_chains.sndl` | A chain of dot calls over a list |
| T-058 | `function_values.sndl` | Functions as values, and the .field shorthand |
| T-2109 | `lent_empty_list.sndl` | `&[]` where a lent list is asked for |
| T-055 | `name_per_type.sndl` | One name defined for two types, and a call on each |
| T-353 | `named_first.sndl` | A call whose first argument is named, in order, out of order and with a default |
| T-1126 | `statement_exit_value.sndl` | The value of an exit of a statement function, bound by `on` |
| T-057 | `statement_functions.sndl` | A function called as a statement, without parentheses |

### `comptime`

| Id | File | What it shows |
| --- | --- | --- |
| T-359 | `annotation_type.sndl` | An annotation names the record type of its note with `as` |
| T-120 | `annotations.sndl` | An annotation declared, attached and read back |
| T-117 | `call_site.sndl` | CallSite() reports the line of its caller |
| T-115 | `comptime_block.sndl` | A table computed in a comptime block |
| T-119 | `derive.sndl` | Eq and Show derived for a record |
| T-898 | `derive_beside_import.sndl` | `derives` beside an import of a function named as an operation |
| T-315 | `derive_copies.sndl` | A derive worked out for a record and a union |
| T-316 | `derive_notes.sndl` | Annotations read by a derive and by a comptime block |
| T-962 | `derive_own_names.sndl` | The code a derive makes and the names of the type's module |
| T-1242 | `derive_shapes.sndl` | Numbers of cases, and when a type of one case is a record |
| T-116 | `embed.sndl` | A file embedded as text |
| T-681 | `embed_in_function.sndl` | `embed` and `embedHash` in the body of a function run in the compiler |
| T-121 | `generator_code.sndl` | A generator that adds a function to a module |
| T-312 | `laws_and_places.sndl` | A law inside an interface, and an annotation with its places |
| T-463 | `lazy_table.sndl` | A `lazy` value and a wide record made in a comptime block |
| T-1243 | `name_of.sndl` | NameOf and callSite |
| T-1129 | `names_as_text.sndl` | The name of a function, and the place of a call in a test |
| T-624 | `pack_calls.sndl` | A pack of types over functions of any number of parameters, with exits and effects |
| T-1244 | `package_position.sndl` | What `package` tells about a function and a test |
| T-3510 | `quoted_code.sndl` | Quoted code: a parameter of the type `Code<F>` takes a lambda with its source, and the function still runs |
| T-3521 | `quoted_package.sndl` | `package.quoted(passedTo: f)` lists the quoted code that a package gives to a function, at compile time, so that one test reads every piece |
| T-122 | `quoted_rules.sndl` | A rule that rewrites a quoted expression |
| T-480 | `refinement_constants.sndl` | Computed constants of a refinement, checked when compiling |
| T-460 | `shape_block.sndl` | `shape<T>` in a comptime block, on its own and in a table |
| T-1130 | `shape_hidden.sndl` | The shape of a primitive and of codata is `Hidden` |
| T-930 | `shared_parts.sndl` | A `comptime` value whose parts are shared is written once |
| T-314 | `type_pack.sndl` | A pack of types passed on, and a function from a comptime block |
| T-1901 | `when_default.sndl` | The declaration with no `@when` is the default |
| T-118 | `when_host.sndl` | @when picks one of two functions for the host |

### `concurrency`

| Id | File | What it shows |
| --- | --- | --- |
| T-664 | `called_block.sndl` | An exit in a block that is called where it stands, also as a branch of `par`, and the kind of a deadlock |
| T-088 | `cancel_cleanup.sndl` | A canceled task still runs its use cleanup |
| T-267 | `channel_close.sndl` | A channel closed by its producer, walked with `for`, and `tryReceive` |
| T-1608 | `channel_resource.sndl` | A channel that a scope makes carries resources: each is closed once, by its receiver, or by the scope when it is left |
| T-1607 | `channel_unique.sndl` | A channel carries unique values: each goes to one task, and `select` moves an item only in the arm that wins |
| T-087 | `channels.sndl` | A producer and a consumer over a channel |
| T-1245 | `close_while_waiting.sndl` | A channel that closes while a task waits on it |
| T-1246 | `end_of_branches.sndl` | How `par`, `race` and a cancel end |
| T-1600 | `hand_over.sndl` | A value before the block of `spawn`, `start` or `background` is handed over: the task owns it, and a resource is closed once |
| T-864 | `one_state_one_branch.sndl` | Two objects in two branches, by element, by function and by parameter, and the halves of `split` |
| T-083 | `par_bindings.sndl` | Par with two bindings |
| T-084 | `par_exit.sndl` | One branch of par takes an exit and the other is canceled |
| T-085 | `race.sndl` | Race keeps the first result and cancels the rest |
| T-091 | `same_seed.sndl` | The same seed gives the same interleaving, twice |
| T-086 | `scope_spawn.sndl` | A scope waits for every task it spawned |
| T-385 | `select.sndl` | `select` does exactly one of several channel operations |
| T-089 | `shield.sndl` | A shield block finishes although its task is canceled |
| T-1432 | `start.sndl` | `start` gives a task as a resource, which `use` stops in order |
| T-3506 | `state_in_place.sndl` | State that threads share is changed in place by its one holder, and what leaves the lock stays as it was |
| T-090 | `timeout.sndl` | Timeout leaves by late |
| T-824 | `var_and_tasks.sndl` | The ways in which a `var`, and an object that keeps state, may be used beside other tasks |
| T-268 | `virtual_time.sndl` | `sleep` and `timeout` under the deterministic scheduler, with its clock |

### `control`

| Id | File | What it shows |
| --- | --- | --- |
| T-470 | `alternatives_bind.sndl` | Alternatives of one pattern that bind the same names |
| T-3459 | `alternatives_types.sndl` | Alternatives of a match that bind one name at different types |
| T-261 | `as_pattern.sndl` | A pattern that binds a whole value and its parts with `as` |
| T-811 | `bare_return_clause.sndl` | A clause on the line after `on a => return`, with no value |
| T-049 | `break_continue.sndl` | Break and continue in nested loops |
| T-1410 | `bug_trace.sndl` | The trace of a `Bug`: a `Site` for each open call, the innermost first |
| T-621 | `case_fields.sndl` | Fields of a case named in a pattern, in any order |
| T-052 | `collecting.sndl` | ToList, toMap and toSet blocks |
| T-765 | `counting_loops.sndl` | A range written in its loop, at the ends of its type |
| T-047 | `for_forms.sndl` | For over a list, a range, map pairs and a generator |
| T-1739 | `held_place_free.sndl` | A place that a borrow with a name held is free where no way leads to a use of the borrow |
| T-045 | `if_expression.sndl` | If used as a value |
| T-051 | `indexed_by_reverse.sndl` | Indexed, by and reverse, and why their order matters |
| T-1357 | `jump_after_caught_bug.sndl` | A jump that a bug in a cleanup stopped is forgotten once the bug is caught |
| T-1355 | `jumps_through_calls.sndl` | A jump out of a block given to the function around it leaves the call that the block stands in |
| T-1349 | `jumps_through_loops.sndl` | A jump out of a block leaves its own loop or function, whatever is around the call |
| T-1017 | `let_orelse_line.sndl` | An orelse on its own line after the value of a let pattern is the let's |
| T-699 | `list_ends_cover.sndl` | A match on the ends of a list covers every list when its arms take every length |
| T-687 | `list_pattern_ends.sndl` | The rest of a list pattern may stand at any place: the items after it are matched from the end |
| T-673 | `list_pattern_range.sndl` | A range in a list pattern is the pattern of one item, beside the rest `..` |
| T-671 | `local_exit_values.sndl` | The value of an exit handled in the same function has its type in the `on` clause: from a loop, an `if`, a lambda and a local function |
| T-050 | `local_exits.sndl` | A local exit handled by on after the block |
| T-303 | `loop_forms.sndl` | Steps, direction, break, continue and local exits |
| T-1370 | `match_many_numbers.sndl` | A match over many numbers takes the arm of its number: numbers in a row, with holes, far apart, below 0, at both ends of Int, characters, and small and unsigned types |
| T-046 | `match_patterns.sndl` | Literals, cases, records, tuples, lists and guards in one match |
| T-282 | `orelse_block.sndl` | An `orelse` that ends its line takes the lines below as its block |
| T-298 | `pattern_forms.sndl` | Every row of the pattern table, and how they nest |
| T-1420 | `walk_order.sndl` | What a chain of walks prints, and which exit or variable it leaves, is as if each step ran alone, one after the other |
| T-048 | `while_is.sndl` | While and while ... is |

### `data`

| Id | File | What it shows |
| --- | --- | --- |
| T-1015 | `array_items_no_var.sndl` | An item of an array is assigned with no var: a let, a lent array, one in a record |
| T-661 | `assign_order.sndl` | The right side of an assignment runs first, then the indexes of the place, each once |
| T-978 | `codec_defaults.sndl` | A derived `decode` gives a missing field its default |
| T-500 | `codec_layout.sndl` | What a derived Codec writes for fields with no names, map keys and `@strict` |
| T-580 | `codec_tag.sndl` | What a derived Codec writes and reads with `@tag`, `@alias` and `@flatten` |
| T-249 | `element_update.sndl` | One element changed with `with [i: v]` and with `xs[i] = v`, on a list and a map |
| T-274 | `index_places.sndl` | A place that holds index steps, in an assignment and in an in-out argument |
| T-907 | `inout_library_item.sndl` | An item of a library type as an in-out argument `f(!m[k])` for a type with givens of `Index` and `IndexStore`: the item is read, passed, and stored back, also when the call ends in a bug |
| T-3480 | `items_by_every_borrow.sndl` | An item of an array or a list is the same value however it is read Every kind of item that is a few numbers, such as a record, a vector or an option of one, is read and stored through every kind of borrow |
| T-3505 | `join_waits_for_call.sndl` | A chain of `+` onto a variable, with calls in the chain The value is the one that the variable had at the start of the chain, and a call that ends in a bug or an exit leaves the variable as it was |
| T-106 | `json_codec.sndl` | A record encoded to JSON and decoded again |
| T-1247 | `key_path_through.sndl` | A key path through a list and a map, printed and joined |
| T-3454 | `key_path_tuple.sndl` | A key path and a dot function over the items of a tuple |
| T-105 | `key_paths.sndl` | A key path read, written and composed |
| T-960 | `larger_of_pairs.sndl` | `larger` and `smaller` of a value of two words give both its words |
| T-3504 | `list_grows_at_front.sndl` | A list that grows at its front, at both ends, or after items were taken off it Each step is compared with the list written out. A version that is kept does not change, and a long loop at the front ends soon |
| T-3443 | `long_record.sndl` | A record made from more than a thousand values |
| T-250 | `map_lookup.sndl` | `m[k]` against `m.get(k)`, and the bug on a key that is not there |
| T-945 | `map_place_pair_key.sndl` | An item of a map whose key is held as two words is changed in place |
| T-631 | `map_places.sndl` | An entry of a map as an in-out argument: a text, a list, a record and a field of it; another holder of the map keeps its values |
| T-603 | `nested_pairs.sndl` | A generic record of two parts, one of them of two parts itself, in a tuple that a generic function gives, and `with` on such a record |
| T-628 | `one_field_records.sndl` | A generic record of one field, used by generic code with a number, a text, a pair and a list in it; nested, in a list, a map, a case, a closure, a generator and a task |
| T-941 | `place_key_made_in_call.sndl` | A key made in the call that changes the item lives until the call read it |
| T-3490 | `records_of_one_field_as_items.sndl` | A record of one field, and a tuple with a vector, keep their values in a list, an array and a map Each kind of item is stored by its index, with `with`, by `swapAt`, by a sort and by a map, in code that knows the type and in generic code |
| T-942 | `set_has_by_order.sndl` | `has` of a set asks its `Ord`, never `Eq` |
| T-3442 | `small_records_in_arrays.sndl` | An array of small records of numbers gives the same values as one of boxes: items, fields, slices, and an item lent to generic code |
| T-2002 | `small_records_in_line.sndl` | A list of small records of numbers is the same value, whether it holds their words in line or their boxes |
| T-2001 | `small_records_in_lists.sndl` | A pair or a small record read from a list, a field or a parameter, and handed on, keeps its value: no other place changes with it |
| T-2006 | `small_records_in_records.sndl` | A small record of numbers in a field is the same value, whether its words lie in the larger record or in a box |
| T-3464 | `template_typed.sndl` | A template whose function names the type of its values, a generic one, a number written out, and the plain template beside them |
| T-474 | `template_values.sndl` | The values of a template, a tag with an exit, and a triple-quoted one |
| T-104 | `templates.sndl` | A string template passed to a function that sees its parts |
| T-301 | `update_rules.sndl` | One rule for the parts of a with, places and the update forms |
| T-3429 | `wide_objects.sndl` | A record, a tuple, a closure and an object that hold more values than one word of marks has bits for |
| T-101 | `with_flat.sndl` | A with update of one field |
| T-103 | `with_map.sndl` | A with update of a map entry |
| T-102 | `with_nested.sndl` | A with update three levels down |
| T-253 | `with_update_binding.sndl` | A `with` update inside a comparison, and an update wrapped onto a second line |

### `diff`

| Id | File | What it shows |
| --- | --- | --- |
| T-308 | `exprs_1.sndl` | Integer expressions against the precedence table, written by a script, seed 1 |
| T-309 | `exprs_2.sndl` | Integer expressions against the precedence table, written by a script, seed 2 |

### `effects`

| Id | File | What it shows |
| --- | --- | --- |
| T-1423 | `alias_in_with.sndl` | An alias of an effect names it in `with` |
| T-1248 | `answering_calls.sndl` | A provider made by `answering` forwards exits and blocks, takes exits, and its calls compare, hash and show |
| T-3000 | `become_in_clause.sndl` | `become` in a clause of a `handle`: the clause, the `handle` and the function around it end, and the call takes their place |
| T-970 | `block_scope.sndl` | A block given to an operation runs with the handlers of its writer, and a function an object keeps with those of the place where the object is made |
| T-356 | `bug_in_operation.sndl` | A bug raised inside an operation of a provider is caught by `expectBug` around the call |
| T-720 | `call_arms.sndl` | A call as data in the arms of a match: with a guard, a name for the whole, a further alternative and `::`; and an exit list that ends in `..` before `needs` |
| T-289 | `call_as_data.sndl` | `.load(42)` is the data form of an operation, also after an operator |
| T-3010 | `call_clause.sndl` | The clause `call(c: Call<E>)` of a `handle` takes each operation of an effect that has no clause of its own, and `c.pass()` makes the call again around the `handle` |
| T-3018 | `call_set.sndl` | The clause `call(c: Call<..R>)` of a `handle` takes each call of each effect of a rest, with the given `Effect<..R>`: `c.text`, `c.pass()`, a rest passed on, a named effect beside the rest, a default provider, a kept call, an answer of another effect or of another rest |
| T-731 | `clause_bug_paths.sndl` | A bug of a clause leaves by the handler from wherever it is raised: catchers of the block are passed, catchers of the clause are not |
| T-884 | `clause_cleanup_after_rest.sndl` | A `defer` or a `use` of a clause that ends with `resume` runs when the rest of the block is over |
| T-630 | `clause_leaves.sndl` | A clause of a `handle` that may leave by an exit, a `return` or the exit of a call before the `resume` it ends with |
| T-688 | `clause_past_inner_yield.sndl` | A clause of `handle` takes its type from the operations that reach it, not from one that is answered inside the block |
| T-967 | `clause_scope.sndl` | A clause of an object runs in the scope where the object is made |
| T-810 | `clause_to_outer_on.sndl` | An exit, a `return` or a `break` out of a clause of a `handle`, of `done` or of its `on`, to an `on`, an `orelse` or a loop around it in the same function |
| T-445 | `clause_ways_out.sndl` | An exit or a bug of a clause leaves by the handle, once the cleanups of the block have run |
| T-444 | `cleanup_served.sndl` | Operations in the cleanups of a block its clause left: served, not served, and the bug caught inside the block |
| T-3460 | `debug_print.sndl` | DebugPrint gives its value back, needs no effect, and on a line of its own runs in a debug build only, with its argument |
| T-3488 | `default_provider_clauses.sndl` | A default provider written as clauses |
| T-650 | `dropped_cleanup.sndl` | The cleanups of a dropped continuation perform operations: the handlers around the code that drops it take them |
| T-270 | `effect_operations.sndl` | An effect declared in the file, its operations called bare and in the full form |
| T-2111 | `effect_with_rest.sndl` | An effect with a rest variable is installed |
| T-669 | `exit_around_resume.sndl` | An exit of the handled block is an exit of the `resume` call: an `on` or an `orelse` around it takes it |
| T-606 | `exit_past_clause.sndl` | An exit that leaves a handled block runs the cleanups of the clauses that wait in `resume` |
| T-614 | `exit_past_provider.sndl` | An exit that a call passes on leaves a `with`, whose provider is no longer in force and is freed |
| T-678 | `exit_past_resume.sndl` | A handled block that leaves after a resume passes the clause, whose cleanups run first |
| T-070 | `fixed_clock.sndl` | A function that needs Clock, run under a fixed clock |
| T-1127 | `for_drops_value.sndl` | A `for` over a `@discardable` generator with no written `needs` |
| T-3458 | `for_lent_item_resized.sndl` | A for whose body resizes a list while its generator has an item in-out |
| T-067 | `generator.sndl` | A function that yields, walked by for |
| T-068 | `generator_break.sndl` | Leaving the loop early still runs the cleanup of the generator |
| T-442 | `generator_bug.sndl` | A bug in a loop over a generator runs the generator's cleanups |
| T-966 | `generator_local.sndl` | A `for` over a local function that yields |
| T-607 | `generator_raises.sndl` | A bug raised in a generator passes the loop over it, which holds values of its own |
| T-281 | `handle_on.sndl` | `handle` holds `on` clauses for the exits of its block |
| T-1249 | `handle_two_effects.sndl` | One `handle` answers two effects, and an operation with an exit: where it goes from a provider and from a handler |
| T-066 | `handler_done.sndl` | A done clause that changes the final result |
| T-1250 | `handler_exits.sndl` | An exit of a clause passes the `on` of its own handler, and an exit of a generator leaves at the `for` |
| T-304 | `handler_forms.sndl` | The clauses of a handle, and what resume gives |
| T-1251 | `kept_exit.sndl` | The exit that a kept continuation can take leaves by `resume` |
| T-652 | `last_first_cleanup.sndl` | What holds several saved continuations drops them the last first: a list, a map, a tuple, a record, a closure, and lists inside each other |
| T-651 | `last_use_cleanup.sndl` | A saved continuation is dropped at its last use: its cleanups run before the next line, in a branch, a loop, a list and a closure |
| T-689 | `leave_handle.sndl` | `break`, `continue` and `return` straight out of the block of a `handle` |
| T-604 | `left_handlers.sndl` | What a handler holds when an outer handler, a bug or a loop leaves it |
| T-443 | `mock_values.sndl` | A mock and a spy of operations with exits, pairs, floats and objects; the text of a call; an effect with a type parameter; a generic operation |
| T-677 | `multishot_same_name.sndl` | Of two effects with an operation of one name, a clause answers the one the block uses |
| T-1354 | `need_fills_type.sndl` | A function value whose type says a need fills the type variable of the need of a parameter |
| T-3031 | `needs_in_type.sndl` | The effects of a type argument are written as at the end of a signature: `Resume<Int, Int \| odd: Int needs Ask>` |
| T-1252 | `needs_of_givens_only.sndl` | A private function that lists a given has its effects worked out |
| T-3441 | `object_scope.sndl` | An object keeps the provider that a type variable stands for, whatever its clause does |
| T-694 | `on_takes_all.sndl` | An `on` clause whose pattern takes every value apart takes the exit out of the function, also in the compiled form |
| T-3006 | `once_function_before.sndl` | A function whose type is marked `unique`, called before a `@multishot` operation and not used after it: the rest of the block may run more than once |
| T-1122 | `one_name_two_operations.sndl` | Two operations of one name, told apart by the first argument |
| T-472 | `op_defaults.sndl` | Defaults of the parameters of an operation |
| T-313 | `operation_defaults.sndl` | A default of an argument of an operation |
| T-636 | `operation_needs.sndl` | A clause of a provider and of a handler uses a need of its operation. The given of a list is made for the call, and freed once |
| T-1253 | `own_construct.sndl` | A `retry` written in the program, and words that a handler gives a block |
| T-730 | `passed_on.sndl` | A clause, or a `for`, that only passes an operation on gives what no level would give |
| T-783 | `pinned_kept.sndl` | Pinned values that no kept continuation can take with it |
| T-062 | `provider_scope.sndl` | A provider installed for a scope, and an inner one that hides it |
| T-3033 | `provider_shared.sndl` | A provider with state is a plain value that is shared: it is installed twice, held by two names, and reached by two tasks |
| T-523 | `provider_value.sndl` | A call on a provider kept in a value needs no effect, also with a call in its arguments, and the name of an effect read as a value needs it |
| T-1335 | `pull_in_objects.sndl` | Objects that hold a pull, made and dropped inside each other |
| T-820 | `pulled_left.sndl` | A block that holds a generator given to `pull` and does not go on |
| T-3035 | `rest_joined.sndl` | A rest stands for what all the arguments that name it bring, held in a list, an `Option` or a record, and through an alias |
| T-326 | `resume_copy.sndl` | `k.copy()` gives a second continuation |
| T-608 | `resume_generic.sndl` | A block that waits inside a generic function, which holds values of its type, resumed more than once |
| T-325 | `resume_kept.sndl` | `resume` kept as a value and resumed later |
| T-1356 | `resume_last_in_branches.sndl` | A clause may end with `resume` in some branches of an `if` and a `match`, and without it in others |
| T-065 | `resume_many.sndl` | A handler that resumes once per choice and collects every result |
| T-064 | `resume_never.sndl` | A handler that stops the computation instead of resuming |
| T-063 | `resume_once.sndl` | A state handler that resumes once per operation |
| T-1254 | `resume_shares_cell.sndl` | Two copies of a continuation share a `Shared` cell |
| T-069 | `through_parameters.sndl` | Map called with a function that needs an effect |
| T-1128 | `type_from_rest.sndl` | A type variable found only in the rest of a continuation |
| T-3002 | `unnamed_drop_order.sndl` | The kept continuations of a list or a tuple with no name end the last one first |
| T-784 | `walk_leaks.sndl` | A bug or a cancel that walks out of a `supervise` or a resumed block leaves no object |
| T-252 | `with_block.sndl` | The block form of `with`, a second provider that hides the first, and where each ends |
| T-616 | `with_in_a_clause.sndl` | A clause that resumes keeps its own `with` after the `resume`, and gives it back at its end |
| T-615 | `with_in_a_loop.sndl` | A `with` in the body of a loop ends with its round, also when `continue` or `break` ends the round |
| T-2112 | `with_type_variable.sndl` | `with` installs a provider for a type variable |
| T-693 | `yield_answered.sndl` | What a `handle` or a `for` takes says nothing about the generator around it, and a clause knows the type a function yields without `needs` |
| T-672 | `yield_of_call.sndl` | `yield` of the result of a function whose effects are worked out keeps the element type |

### `functions`

| Id | File | What it shows |
| --- | --- | --- |
| T-043 | `assert_bug.sndl` | A failed assert in ordinary code is a bug that names its expression |
| T-358 | `assert_text.sndl` | The bug of a failed assert names the condition alone, whatever shares its line |
| T-3457 | `become_in_for_lent.sndl` | Become in a for whose body uses what its generator has in-out |
| T-257 | `become_states.sndl` | A state machine over three functions with `become`, run for a million steps |
| T-1342 | `block_after_default.sndl` | A block in braces is the last argument, also after a default |
| T-042 | `bug_supervise.sndl` | A bug stops a task and supervise reports it |
| T-1255 | `bugs_flat.sndl` | The bugs of two cleanups stand in one flat list, and `notImplemented` adds its text |
| T-1256 | `capture_forms.sndl` | A captured value of several exits in a field and a parameter, a bare `Done`, and a case in a `let` |
| T-910 | `capture_own_done.sndl` | `match capture` beside a type of its own with a case `Done` |
| T-041 | `capture_value.sndl` | Capture turns exits into a value, and .value turns them back |
| T-633 | `captured_equal.sndl` | Two captured values are equal when both have the same case and its value is equal: `Done`, an exit with a number, a text or a record, and an exit with no value |
| T-254 | `closure_borrow.sndl` | A lambda and a block that change a `var` around them and pass it on in-out |
| T-660 | `constructor_value.sndl` | A constructor is a function: it is passed, kept and called as one |
| T-600 | `copied_generic.sndl` | A small generic function that a function of plain types calls, with numbers of 4096 and more, texts and lists: what a loop, a variable and a list of the generic function hold is counted by its type, wherever its code ends up |
| T-883 | `default_fields_in_place.sndl` | A record whose fields have defaults is pushed into a field of a field |
| T-1425 | `exit_of_a_given_function.sndl` | A function that a call gives keeps its exits in a record, in a list and as the result of a lambda |
| T-996 | `exit_of_named_lambda.sndl` | An exit of a lambda whose type names it is the callee's, also in a block |
| T-302 | `exit_rules.sndl` | On and orelse at a call, clause by clause |
| T-1257 | `exit_sharing.sndl` | One exit name from two calls: one clause for both, and a clause of its own inside |
| T-976 | `exit_types.sndl` | The type of an exit's value, in a clause that takes it and in a clause of an object that gives it |
| T-602 | `exit_values.sndl` | The value of an exit, taken, thrown away, passed on, used twice and captured: an object, a number, a tuple of two parts and a type variable |
| T-034 | `exit_with_value.sndl` | A named exit that carries a value |
| T-035 | `exit_without_value.sndl` | A named exit with no value |
| T-972 | `exits_far_in.sndl` | An exit leaves through each call of a local function or a lambda whose exits nobody wrote |
| T-961 | `exits_of_core_name.sndl` | A function given by its name keeps its exits when core has one of that name |
| T-981 | `exits_of_lent_rests.sndl` | An exit that fills a rest `..R` leaves through lambdas, local functions, lazy values and defaults |
| T-1131 | `function_by_name.sndl` | A `let` that names a function with one fixed type |
| T-3499 | `function_type_argument.sndl` | A function type written with brackets, as `(Int, Int) -> Int`, is a type argument like any other: generic code counts the function it holds |
| T-1258 | `function_types.sndl` | One pair or two arguments, a kept function where a borrowed one is wanted, the exit after parentheses, a rest as a list |
| T-1361 | `generic_local_functions.sndl` | A local function with type variables, the givens it needs and what it yields or leaves by |
| T-351 | `generic_reader.sndl` | A generic function that takes a function with an exit, given a function of another package whose result is a record |
| T-977 | `held_exits.sndl` | A record that holds a function carries what the function can leave by, wherever the record goes |
| T-033 | `implicit_result.sndl` | The last expression as the result, and an early return |
| T-889 | `in_out_beside_handler.sndl` | A clause and the block of its `handle` share a list, when no call has it in-out while it performs the operation |
| T-886 | `in_out_cut_short.sndl` | A variable that is passed in-out keeps its value while the call works out a change: a bug, a clause that does not resume and other readers find it |
| T-880 | `in_out_function_values.sndl` | Function values with an in-out parameter: a lambda that writes it, a function, a list of them, and a call inside a lambda |
| T-893 | `in_out_generic.sndl` | A generic function takes a value of two words in-out |
| T-887 | `in_out_small_helper.sndl` | `x .= f(..)` on an in-out list with a small function: the list is changed in place where nothing can stop, and other holders keep their value |
| T-255 | `keep_function.sndl` | Kept functions in a table of routes, with an `alias` for the handler type |
| T-1343 | `lambda_gives_object.sndl` | The exits of an object's clauses are not those of the function |
| T-2100 | `lambda_over_pairs.sndl` | A lambda of two parameters where the call passes a pair |
| T-1259 | `lambda_rules.sndl` | `return` ends a lambda, a lambda may stand before the argument that fixes its type, and the order of the calls |
| T-256 | `lazy_rest.sndl` | A `lazy` value whose block has an exit and needs an effect |
| T-1741 | `lent_place_open_value.sndl` | A place that is lent a value takes one whose type is not known yet: a name in a lambda, the result of a generic call, an empty list |
| T-685 | `let_drop_on.sndl` | `let _ =` takes the value of a call and the values of its `on` clauses |
| T-040 | `let_orelse.sndl` | `let` with a pattern and `orelse` |
| T-3507 | `literal_first.sndl` | A number literal as the first argument takes the type of the second one, where functions of one name take two of one type |
| T-969 | `local_function_arguments.sndl` | A local function takes named arguments in any order, and defaults worked out at the call |
| T-320 | `local_functions.sndl` | The local functions of a block see each other in any order |
| T-995 | `local_rest_arguments.sndl` | A local function takes the arguments left over, as a function of a module does |
| T-421 | `long_chains.sndl` | Long chains and streams without end: a list of cells is built and dropped, a stream is read far, a value is yielded from deep calls |
| T-032 | `named_default_args.sndl` | Named arguments and defaults |
| T-985 | `named_values.sndl` | Functions given by their names to types that name what they do |
| T-283 | `not_implemented.sndl` | `notImplemented()` is a bug of the kind `NotImplemented` |
| T-039 | `on_clauses.sndl` | On clauses that substitute, return, and leave by another exit |
| T-982 | `operation_by_name.sndl` | An operation given by its name is a function that runs it |
| T-263 | `option_bridges.sndl` | `opt.get orelse`, `toOption { }`, and a `let` with an `on` before its `orelse` |
| T-038 | `orelse_default.sndl` | `orelse` gives a default for any named exit |
| T-1260 | `pack_with_rest.sndl` | A pack beside a rest keeps the exits and needs |
| T-037 | `propagation.sndl` | An exit that passes through two callers untouched |
| T-044 | `railway.sndl` | Four steps with exits, handled once at the end |
| T-1418 | `specialize.sndl` | A function marked `@specialize` gives what the function without the mark gives: over numbers and a type of the program, with a list changed in place, a call of itself, a function value, a default, an exit, a call from generic code and the function as a value |
| T-2000 | `specialize_const.sndl` | A function marked `@specialize` with a `const` parameter, and one that is given a given its caller was passed, give what the function without the mark gives |
| T-2003 | `specialize_givens.sndl` | A copy of a function marked `@specialize` uses copies of the generic givens that it asks for, and gives what the function without the mark gives |
| T-3431 | `specialize_marked_given.sndl` | `@specialize` on a given: a call with known types, also outside of a copy, gives the same as the given itself |
| T-2004 | `specialize_named.sndl` | A copy of a function marked `@specialize` has the givens of its call: a named given beside the default, for the item's type and for a type inside it, by an alias, through a call in the copy and from generic code, with the `Eq` that a named `Ord` brings |
| T-903 | `supervise_statement.sndl` | `supervise` as a statement, with a restart and with a last value |
| T-266 | `supervise_value.sndl` | `supervise` as a value, the `Bug` it hands over, `restart`, and cleanup before the clause |
| T-1261 | `supervise_ways_out.sndl` | The clause of `supervise` leaves by a `return` or an exit, and what a failed attempt wrote stays |
| T-420 | `tail_calls.sndl` | `become` on every kind of call it may stand on: the function itself, others with more and fewer arguments, a function value, a local function, a member of an object, an in-out parameter and a borrow lent on, exits |
| T-036 | `three_exits.sndl` | A function with three exits, each one taken |
| T-510 | `total.sndl` | Functions marked `@total`, which the compiler finds to end |
| T-1348 | `tuple_or_any.sndl` | A function for a tuple is found before one for any type |
| T-611 | `wide_closure.sndl` | A closure that holds more than 15 values gives each of them back |
| T-979 | `written_type_to_local.sndl` | A value of a written function type gives its exits to a local function |

### `library`

| Id | File | What it shows |
| --- | --- | --- |
| T-1280 | `additions.sndl` | What the library got late in 2026: big numbers, byte orders, files of the host, marks of tests |
| T-1281 | `bigint.sndl` | `BigInt` of `std/numerics`: arithmetic, floored division and text |
| T-273 | `console_lines.sndl` | `print`, `printError` and `readLine` against a recording `Console` |
| T-1282 | `core_functions.sndl` | Functions of core called by one another, and the default of `sort` |
| T-286 | `env_vars.sndl` | `Env` lists every variable, and a test's provider answers it too |
| T-1283 | `files.sndl` | `std/fs` and `std/os`: files in memory and of the host, paths, and a program run and waited for |
| T-285 | `list_repeat.sndl` | `List.repeat(x, n)` gives a list of `n` copies |
| T-278 | `memory_fs.sndl` | `memoryFs` keeps directories as a disk does, and the errors of `IoError` |
| T-1284 | `packages.sndl` | One small use of each of several packages of `std/` |
| T-288 | `seeded_values.sndl` | `seeded` is xoshiro256**, filled by four outputs of SplitMix64 |

### `modules`

| Id | File | What it shows |
| --- | --- | --- |
| T-924 | `alias_condition.sndl` | An alias with a condition is the type it names, and each call checks it |
| T-1504 | `alias_needs.sndl` | An alias with a condition over a type parameter writes what the condition needs |
| T-348 | `annotation_prefix.sndl` | Annotations of another module written through its prefix |
| T-290 | `app_kind.sndl` | The case of `AppKind` is `ConsoleApp`, and `Console` is the effect |
| T-1262 | `doc_examples.sndl` | `@example`: run, only compiled, and in the file's own comment |
| T-489 | `format_library.sndl` | A specifier calls the function of its name for any type |
| T-609 | `format_made_text.sndl` | A text the program made, formatted with a width, a sign or a fill, is still there after it, and its text is dropped once |
| T-264 | `given_depends.sndl` | A given that depends on another, an interface that requires another, and a given chosen from the result type |
| T-107 | `given_resolution.sndl` | A given is found by type, and nothing replaces it |
| T-1263 | `given_tuples_and_needs.sndl` | Tuples have the givens of their parts, an interface brings the operators it needs, and an operation its own need |
| T-1264 | `literal_first.sndl` | A literal as the first argument takes the only candidate, or its default |
| T-398 | `monoid_near.sndl` | `nearSum` of a `Monoid`: false for a type that adds exactly, whether two sums differ by rounding only for `Float`, `F32` and `Decimal`, and through a given of the program and a type variable |
| T-1265 | `named_given_brings_eq.sndl` | An `Ord` by a name brings the `Eq` of that name |
| T-2102 | `named_import_prefix.sndl` | An import with braces brings the prefix of its module too |
| T-1266 | `names_beside_locals.sndl` | A field beside a generic function, and a local beside a name |
| T-3473 | `nearest_name_wins.sndl` | The nearest name wins over a prefix and over an imported name |
| T-905 | `one_name_two_modules.sndl` | Two modules of one package each have a type of the same name |
| T-963 | `own_generic_wins.sndl` | A generic function of the program wins over a library's of its name |
| T-473 | `pattern_calls.sndl` | Functions in a record pattern: arguments, exits, and what is covered |
| T-111 | `record_pattern_functions.sndl` | A record pattern that names pure functions |
| T-113 | `refinement.sndl` | A refinement type whose check fails with invalid |
| T-922 | `refinement_givens.sndl` | A refinement's Codec checks what it reads |
| T-920 | `refinement_literals.sndl` | A literal where a refinement is wanted is its constant |
| T-461 | `refinement_values.sndl` | A refinement of a text, its exit passed on, and laws of one |
| T-108 | `seq_given.sndl` | A type made walkable with a Seq given, with size replaced |
| T-984 | `shared_view_calls.sndl` | A view and a function in a pattern run when a case reaches them, once for a match |
| T-109 | `sort_by_given.sndl` | Sort with the default order and with a reversed order |
| T-927 | `std_counts.sndl` | The counts of the library are `NonNegInt` and `PositiveInt`: a wrong one is a bug, also through a function value and in a provider of one's own |
| T-352 | `sum_monoid.sndl` | `sum` through a `Monoid` written in the program, for records of one, two and three fields and a generic record, and through core's givens; an empty collection sums to `neutral()` |
| T-521 | `type_paths.sndl` | A type and its cases through the prefix of their module: `log.Level.Info` as a value and as a pattern, and `log.Info`, the case with no type |
| T-471 | `value_call.sndl` | A module value that holds a function is called by its name |
| T-112 | `view_patterns.sndl` | Constructor patterns over an opaque type through View |

### `operators`

| Id | File | What it shows |
| --- | --- | --- |
| T-096 | `chained_comparison.sndl` | A < b <= c |
| T-100 | `derived_operators.sndl` | != derived from ==, and the ordering operators from less |
| T-1123 | `dot_case_compared.sndl` | A case with a dot is read against the other side of `==` and `::` |
| T-013 | `eq_by_id.sndl` | Two objects compared by an id they carry, through an Eq given |
| T-601 | `eq_of_needs.sndl` | `==` in a generic function that needs only `Hash` or `Ord` of its type, called with lists, options, maps, sets and tuples |
| T-097 | `floored_division.sndl` | / and % with negative operands |
| T-485 | `generic_operators.sndl` | Operators of the number types through their givens, in generic code |
| T-901 | `index_of_parts.sndl` | An index of several parts `m[i, j]` is `m[(i, j)]`: the key of the given is a tuple. It reads and it stores |
| T-684 | `minus_zero.sndl` | `-x` of a zero has the other sign, as IEEE 754 says |
| T-369 | `named_givens.sndl` | Named givens: in a type argument, a call, an alias, a field, a set or map key |
| T-994 | `named_requires.sndl` | A named given brings the given of the same name for what its interface requires |
| T-099 | `operator_given.sndl` | + on a vector type through a given |
| T-297 | `operator_table.sndl` | The precedence table, level against level |
| T-098 | `power.sndl` | **, and its grouping to the right |
| T-095 | `precedence.sndl` | One expression for each level of the operator table |
| T-341 | `shift_and_wrapping.sndl` | The rules of the language pass that run: the count of a shift of any integer type, debugPrint, the bug StackOverflow, and the wrapping operators through WrapAdd, WrapSub and WrapMul |
| T-258 | `wrapping_ops.sndl` | `+%`, `-%` and `*%` and their assignment forms, beside the checked operators |

### `primitives`

| Id | File | What it shows |
| --- | --- | --- |
| T-2800 | `array_beside_var.sndl` | An item of an array in an in-out slot, read and stored beside a `var` that is read The item is the same with or without a count of the array around the read or the store |
| T-899 | `array_float_items.sndl` | The items of an array of `Float`, read and stored An item is read and stored the same in the array itself, through a borrow and through a slice, and an index out of range is a bug |
| T-562 | `array_functions.sndl` | The functions of core on arrays and slices |
| T-819 | `array_known_index.sndl` | An index written as a number, into an array whose type holds its size The item is read and stored the same, with or without a look at the size |
| T-3526 | `array_long_records.sndl` | An array of records of five to sixteen numbers: items and fields are read, stored, lent and copied, also by generic code |
| T-559 | `array_new.sndl` | A new array starts as zero, or as a fill `Array<T>(n)`, `Array<T>(n, fill: x)`, and a new array whose size is in its type |
| T-3446 | `array_of_objects.sndl` | An array of texts, of records and of arrays: each item that is read or stored in a loop keeps its value |
| T-561 | `array_places.sndl` | Writing the items of an array in place Through an in-out parameter, through a slice, and into an array inside an array |
| T-560 | `array_small_items.sndl` | Arrays of small numbers, `Bool` and `Char` Native code holds these items packed, as C does, and reading one gives the value written |
| T-030 | `arrays_slices.sndl` | A fixed array, a slice of it, and open-ended slices |
| T-027 | `bytes_literal.sndl` | A Bytes literal with \xNN escapes |
| T-287 | `bytes_literal_form.sndl` | The literal form of `Bytes` is the `b"..."` literal |
| T-259 | `bytes_ops.sndl` | `Bytes` indexed, sliced, joined, built from a list and walked |
| T-022 | `char_escapes.sndl` | Every Char escape, and a code point by number |
| T-029 | `collection_literals.sndl` | List, map and set literals, and the empty forms |
| T-019 | `conversions.sndl` | ToX, tryX with its overflow exit, and wrapX |
| T-483 | `decimal_digits.sndl` | Decimal keeps 34 digits, rounds half to even, and hashes by value |
| T-021 | `decimal_exact.sndl` | 0.1 + 0.2 == 0.3 in Decimal, and each rounding mode |
| T-487 | `decimal_floats.sndl` | Decimal and Float convert by a call that names the rounding |
| T-486 | `decimal_formats.sndl` | A Decimal takes the format specifiers of a number |
| T-488 | `decimal_patterns.sndl` | A Decimal literal in a pattern fits every equal value |
| T-018 | `div_by_zero.sndl` | Division by zero is a bug |
| T-3430 | `f32_bits.sndl` | An `F32` is the nearest single number after each operation, in a variable, a record, an array, a list and a value made at compile time |
| T-020 | `float_basics.sndl` | Exponent form, Float.infinity, and Float.nan in comparisons |
| T-284 | `float_bits.sndl` | The bits of a float, a float as text with digits, `isInfinite` |
| T-974 | `float_edges.sndl` | Floats at the edges: F32 literals, `%`, truncate, and the digits of texts |
| T-1267 | `float_keys.sndl` | Floats as keys, in a set and in a derived order |
| T-3445 | `float_order.sndl` | Each comparison of two floats, as a value and as a condition, with both zeros, the infinities and NaN, which stands first |
| T-484 | `generic_literals.sndl` | A number literal in generic code takes the type of the caller |
| T-016 | `int_literals.sndl` | Decimal, hexadecimal, binary and octal forms of one value |
| T-017 | `int_overflow.sndl` | Adding past the range is a bug |
| T-1375 | `list_lends_slice.sndl` | A list lends as a slice that reads: the whole list and a part of it, with no copy, beside an array |
| T-1742 | `list_slice_any_type.sndl` | A list whose item type is a type variable lends as a slice, to read and to store, whatever the type stands for |
| T-1735 | `list_store_in_place.sndl` | A store into an item of a list, and a push, in a list with one holder and with more, past its room and out of its range |
| T-1727 | `list_storing_slice.sndl` | A list lends as a slice that stores: the stores change the list of the place, and no other name of the list sees them |
| T-1268 | `literal_beside.sndl` | A literal takes the type of what stands beside it |
| T-900 | `literal_beside_two_givens.sndl` | A number literal beside an operator whose type has two givens A type that is multiplied by itself and by a number takes a literal as the number |
| T-296 | `literal_text.sndl` | Escapes, insertions and the forms of a text over several lines |
| T-3447 | `looked_at_only.sndl` | An item or a field that is only looked at keeps its value when what it was read from changes, is replaced or ends before it |
| T-2801 | `mask_low_half.sndl` | The low 32 bits of a word, taken with `&` The mask gives the same bits for every value, and the value itself stays as it was |
| T-299 | `number_forms.sndl` | How numbers are written, shown and converted |
| T-1018 | `number_in_branch.sndl` | A number in a branch takes the type the place asks for |
| T-031 | `ranges.sndl` | A..b and a..=b, and a range that is empty |
| T-262 | `raw_delimiter.sndl` | Raw literals with their own delimiter, holding quotes and braces |
| T-1417 | `slice_from_array_only.sndl` | A slice of small numbers at a parameter that is not the first is taken from an array: the items of a list or of `Bytes` are copied into one first |
| T-1720 | `slice_in_frame.sndl` | A slice that is only lent lives in the frame of the function that makes it, and stays right through calls, operations, `resume` twice, tasks and a loop |
| T-1733 | `slice_patterns.sndl` | A list pattern on a slice: the items before and after the rest, and the rest as a slice, with nothing copied |
| T-1367 | `slice_two_kinds.sndl` | `&[T]` reads and `![T]` stores: the call says which, a part is lent on, slices that read stand side by side, and two parts go into one call when their bounds keep them apart |
| T-612 | `store_past_end.sndl` | A store past the end of a list, of bytes or of an array is a bug of the kind `IndexOutOfRange`, and what it was given is not lost |
| T-026 | `str_functions.sndl` | Trim, split, join, upper and stripPrefix |
| T-023 | `str_insertion.sndl` | Expressions inserted into a string, and an escaped brace |
| T-024 | `str_raw.sndl` | Raw and triple-quoted strings, with indentation removed |
| T-025 | `str_views.sndl` | The size of one text in characters and in bytes |
| T-260 | `text_offsets.sndl` | Text sliced by byte offset, walked with `offsets`, and rebuilt from characters |
| T-3444 | `text_walk.sndl` | A `for` over the characters of a text, alone and with their offsets, left early, joined with other walks, and with each item kept |
| T-028 | `tuples.sndl` | Tuples built, destructured and compared |
| T-1269 | `unsafe_operand.sndl` | `unsafe` is a name elsewhere, and one mark covers its operand |
| T-3508 | `vector_arrays.sndl` | A new array of vectors or of masks starts with zeros in every lane |
| T-3402 | `vector_floats.sndl` | Lanes of floats: arithmetic, NaN, rounding and conversions |
| T-3509 | `vector_in_place.sndl` | A vector or a mask of an array used where it is read, with no name for it |
| T-3403 | `vector_masks.sndl` | Masks: asked, joined, changed and stored |
| T-3404 | `vector_memory.sndl` | Vectors read from and stored into containers, and the places that are a bug |
| T-3424 | `vector_registers.sndl` | Vectors of 16 bytes where they live long: over calls, in loops, caught by functions, many at once, and read at the ends of a container |
| T-3405 | `vector_values.sndl` | Vectors as values: kept in data, lists, maps and functions, and in generic code |
| T-3401 | `vector_whole_lanes.sndl` | Each operation on lanes of whole numbers against the same operation on each number, written by a script |
| T-1731 | `view_types.sndl` | A data type that holds a slice is a view: a borrow of what the slice is made from |

### `resources`

| Id | File | What it shows |
| --- | --- | --- |
| T-275 | `assign_after_lend.sndl` | In `x.f = g(!x)` the right side runs first and both changes hold |
| T-078 | `borrow.sndl` | A borrow with &, and a slice of a buffer |
| T-1703 | `borrow_result.sndl` | A function gives back a borrow of what it is lent |
| T-1362 | `borrow_with_a_name.sndl` | `let c = &place` names a borrow, which holds its place until its last use |
| T-1627 | `bug_before_use.sndl` | A parameter, and a name that a pattern binds, is closed when a bug or a cancel comes before the function moves it |
| T-1430 | `call_other_fields.sndl` | A lambda, a block or a local function of a call uses the fields that the call does not hold |
| T-520 | `capture_resource.sndl` | A resource that an object of a resource type captures moves into the object: the function that made it no longer closes it, and the object's `close` does, once. The parts of a tuple bound with `use` are each a binding of their own |
| T-074 | `cleanup_bug.sndl` | A bug inside one cleanup does not stop the others |
| T-272 | `cleanup_effect.sndl` | An effect operation in cleanup: resumed once, and not resumed |
| T-311 | `cleanup_order.sndl` | When a defer runs, in which order, and what it reads |
| T-826 | `cleanup_past_endless_loop.sndl` | A `defer` and a `use` before a `loop` that only a bug ends: their cleanup runs, with what it reads still there |
| T-1270 | `close_early_and_restart.sndl` | A resource closed on one path only, and cleanups of each try |
| T-1634 | `close_with_effect.sndl` | A `close` that needs an effect finds the provider of the function that closes the value |
| T-381 | `collection_close.sndl` | A collection of resources and a record of two close last item first |
| T-441 | `collection_close_bug.sndl` | A bug in one item's close does not leave the others open |
| T-440 | `collection_close_wide.sndl` | Results, pairs and nested collections of resources close |
| T-1271 | `copy_on_change.sndl` | A capacity changes no result, and a held value is copied |
| T-251 | `defer_order.sndl` | `defer` with `use`: the order of cleanup on a return, an exit and a bug |
| T-1702 | `each_gives.sndl` | `Each` gives its items away, and takes the value that is walked |
| T-1610 | `finish.sndl` | A value of a type marked `@finish` is finished by a function that takes it over, and closed on an exit, a bug and a cancel |
| T-1623 | `finished_branch.sndl` | The resource of a branch that is over is closed when another branch of the `par` leaves, and when it loses a `race` |
| T-3491 | `for_gives.sndl` | A `for` over `xs.taken`, a generator or a channel of resources owns each item, and what is left is closed when the loop is left early |
| T-1609 | `generic_close.sndl` | A generic function closes what a value of its type variable holds, whatever the type is |
| T-079 | `in_out.sndl` | Pop through an in-out argument and through a dot call |
| T-080 | `in_out_exit.sndl` | An in-out argument is written back when the function leaves by an exit |
| T-1272 | `in_out_order.sndl` | The order of a change in-out, and two places of one variable |
| T-1426 | `in_out_same_item.sndl` | Two in-out arguments that are one item of a collection: a bug at the call when the item is not plain, or one is a part of the other |
| T-1704 | `index_item_lent.sndl` | An `Index` that lends a unique item |
| T-1364 | `index_lends.sndl` | `Index` lends its collection, so a unique type takes `s[i]` |
| T-3487 | `index_names_borrow.sndl` | `let d = cs[1]` names a borrow of the item, for every collection |
| T-3427 | `item_in_its_place.sndl` | An item that is not plain is named, exchanged or taken out |
| T-368 | `kept_var.sndl` | A kept function takes the `var` it captures; a later assignment to the name makes a new variable, so a function stored in its own `var` forms no cycle |
| T-1625 | `match_of_use.sndl` | A pattern on a name of a `use`: the part that an arm takes is closed once, and a pattern on `&o` only reads, so the `use` closes the whole |
| T-1624 | `moved_in_block.sndl` | A resource of a `use` that moves inside a branch of `par` or `race`, or inside the block of `supervise` or `scope`, is closed once |
| T-1622 | `moved_operand.sndl` | A resource that is moved into a call, a tuple, a list, a map, a field or a change is closed when a later part leaves by an exit, a bug or a cancel |
| T-077 | `object_var.sndl` | A counter object that captures a var |
| T-772 | `owned_provider.sndl` | A provider of the type `resource E` owns the resources its clauses capture. `with` takes it over and closes it after the lines it covers, on every way out: the end, an exit, a `return`, a bug and a cancel. A plain provider fits where one is expected |
| T-775 | `owned_provider_values.sndl` | A `resource Db` as a value like others: in a list, an `Option`, a field, a loop, with a plain provider in its place, and one that owns another |
| T-1629 | `patterns_that_take.sndl` | Alternatives, `if` with no `else` and `while`: what a pattern takes out is closed once, and no name of it counts as dropped |
| T-1273 | `pinned_variable.sndl` | A type variable marked `pinned` takes any type, also a resource |
| T-610 | `program_writer.sndl` | A writer that the program made is lent what is written to it, as one of the system is, and gives back nothing it was not given |
| T-1274 | `provider_state.sndl` | A provider that keeps state: a block that may only exit, and turns |
| T-3484 | `resource_variable.sndl` | A type variable marked `resource` takes a plain, a unique and a resource type, and its value may go to another task |
| T-075 | `return_resource.sndl` | A function hands an open resource to its caller |
| T-082 | `shared_weak.sndl` | A Shared cell, same on two handles, and a Weak reference that goes empty |
| T-1429 | `slice_holds_array.sndl` | A slice with a name holds its array until its last use: what stays free meanwhile, and after it |
| T-1013 | `two_fields.sndl` | One call changes a field and reads another field of the record |
| T-1275 | `unique_flow.sndl` | What lends a unique value and what moves it |
| T-1412 | `use_in_a_branch.sndl` | A `use` in one branch that is closed by hand: the way that does not open the resource releases nothing |
| T-073 | `use_order.sndl` | Three resources are closed in reverse order |
| T-072 | `use_paths.sndl` | Cleanup runs on a normal return, on a named exit and on a bug |
| T-081 | `value_semantics.sndl` | A list that is copied and then changed leaves the first one as it was |
| T-076 | `var_assign.sndl` | Var, += and .= |
| T-1700 | `walk_lends.sndl` | `map` and the like over a list of unique objects, which they lend |
| T-816 | `weak_in_loop.sndl` | What is read after a loop is held while the loop runs, so a Weak read in its body still finds it |
| T-622 | `weak_reach.sndl` | What keeps the target of a Weak reference alive: a closure, a field, a map, a caller, a task |
| T-1701 | `yield_lends.sndl` | A generator that lends what it yields, `Yield<&Counter>` |
| T-1366 | `yield_unique.sndl` | A generator gives a unique value away with `yield` |

### `samples`

| Id | File | What it shows |
| --- | --- | --- |
| T-1287 | `answers_and_messages.sndl` | What an `on` clause answers after a resume, and the messages of some bugs |
| T-1288 | `clauses_and_generators.sndl` | Providers, handlers whose clauses resume once or not at all, and generators |
| T-1289 | `cleanup.sndl` | Every way out of a `use` and a `defer` |
| T-1290 | `cleanup_and_bugs.sndl` | `use` and `defer` on each way out, and bugs with their kind and message |
| T-1291 | `closures.sndl` | A lambda that changes a `var` around it, kept functions, and functions as values |
| T-1292 | `compile_time.sndl` | `callSite`, `@when`, `embed` and `build` |
| T-1293 | `concurrency.sndl` | Tasks, `par`, `race`, `scope`, channels, `timeout`, `shield` and cancellation in virtual time |
| T-1294 | `data.sndl` | Data with cases and records, with updates |
| T-1295 | `data_and_collections.sndl` | Data, `match`, tuples, text, lists, maps, `Bytes` and `Show` |
| T-1296 | `effects.sndl` | Effects, providers, handlers and `resume` |
| T-1297 | `entry.sndl` | The entry point and the default providers |
| T-1298 | `exit_forms.sndl` | `orelse`, `on`, `capture` with its arm for any exit, and an exit that passes through |
| T-1299 | `exits.sndl` | Named exits, propagation, `orelse` and `on` |
| T-1300 | `functions.sndl` | Functions, named and default arguments, `return`, rest and spread |
| T-1301 | `givens.sndl` | Givens found by type, operators and `become` |
| T-1302 | `index_exits.sndl` | An index through a given of `Index` passes on the exits of the given |
| T-1303 | `inout.sndl` | An in-out argument lends the variable |
| T-1304 | `inout_paths.sndl` | An in-out argument through a field path of any depth, as `!a.b.c` |
| T-1305 | `integers.sndl` | Integers with their kinds, `Bool`, functions, `if` and loops |
| T-1306 | `loops.sndl` | `for`, `while`, `loop`, `break`, `continue` and ranges |
| T-1307 | `mocks.sndl` | Mocks and stubs of `std/test`: answers in order, `any`, a predicate, and a spy |
| T-1308 | `objects.sndl` | Codata, objects, `self`, forwarding, defaults and state |
| T-1309 | `open_range.sndl` | An index with a range that leaves its start out, as `xs[..mid]` |
| T-1310 | `orelse_and_marks.sndl` | The forms of `orelse`, and marks that change nothing at run time |
| T-1311 | `pad_order.sndl` | Several exits handled around the body of a `for`, a `use` and a `defer` |
| T-1312 | `passes.sndl` | What the passes over the Sequent form must not break |
| T-1313 | `patterns.sndl` | Every pattern form |
| T-1314 | `places.sndl` | An assignment and an in-out argument through fields, indexes and maps |
| T-1315 | `resources.sndl` | `use` and `defer`, with cleanup on every way out |
| T-1316 | `resume.sndl` | An exit or a `return` that leaves a handled block after a resume runs the cleanups of the clause |
| T-1317 | `rules.sndl` | Small rules on how a program is read: reserved words, patterns, lambdas and layout |
| T-1318 | `scratch.sndl` | `scratch`, a region of memory around a block: what leaves the block stays valid |
| T-1319 | `stores_and_bits.sndl` | Functions declared on a type name, `IndexStore`, and the operators on bits |
| T-1320 | `values.sndl` | Integers, booleans, text and their operators |

### `search`

| Id | File | What it shows |
| --- | --- | --- |
| T-817 | `choose_after_cleanup.sndl` | A `choose` in a `for` over a generator whose cleanups are all over, or not begun, at its `yield` |
| T-092 | `choose_require.sndl` | Choose and require find a pair of numbers |
| T-940 | `collected.sndl` | A block that collects inside a search: each branch has its own list |
| T-1276 | `either.sndl` | `either` with more than two blocks, `either` as a name, and an object that a branch owns |
| T-795 | `fail_in_a_for.sndl` | A `for` over a generator whose body ends with `fail()` ends the generator once |
| T-093 | `first_all.sndl` | Search.first against search.all on one problem |
| T-645 | `in_tasks.sndl` | Searches in tasks that take turns in the middle of their branches, a search whose branches run tasks, and one ended by a task's exit |
| T-644 | `joined.sndl` | A search whose block holds a provider given texts, a resource, a generator and a weak reference, and a clause that leaves by an exit |
| T-3482 | `not_used_after.sndl` | A value that is not plain may be held where a `@multishot` operation runs when nothing uses it afterwards |
| T-818 | `pulled.sndl` | A generator given to `pull` and a search: made in a branch, outside the search, and in a branch that `fail` ends |
| T-1277 | `search_providers.sndl` | A provider whose clause chooses: its state is of the branch inside the block, and shared outside |
| T-269 | `search_state.sndl` | A `var` per branch and a `Shared` cell across branches in a search |

### `syntax`

| Id | File | What it shows |
| --- | --- | --- |
| T-307 | `comment_forms.sndl` | The three comment forms, and where a comment may stand |
| T-2110 | `doc_comment_in_record.sndl` | Documentation comments beside the parentheses of a record |
| T-294 | `layout_lines.sndl` | Layout goes by the column of a line, never by its first token |
| T-340 | `line_forms.sndl` | The forms of the language pass: a byte literal, var with a pattern, a spread in a list literal, a trailing operator, defer with a block, else after orelse, an assignment after orelse |
| T-306 | `source_bom.sndl` | A byte order mark at the start of a file is skipped |
| T-305 | `source_crlf.sndl` | A carriage return and a line feed end a line (this file has both) |
| T-295 | `source_names.sndl` | Which words are names, and digits after a dot |

### `testing`

| Id | File | What it shows |
| --- | --- | --- |
| T-760 | `cases.sndl` | Tests with parameters: each row of `@cases` is a test of its own, named with its row, and `from:` takes the rows from a function |
| T-1411 | `cases_derive.sndl` | A type that derives an interface, right after the imports of a file with a test that has cases |
| T-695 | `fixtures.sndl` | A fixture is made for each test that uses it, after the fixtures it uses itself, and once for a test |
| T-697 | `fixtures_kept.sndl` | A fixture kept for a module or for the run is made once, by the first test that uses it, and sees only the fixtures that it uses itself |
| T-773 | `fixtures_owned.sndl` | A fixture whose provider owns a resource closes it: `per: Test` at the end of each test, also of one that fails, skips or leaves; a kept one after the last test. What is kept closes after this file's tests, so tests/lang/data/testing/kept_owned looks at that |
| T-3516 | `matrix.sndl` | `@matrix` runs a test for every combination of its lists, `@unless` leaves some out, and a fixture takes `exclusive: true` |

### `types`

| Id | File | What it shows |
| --- | --- | --- |
| T-004 | `codata_counter.sndl` | A codata value defined by copatterns and observed twice |
| T-005 | `codata_stream.sndl` | An endless stream as codata, with the first ten items taken |
| T-001 | `data_cases.sndl` | A sum type with three cases, built and matched |
| T-002 | `data_generic.sndl` | A generic tree, built and folded |
| T-1424 | `deep_givens.sndl` | A given for a type of many levels |
| T-629 | `default_gives_back.sndl` | The default of a member that gives back, stores or boxes a value of the type variable, for a given, a given with needs and an object |
| T-008 | `default_impl.sndl` | A default implementation, used once and replaced once |
| T-1503 | `default_of_operation.sndl` | The default body of an operation, with a pair for its result and with needs of its own |
| T-007 | `delegation.sndl` | An object that forwards all but one operation with ..inner |
| T-310 | `derived_givens.sndl` | What a derived Eq, Ord and Show do, case by case |
| T-271 | `derived_meaning.sndl` | What derived `Ord`, `Show` and `Codec` give for a record and for cases |
| T-1513 | `equality_from_order_inside.sndl` | The `Ord` or the `Hash` of a container brings its `Eq` |
| T-1001 | `exits_passed_through.sndl` | The exit of a function that a generic function gives back |
| T-1346 | `exits_through_private.sndl` | A way out of a private function has its type, also where the file does not write the word for one |
| T-1010 | `forward_types.sndl` | ..inner between two types: the observations both have |
| T-662 | `given_open_exit.sndl` | A given whose operation writes an exit in the interface's rest, through a generic function |
| T-1500 | `given_without_clause.sndl` | A given with nothing to write ends after its interface |
| T-983 | `givens_inside.sndl` | A list, a tuple, an option, a set and a map compare, hash and show their items by the givens the program wrote |
| T-2103 | `index_of_unique.sndl` | `Index` for a unique type |
| T-1124 | `interface_value.sndl` | An operation called on a value of an interface type |
| T-006 | `is_binding.sndl` | An is test that binds, in if and in while |
| T-015 | `lazy_value.sndl` | A lazy block runs once, and only when read |
| T-690 | `literal_default_type.sndl` | A number literal in a generic argument is an `Int`, also in a given and in the default of a parameter |
| T-1340 | `literal_in_case.sndl` | A number inside a case takes its type from the parameter |
| T-1502 | `literal_in_generic_code.sndl` | A literal is an argument where the parameter's type is open |
| T-3448 | `many_cases.sndl` | A long row of cases: each one is found, compared and ordered, with and without fields, and with an `Eq` of its own |
| T-635 | `member_needs.sndl` | A clause uses a need that its member brings, `.text<U>(x: U): Str needs Show<U>`: of an object, of a given, with the needs around it |
| T-634 | `member_type_vars.sndl` | A member with a type variable of its own |
| T-1345 | `named_key_store.sndl` | `m[k] = v` on a map whose key type names a given |
| T-1347 | `named_param_function.sndl` | A function that takes a `Str` takes the values of `Str by noCase` |
| T-908 | `needs_of_interface.sndl` | What an interface needs reaches a function that has only its given |
| T-1334 | `needs_through_two.sndl` | A need reached through two interfaces |
| T-1501 | `needs_twice.sndl` | A need that two interfaces bring is one need |
| T-993 | `number_keys.sndl` | The keys of a set or a map that are numbers written out stand in the order of their type |
| T-276 | `numbered_cases.sndl` | Cases with a number: a backing type, `value`, `from` and a rest case |
| T-1510 | `numbers_computed_from_literals.sndl` | A computation of literals takes the type beside it |
| T-1278 | `object_callback.sndl` | Objects with state behind a wrapper, and a tail that waits |
| T-1509 | `one_interface_needed_twice.sndl` | An interface may need another one twice |
| T-1352 | `open_case_argument.sndl` | A case that leaves a type open takes it from the parameter it is given to |
| T-632 | `operator_needs.sndl` | The operators of the number types through a need: a generic function that takes `Add<T, T => T>` and the others, on each number type |
| T-1505 | `own_name_of_an_operation.sndl` | A function may have the name of an operation whose interface the file does not import by name |
| T-003 | `records.sndl` | A record built by position and by name, and its fields read |
| T-012 | `self_forward_all.sndl` | ..inner as self beside plain ..inner on the same objects |
| T-627 | `self_many_words.sndl` | An object that captures many values is passed another `self`, once and again |
| T-011 | `self_passed_on.sndl` | A wrapper that passes itself on, so the inner default sees the wrapper |
| T-009 | `self_reference.sndl` | One observation that uses another through self |
| T-010 | `self_wrapping.sndl` | A wrapper with ..inner, where a forwarded observation keeps the inner self |
| T-1344 | `shift_literal.sndl` | A literal that is shifted takes the type written for the result |
| T-1021 | `size_of_objects.sndl` | Size and isEmpty of a list of unique objects only read it |
| T-014 | `stateful_object.sndl` | An account object with a captured var and an exit |
| T-1409 | `takes_object_over.sndl` | Observations that take the object over: they give it back, turn it into another one, or end it |
| T-1125 | `wrapper_uses_inner.sndl` | A wrapper that calls the object it forwards to |
| T-1341 | `yield_empty.sndl` | `needs Yield<T>` says the type of a yield that does not |

### `values`

| Id | File | What it shows |
| --- | --- | --- |
| T-558 | `array_size.sndl` | An array whose type holds its size Functions over an array of any size: the size is a value in the body |
| T-543 | `cases.sndl` | Cases and truth values in types, refinements A case of a data type and a truth value in a type, and a parameter with a refinement type |
| T-904 | `generic_field_in_place.sndl` | A field of the type `T` is changed in place, in a record of three fields |
| T-676 | `index_message.sndl` | An index that is out of range has one text, for a list, an array and bytes |
| T-902 | `inplace_var.sndl` | A variable marked `@inplace` is read, changed and given back |
| T-675 | `lazy_pair.sndl` | `lazy` of a value of two words: a tuple of numbers, of texts, and an option of a number |
| T-540 | `matrix.sndl` | Values in types, const parameters A matrix whose type holds its size: functions over any size, and the size as a value |
| T-663 | `module_shared.sndl` | `update`, `read` and `value` of a `Shared` that a module-level `let` holds |
| T-557 | `places.sndl` | A value in a type wherever a type stands Aliases, effects, objects, givens and function values with a `const` parameter |
| T-770 | `shared_update.sndl` | An `update` of a `Shared`: a use of the cell inside it is a bug, an exit keeps the value, a caught bug breaks the cell |
| T-683 | `show_result_range.sndl` | A `Result` and a `Range` are shown, compared, put in order and hashed |
| T-613 | `small_leaks.sndl` | Nested values shown and compared, pairs that are shared and yielded, exits and bugs past them |
| T-617 | `store_over_empty_case.sndl` | An item or a field that is a case with no fields gives way to a case with fields, and nothing is lost |
| T-541 | `sums.sndl` | Expressions over const parameters `A + B` in a type: worked out when both are known, and compared as written when not |
| T-686 | `text_slice_message.sndl` | A slice of a text that cuts a character has one text, and one past the end another |
| T-542 | `units.sndl` | Small data in types, operators on it Units of measure: the unit is a value in the type, and a wrong sum does not compile |
| T-992 | `update_deep_keys.sndl` | A list with keys in an update merges into the value at the key, at any depth |
| T-896 | `value_twice.sndl` | One value stands twice in a line, or in one of two branches |

## The language, as packages

Programs of several modules, each run on its own. Those under `waiting/` need a feature that is not built: [known gaps](../docs/known-gaps.md).

### `calls`

| Id | File | What it shows |
| --- | --- | --- |
| T-056 | `import_wins/` | An imported function for a type is chosen over one in the module of the type |

### `functions`

| Id | File | What it shows |
| --- | --- | --- |
| T-2005 | `specialize_by_module/` | Two modules with a named given of one name, and a copy of one function for each |
| T-1419 | `specialize_library/` | A function marked `@specialize` of a library, called from two modules of a program |

### `modules`

| Id | File | What it shows |
| --- | --- | --- |
| T-3503 | `dash_package/` | A package whose name has a dash is imported with an underscore |
| T-3472 | `debug_print_allow/` | A dependency that calls `debugPrint` is allowed `Console` |
| T-965 | `default_effect/` | The effects of a default are the caller's, also from another module |
| T-2101 | `function_named_as_field/` | A public function with the name of a field of its opaque type |
| T-1327 | `import_generic/` | An import of a generic function beside one of the same name for a particular type |
| T-114 | `imports/` | A package of three modules that uses each import form and a module-level value |
| T-3452 | `log_no_allow/` | A dependency that needs `Log` has no `allow` in its line |
| T-277 | `module_files/` | A module is a directory: its files share one scope, and each file has its own imports |
| T-1132 | `named_over_wildcard/` | A name listed in braces wins over one that `*` brings |
| T-110 | `opaque_alias/` | An opaque data type with a checked constructor, and an alias |
| T-728 | `open_data/` | A match on the open data of another package has a fallback |
| T-2108 | `own_whole_name/` | A file of a program imports a module of it by its whole name |
| T-2114 | `passed_on_library/` | A library passes on names of a module that it does not export |
| T-2104 | `passed_on_names/` | A module passes on public names of an inner module |
| T-3453 | `prelude_all/` | The prelude "all" brings every public name of a module |
| T-1512 | `same_named_interfaces/` | Interfaces of one name from two modules are two interfaces |
| T-3489 | `same_named_types/` | Types and effects of one name in two modules stay apart |
| T-1909 | `version_files/` | A default, with its versions in files under @file:when |
| T-1279 | `which_name/` | Which of several functions of one name a call takes, over a package and a library |

### `samples`

| Id | File | What it shows |
| --- | --- | --- |
| T-1322 | `dirmodules/` | Modules that are directories, with a test file beside them |
| T-1321 | `modules/` | A program of several modules |

### `testing`

| Id | File | What it shows |
| --- | --- | --- |
| T-698 | `fixture_lifetimes/` | A fixture kept for a module is made once for each module whose tests use it, and one kept for the run once |
| T-696 | `fixture_modules/` | A test uses a fixture of another module, whose effect it does not import |
| T-774 | `kept_owned/` | A kept fixture that owns a resource is closed after the last test of its module or of the run, once, and only when it was made |

## Whole programs

Algorithms, programs carried over from other languages, larger workloads, and parts of a compiler.

### `algo/crypto`

| Id | File | What it shows |
| --- | --- | --- |
| T-165 | `aes128.sndl` | AES-128 on single blocks: encrypt, then decrypt |
| T-332 | `blake3.sndl` | BLAKE3 hashing from the crypto package |
| T-164 | `chacha20.sndl` | The ChaCha20 stream cipher: encrypt, then decrypt |
| T-163 | `hmac_sha256.sndl` | HMAC over the SHA-256 above |
| T-162 | `sha256.sndl` | SHA-256 written by hand |

### `algo/dp`

| Id | File | What it shows |
| --- | --- | --- |
| T-143 | `edit_distance.sndl` | Edit distance |
| T-144 | `knapsack.sndl` | The knapsack problem |
| T-142 | `lcs.sndl` | Longest common subsequence |

### `algo/graphs`

| Id | File | What it shows |
| --- | --- | --- |
| T-136 | `bfs.sndl` | Breadth-first search as a generator |
| T-135 | `dfs.sndl` | Depth-first search |
| T-141 | `mst.sndl` | A minimum spanning tree |
| T-139 | `scc.sndl` | Strongly connected components |
| T-137 | `shortest_paths.sndl` | Shortest paths with a priority queue |
| T-138 | `topo_sort.sndl` | Topological sort, with a cycle exit |
| T-140 | `union_find.sndl` | Union-find with path compression |

### `algo/numbers`

| Id | File | What it shows |
| --- | --- | --- |
| T-151 | `big_integer.sndl` | Addition and multiplication of big integers by hand |
| T-150 | `fast_power.sndl` | Fast exponentiation |
| T-148 | `gcd.sndl` | Greatest common divisor |
| T-152 | `parse_print.sndl` | Parsing and printing of integers and decimals |
| T-149 | `sieve.sndl` | A prime sieve |

### `algo/numeric`

| Id | File | What it shows |
| --- | --- | --- |
| T-160 | `mandelbrot.sndl` | The Mandelbrot set as text |
| T-159 | `matrix_multiply.sndl` | Matrix multiplication |
| T-161 | `n_body.sndl` | One step of an N-body simulation |

### `algo/queues`

| Id | File | What it shows |
| --- | --- | --- |
| T-156 | `binary_heap.sndl` | A binary heap |
| T-158 | `lru_cache.sndl` | A least-recently-used cache |
| T-157 | `ring_buffer.sndl` | A ring buffer of fixed size |

### `algo/search`

| Id | File | What it shows |
| --- | --- | --- |
| T-155 | `map_coloring.sndl` | Map coloring with the search effect |
| T-153 | `n_queens.sndl` | N queens with the search effect |
| T-154 | `sudoku.sndl` | Sudoku with the search effect |

### `algo/searching`

| Id | File | What it shows |
| --- | --- | --- |
| T-129 | `binary_search.sndl` | Binary search, with a none exit |
| T-130 | `hash_map.sndl` | A hash map written by hand, with growth |

### `algo/sort`

| Id | File | What it shows |
| --- | --- | --- |
| T-128 | `by_key.sndl` | Sorting records by a key |
| T-126 | `heap.sndl` | Heap sort |
| T-123 | `insertion.sndl` | Insertion sort |
| T-124 | `merge.sndl` | Merge sort |
| T-125 | `quick.sndl` | Quick sort |
| T-127 | `stability.sndl` | A stable sort keeps equal keys in their first order |

### `algo/strings`

| Id | File | What it shows |
| --- | --- | --- |
| T-145 | `substring_search.sndl` | Substring search |
| T-146 | `tokenize.sndl` | Splitting text into tokens |
| T-147 | `utf8.sndl` | UTF-8 encoding and decoding by hand, checked against the library |

### `algo/trees`

| Id | File | What it shows |
| --- | --- | --- |
| T-132 | `balanced.sndl` | A balanced tree that keeps its height logarithmic |
| T-131 | `bst.sndl` | A binary search tree: insert, find, remove, walk in order |
| T-133 | `persistent_map.sndl` | A persistent map: an old version stays readable after an update |
| T-134 | `trie.sndl` | A trie with prefix search |

### `compiler/check`

| Id | File | What it shows |
| --- | --- | --- |
| T-180 | `dependency_order.sndl` | Topological order of declarations |
| T-178 | `effect_sets.sndl` | Inference of effect and exit sets over a call graph |
| T-179 | `exhaustiveness.sndl` | Exhaustiveness checking of patterns |
| T-182 | `liveness.sndl` | Liveness over a control-flow graph |
| T-181 | `mutual_recursion.sndl` | Groups of mutually recursive functions, by strongly connected components |
| T-183 | `ownership.sndl` | Ownership over a control-flow graph, as `use` and uniqueness need it |
| T-177 | `unify_types.sndl` | Type inference by unification with union-find |

### `compiler/lexer`

| Id | File | What it shows |
| --- | --- | --- |
| T-167 | `indentation.sndl` | Indentation tracked as tokens |
| T-168 | `literals.sndl` | String and number literals, with escapes |
| T-166 | `scan.sndl` | Text to tokens with spans |
| T-169 | `templates.sndl` | A string with insertions, split into parts |

### `compiler/lower`

| Id | File | What it shows |
| --- | --- | --- |
| T-185 | `decision_tree.sndl` | Pattern matches lowered to decision trees |
| T-188 | `emit_c.sndl` | C emitted as text |
| T-184 | `machine.sndl` | An interpreter loop with explicit continuations |
| T-186 | `to_intermediate.sndl` | A small source language lowered to intermediate code |
| T-187 | `varint.sndl` | A binary encoding with variable-length integers, written and read back |

### `compiler/parser`

| Id | File | What it shows |
| --- | --- | --- |
| T-171 | `precedence_climbing.sndl` | Precedence climbing over an operator table |
| T-172 | `recovery.sndl` | Recovery after an error, with two errors reported |
| T-170 | `recursive_descent.sndl` | A recursive descent parser for a small grammar |

### `compiler/tools`

| Id | File | What it shows |
| --- | --- | --- |
| T-195 | `content_hash.sndl` | Content hashing |
| T-189 | `formatter.sndl` | A tree of text laid out within a line width |
| T-192 | `manifest.sndl` | A manifest parser |
| T-191 | `render_message.sndl` | A message rendered with the offending line |
| T-194 | `resolve.sndl` | Dependency resolution |
| T-190 | `spans.sndl` | Source spans mapped to lines and columns |
| T-196 | `text_diff.sndl` | A text diff |
| T-193 | `versions.sndl` | Version comparison |

### `compiler/trees`

| Id | File | What it shows |
| --- | --- | --- |
| T-176 | `interning.sndl` | Interned names |
| T-174 | `rewrite.sndl` | A rewrite of a syntax tree with `with` |
| T-175 | `scopes.sndl` | Nested scopes and shadowing |
| T-173 | `traverse.sndl` | A walk over a syntax tree |

### `mapped/csharp`

| Id | File | What it shows |
| --- | --- | --- |
| T-205 | `async_await.sndl` | Async and await |
| T-208 | `di_container.sndl` | A dependency-injection container |
| T-209 | `iterators.sndl` | Iterators |
| T-207 | `linq.sndl` | A LINQ query |
| T-204 | `try_catch_finally.sndl` | Try, catch and finally |
| T-206 | `using.sndl` | `using` |

### `mapped/go`

| Id | File | What it shows |
| --- | --- | --- |
| T-215 | `defer.sndl` | `defer` |
| T-213 | `goroutines_channels.sndl` | Goroutines and channels |
| T-214 | `select.sndl` | `select` |

### `mapped/haskell`

| Id | File | What it shows |
| --- | --- | --- |
| T-223 | `list_comprehensions.sndl` | List comprehensions |
| T-222 | `type_classes.sndl` | Type classes |

### `mapped/kotlin`

| Id | File | What it shows |
| --- | --- | --- |
| T-221 | `coroutines.sndl` | Coroutines |
| T-220 | `extension_functions.sndl` | Extension functions |
| T-219 | `sealed_when.sndl` | Sealed types with `when` |

### `mapped/python`

| Id | File | What it shows |
| --- | --- | --- |
| T-216 | `context_managers.sndl` | Context managers |
| T-218 | `decorators.sndl` | Decorators |
| T-217 | `generators.sndl` | Generators |

### `mapped/rust`

| Id | File | What it shows |
| --- | --- | --- |
| T-211 | `ownership_borrowing.sndl` | Ownership and borrowing |
| T-210 | `result_question_mark.sndl` | `Result` with the question-mark operator |
| T-212 | `traits.sndl` | Traits |

### `workloads`

| Id | File | What it shows |
| --- | --- | --- |
| T-642 | `backtracking_parser.sndl` | A parser that backtracks, written with the search effect |
| T-203 | `calculator.sndl` | A calculator: lexer, parser and evaluator in one program |
| T-643 | `classical.sndl` | Programs that go back in time, with saved continuations |
| T-198 | `cli_tool.sndl` | A command-line tool with arguments, files and exit codes |
| T-224 | `hello.sndl` | Hello world, with the name taken from the first argument |
| T-640 | `logic.sndl` | Logic programming over `std/search` |
| T-202 | `model_update_view.sndl` | A model, update and view loop with no rendering |
| T-199 | `pipeline.sndl` | A pipeline that streams records and aggregates them |
| T-641 | `puzzle.sndl` | A logic puzzle solved by saying what must hold |

## Whole programs, as packages

| Id | File | What it shows |
| --- | --- | --- |
| T-3428 | `schema/` | Data types from a schema of a few lines, with `include comptime` |

### `compiler/lower`

| Id | File | What it shows |
| --- | --- | --- |
| T-931 | `same_object/` | The builtin that says whether two values are one object |

### `waiting/workloads`

| Id | File | What it shows |
| --- | --- | --- |
| T-200 | `crawler.sndl` | A concurrent crawler against a fake network |
| T-197 | `web_service.sndl` | A web service with a database, run against fake providers |

## Programs that must not compile

Each breaks one rule, which its text names.

| Id | File | What it shows |
| --- | --- | --- |
| T-925 | `alias_condition.sndl` | A number written at a call does not hold for the condition of the parameter |
| T-1114 | `alias_condition_effect.sndl` | The condition of an alias performs an effect |
| T-1507 | `alias_condition_needs.sndl` | A public function with a parameter of an alias writes the need of its condition |
| T-926 | `alias_condition_place.sndl` | An alias with a condition as the item of a list, where nothing checks it |
| T-859 | `alias_fn_returned.sndl` | An alias names the type of a borrowed function, and it is given back |
| T-1506 | `alias_needs_no_condition.sndl` | Only an alias with a condition writes what it needs |
| T-1118 | `alias_of_itself.sndl` | An alias that names itself |
| T-1146 | `alternatives_extra_name.sndl` | An alternative that binds a name the first one does not |
| T-475 | `alternatives_names.sndl` | An alternative that does not bind a name of the first one |
| T-476 | `alternatives_types.sndl` | Alternatives that bind one name with two types, and a body that is right for one of them only |
| T-1147 | `annotation_argument_call.sndl` | An argument of an annotation that calls a function |
| T-1148 | `annotation_insertion.sndl` | A text with an insertion in an annotation |
| T-1149 | `annotation_missing_argument.sndl` | An annotation gets all its arguments |
| T-317 | `annotation_no_place.sndl` | An annotation that does not say where it may stand |
| T-1150 | `annotation_place.sndl` | A place of an annotation is one of the twelve |
| T-360 | `annotation_type_clash.sndl` | A type named like the record type that an annotation's `as` names |
| T-564 | `array_fill_unique.sndl` | One array to fill an array of arrays |
| T-554 | `array_length.sndl` | An array literal of another length |
| T-565 | `array_let_write.sndl` | An array in a `let` is not replaced, and a list in one has no item written |
| T-906 | `array_no_name_run_twice.sndl` | An array with no name yet is held where a `@multishot` operation runs |
| T-563 | `array_no_zero.sndl` | A new array of items that have no zero |
| T-2713 | `array_ptr_items.sndl` | An array or a slice of data with C's layout, of text or of a type variable has no address for C: its items do not lie in it as in C, and nor does a type variable say how wide an item behind a pointer is |
| T-897 | `array_run_twice.sndl` | An array is held where a `@multishot` operation runs |
| T-1016 | `array_write_two_branches.sndl` | Two branches of a par do not write items of one array |
| T-1632 | `as_takes_twice.sndl` | The name of an `as` and the names in its pattern hold one value: it moves once |
| T-3208 | `asm_block_call.sndl` | A block calls nothing |
| T-3207 | `asm_block_feature.sndl` | A block with an instruction that not every processor has |
| T-3213 | `asm_block_moved_base.sndl` | A block does not move the register of the thread by a load |
| T-3210 | `asm_block_no_operand.sndl` | A name in the text that is no operand of the block |
| T-3201 | `asm_block_no_unsafe.sndl` | A block of assembly stands behind unsafe |
| T-3203 | `asm_block_operand_type.sndl` | An operand of a block is held in one register |
| T-3202 | `asm_block_output_type.sndl` | An output of a block says its type |
| T-3204 | `asm_block_ret.sndl` | A block has no ret |
| T-3209 | `asm_block_same_register.sndl` | Two operands of a block have one register |
| T-3205 | `asm_block_stack.sndl` | A block leaves the stack pointer where it was |
| T-3206 | `asm_block_thread.sndl` | A block does not change the register of the thread |
| T-3211 | `asm_block_unknown.sndl` | A block with an instruction the assembler does not know |
| T-1906 | `asm_call.sndl` | A text in assembly calls nothing |
| T-3212 | `asm_extern_none.sndl` | A routine with no convention outside the runtime |
| T-1907 | `asm_feature.sndl` | An instruction that not every processor has |
| T-1904 | `asm_kept_register.sndl` | A register that the convention keeps is changed |
| T-1911 | `asm_loop_push.sndl` | A loop in assembly pushes, and the stack moves in each round |
| T-1908 | `asm_no_end.sndl` | The text goes on past its end |
| T-1905 | `asm_stack.sndl` | The stack is not where it was at a ret |
| T-1903 | `asm_unknown.sndl` | An instruction that the assembler does not know |
| T-1910 | `asm_ways.sndl` | One way out of a text in assembly loads a register, and one does not |
| T-879 | `assert_exclamation.sndl` | `assert !ok`, as other languages write it |
| T-843 | `assert_orelse_value.sndl` | A value after `orelse` on an `assert`, which is dropped |
| T-895 | `assign_tuple.sndl` | An assignment to a tuple, or to the result of a call |
| T-3001 | `become_after_resume.sndl` | A `become` in a clause that calls `resume` |
| T-423 | `become_in_block.sndl` | A `become` in a block given to a function |
| T-319 | `become_lends_local.sndl` | `become f(&c)` where `c` is a local of the current function |
| T-422 | `become_lends_var.sndl` | `become f(!x)` where `x` is a `var` of the current function |
| T-1151 | `become_orelse.sndl` | A `become` with an `orelse` on its call |
| T-1152 | `become_other_exit.sndl` | `become` takes no exit the function does not have |
| T-240 | `become_with_defer.sndl` | A `become` while a `defer` is pending |
| T-425 | `become_with_provider.sndl` | A `become` under a `with` installed in the same function |
| T-424 | `become_with_use.sndl` | A `become` while a `use` is pending |
| T-813 | `block_exit_no_rest.sndl` | A block that takes an exit, given to a parameter whose type names neither that exit nor a rest `..R`, called under a `handle` that keeps `resume` |
| T-1508 | `bool_is_no_number.sndl` | `Bool` is no number |
| T-1153 | `borrow_as_exit.sndl` | A borrow leaves as the value of an exit |
| T-1363 | `borrow_holds_place.sndl` | The place of a borrow with a name gets no new value, does not move and is not passed in-out while the name is still used |
| T-1154 | `borrow_in_kept.sndl` | A kept function captures a borrow |
| T-227 | `borrow_in_spawn.sndl` | A borrow captured by a spawned task |
| T-1716 | `borrow_result_in_out.sndl` | The borrow a call gave, and its place in-out, in one call |
| T-1709 | `borrow_result_local.sndl` | A function gives back a borrow of its own local |
| T-1711 | `borrow_result_made.sndl` | A function gives back a new value as a borrow, with `return` |
| T-1717 | `borrow_result_no_name.sndl` | A name for a borrow of a value that has none |
| T-1710 | `borrow_result_owned.sndl` | A function gives back a borrow of a parameter that it owns |
| T-1714 | `borrow_result_owner.sndl` | A borrow that a call gives back is given on as the value |
| T-1712 | `borrow_result_stored.sndl` | A place changes while the borrow a call gave is used |
| T-1715 | `borrow_result_twice.sndl` | The borrow a call gave, and what it is made from, in one call |
| T-1713 | `borrow_result_var.sndl` | A borrow that a call gives back goes into a `var` |
| T-869 | `borrow_with_a_name.sndl` | A borrow of an object is bound to a `var` |
| T-1155 | `brace_first_statement.sndl` | A statement on the line of a brace whose block goes on below |
| T-1338 | `break_in_kept_block.sndl` | A block that is kept may run when the loop is over, so no `break` leaves that |
| T-1119 | `break_no_loop.sndl` | A `break` with no loop around it |
| T-1414 | `bytes_for_slice.sndl` | `Bytes` where a slice is expected, at a parameter that is not the first: a slice is taken from an array |
| T-1416 | `bytes_for_slice_store.sndl` | `Bytes` where a function stores through a slice |
| T-1156 | `bytes_not_ascii.sndl` | A letter outside ASCII in a bytes literal |
| T-3013 | `call_clause_form.sndl` | The clause `call` of a `handle` with no effect in the type of its parameter |
| T-3016 | `call_clause_no_provider.sndl` | `c.pass()` in the clause `call` of a `handle` makes the call again around it, where nothing provides the effect |
| T-3015 | `call_clause_second.sndl` | A `handle` with two clauses `call` |
| T-3017 | `call_clause_task.sndl` | An operation in a branch of `par`, in the block of a `handle` with the clause `call`: the handler stays in its task, as with a clause of the operation's own |
| T-3012 | `call_clause_twice.sndl` | The clause `call` of a `handle` resumes its block twice |
| T-3011 | `call_clause_unique.sndl` | The clause `call` of a `handle` would answer an operation that gives a resource: a `Call` holds plain values only |
| T-3014 | `call_clause_variable.sndl` | The clause `call` of a `handle` for a type variable |
| T-3025 | `call_compare_generic.sndl` | Two calls compared in a function generic in the effect, which writes no need for it |
| T-1157 | `call_no_prelude/` | `*` from a module of another package with no prelude |
| T-1158 | `call_not_imported/` | A function of another module is imported before a dot call |
| T-1159 | `call_private/` | A private function is not found through the type from outside |
| T-1431 | `call_same_place.sndl` | A lambda or a local function of a call does not use the place that the call holds, a part of it or what holds it |
| T-3020 | `call_set_beside.sndl` | A clause for one operation beside the clause `call` for a rest |
| T-3019 | `call_set_no_given.sndl` | The clause `call` for a rest in a function that does not write `needs Effect<..R>` |
| T-3024 | `call_set_pass_rest.sndl` | `c.pass()` of a call of a rest in a public function that does not write `needs ..R` |
| T-3021 | `call_set_reply.sndl` | The clause `call` for a rest resumes with the answer of one effect |
| T-3022 | `call_set_unique.sndl` | A rest whose calls are taken as values is filled with an effect that has an operation with a unique value |
| T-3023 | `call_set_variable.sndl` | A call of a set of effects given for the type variable of a function, which stands for one effect |
| T-944 | `capture_case_missing.sndl` | A `match` of a captured value has no arm for an exit |
| T-1160 | `captured_case_built.sndl` | A case of a captured value is not built by hand |
| T-1161 | `case_name_small.sndl` | A case whose name starts with a small letter |
| T-280 | `case_number_range.sndl` | A case whose number does not fit the backing type |
| T-279 | `case_number_twice.sndl` | Two cases of a data type with one number |
| T-522 | `case_path_wrong.sndl` | What stands before a case in a pattern is its type or its module |
| T-762 | `cases_missing.sndl` | A test with parameters and no values for them |
| T-763 | `cases_no_parameter.sndl` | `@cases` on a test with no parameters |
| T-1162 | `cases_no_row.sndl` | A `@cases` with no row |
| T-761 | `cases_row_type.sndl` | A row that does not fit the parameters |
| T-764 | `cases_rows_and_from.sndl` | Rows and `from:` in one `@cases` |
| T-1115 | `change_of_let.sndl` | A dot call that changes its receiver, on a `let` |
| T-1612 | `channel_item_moved.sndl` | An item is moved by `send` |
| T-1613 | `channel_of_pinned.sndl` | A channel carries no pinned value |
| T-1614 | `channel_of_resources.sndl` | Only a channel that a scope makes carries a resource |
| T-1615 | `channel_try_send_unique.sndl` | `trySend` takes a plain item, which it can leave with the sender |
| T-812 | `choose_in_a_for.sndl` | A `choose` in the body of a `for` over a generator that waits with a `use` pending |
| T-1163 | `cint_for_int.sndl` | `CInt` and `Int` are two types |
| T-856 | `clause_gives_fn_over_state.sndl` | A clause gives a plain function over the `var` of its object |
| T-855 | `clause_gives_object.sndl` | A clause gives away an object that it captured, so two calls give two owners |
| T-894 | `clause_in_out.sndl` | A clause marks a parameter `!` |
| T-605 | `clause_of_generic_effect.sndl` | A clause of a generic effect that uses its parameter as another type than its block gives |
| T-1324 | `clause_twice.sndl` | Two clauses for one observation of an object |
| T-1633 | `close_needs_effect.sndl` | The end of a `use` counts as a call of `close`: the function that may close a value needs what its `close` needs |
| T-584 | `codec_alias_taken.sndl` | An `@alias` that is the name of another field |
| T-585 | `codec_flatten_number.sndl` | `@flatten` on a field that is not written as fields |
| T-586 | `codec_flatten_unnamed.sndl` | `@flatten` on a field with no name |
| T-503 | `codec_key_fields.sndl` | `derives CodecKey` on a type whose cases have fields |
| T-501 | `codec_map_key.sndl` | A map in a derived `Codec` whose key has no text |
| T-502 | `codec_strict_rest.sndl` | A type marked `@strict` with a field marked `@rest` |
| T-583 | `codec_tag_field.sndl` | A case with a field written as the key of `@tag` |
| T-581 | `codec_tag_record.sndl` | `@tag` on a record |
| T-582 | `codec_tag_unnamed.sndl` | `@tag` with one key on a case whose field has no name |
| T-2700 | `comptime_bug.sndl` | A bug that leaves a `comptime` block |
| T-2701 | `comptime_callback.sndl` | A `comptime` block that asks for the address C would call |
| T-2702 | `comptime_cycle.sndl` | A `comptime` block that needs its own value |
| T-2703 | `comptime_exit.sndl` | An exit that leaves a `comptime` block |
| T-2704 | `comptime_limit.sndl` | A `comptime` block that never ends |
| T-2705 | `comptime_parts.sndl` | A value of more parts than `@limit(parts:)` allows |
| T-3470 | `comptime_pattern.sndl` | A pattern with a mistake, read at compile time: as a module value, and inside a function that has no exit |
| T-2706 | `comptime_random.sndl` | A `comptime` block that draws a random number |
| T-2710 | `comptime_refinement.sndl` | Constants of a refinement, computed or not, that do not fit, and one with no value |
| T-2712 | `comptime_shape_two.sndl` | A `comptime` block that reads the shape of two types, or of a type that is not there |
| T-2707 | `comptime_shared.sndl` | A `comptime` value that holds a `Shared` cell |
| T-2708 | `comptime_steps.sndl` | A block that passes the steps of `@limit(steps:)` |
| T-2709 | `comptime_system.sndl` | A `comptime` block that prints |
| T-2711 | `comptime_two_when.sndl` | Two declarations under `@when` that both hold for the build |
| T-3495 | `condition_constant.sndl` | A constant that does not hold for the condition of its parameter |
| T-3496 | `condition_constant_default.sndl` | A constant default that does not hold for the condition of its parameter, and one of a `comptime` block |
| T-1164 | `const_case_mixed.sndl` | A case in a type makes two types |
| T-1165 | `const_default_of_field.sndl` | The default of a field does not see a `const` |
| T-891 | `copy_in_list_no_handler.sndl` | A function gives back one of the kept continuations of a list, and it is resumed with no handler of its effect around |
| T-890 | `copy_with_no_handler.sndl` | A copy of `resume` is resumed in a clause with no handler of its effect around |
| T-3449 | `debug_print_changes.sndl` | A debugPrint on a line of its own may not change a variable |
| T-3450 | `debug_print_effect.sndl` | A debugPrint on a line of its own may not need an effect, and no exit may leave its argument |
| T-3451 | `debug_print_takes.sndl` | A debugPrint on a line of its own may not take a resource over |
| T-964 | `default_effect_other_module/` | A default of a function of another module performs an operation at the call, which nothing handles |
| T-1117 | `defer_break.sndl` | A `break` in a `defer` for the loop around it |
| T-1166 | `defer_in_search.sndl` | A `defer` in a search block |
| T-1116 | `defer_return.sndl` | A `return` in a `defer` |
| T-1167 | `derive_field_left.sndl` | A derive that leaves a field in a text |
| T-318 | `derive_rejects.sndl` | A derive that rejects the type that derives it |
| T-1168 | `derive_two.sndl` | An interface has at most one `derive` |
| T-814 | `derives_refinement.sndl` | `derives` on a refinement type |
| T-1169 | `direction_control.sndl` | A hidden direction control in a text |
| T-1170 | `doc_example_empty.sndl` | An `@example` with no code |
| T-1171 | `doc_example_same_line.sndl` | An `@example` with its code on the same line |
| T-706 | `doc_example_text.sndl` | A line under `@example` that is not indented |
| T-701 | `doc_exit_unknown.sndl` | An `@exit` that the function cannot take: its exits are worked out |
| T-707 | `doc_field_as_param.sndl` | A field of a record documented with `@param` |
| T-1172 | `doc_link_parameter.sndl` | A doc link to a parameter, which is no declaration |
| T-705 | `doc_link_unknown.sndl` | A link to a name that is not seen where the comment stands |
| T-702 | `doc_needs_unknown.sndl` | A `@needs` with an effect that the function does not need |
| T-708 | `doc_on_import.sndl` | A doc comment above an import |
| T-700 | `doc_param_unknown.sndl` | A `@param` that names no parameter |
| T-703 | `doc_returns_nothing.sndl` | `@returns` on a function that gives no value |
| T-710 | `doc_tag_argument.sndl` | A tag without the name it needs |
| T-709 | `doc_tag_no_text.sndl` | An annotation for doc comments that does not take the text |
| T-704 | `doc_tag_twice.sndl` | Two `@param` tags for one parameter |
| T-1173 | `dot_function_alone.sndl` | A dot function where no function type is expected |
| T-1174 | `dot_function_count.sndl` | A dot function where two parameters are expected |
| T-3032 | `dots_before_effect.sndl` | An effect after two dots in the argument of a type |
| T-225 | `dropped_value.sndl` | A call whose value is dropped without `let _ =` |
| T-1708 | `each_walked_twice.sndl` | A value with an `Each` is walked twice |
| T-3462 | `effect_call_no_fallback/` | A match on a call of another package's effect that has no fallback |
| T-232 | `effect_not_in_needs.sndl` | A public function that uses an effect its `needs` clause does not list |
| T-1175 | `effect_unique.sndl` | An effect is never marked `unique` |
| T-524 | `effect_value_no_needs.sndl` | The name of an effect read as a value needs the effect |
| T-1176 | `either_no_import.sndl` | An `either` with no import of `Search` |
| T-230 | `exit_in_cleanup.sndl` | A named exit that leaves cleanup code |
| T-975 | `exit_in_lambda_type.sndl` | A lambda that leaves by `exit k`, given to a function type that does not name `k` |
| T-349 | `exit_named_bug.sndl` | An exit named `bug` |
| T-1177 | `exit_named_done.sndl` | An exit named `done` |
| T-231 | `exit_not_in_signature.sndl` | A public function with an exit its signature does not list |
| T-1101 | `exit_value_missing.sndl` | An exit that carries a value is left with none |
| T-833 | `field_default_type.sndl` | The default of a field does not have the type of the field |
| T-233 | `field_named_function.sndl` | A function with the name of a field of its first parameter's type |
| T-1178 | `field_named_reserved.sndl` | A field with a reserved word as its name |
| T-1328 | `file_when_name.sndl` | The condition of `@file:when` asks for the system or the processor only |
| T-1621 | `finish_close_by_name/` | Only the module of a type marked `@finish` calls its `close` by name |
| T-1617 | `finish_forgotten.sndl` | A value that must be finished is finished on each normal way |
| T-1618 | `finish_generic.sndl` | A `pinned T` may stand for a value that must be finished, so a generic function passes it on |
| T-1619 | `finish_holder.sndl` | What holds a value that must be finished is marked `@finish` too, and so is a resource type only |
| T-1620 | `finish_plain_type.sndl` | `@finish` marks a resource type |
| T-990 | `fn_items_untyped.sndl` | A list with no type written, of functions that need an effect |
| T-973 | `fn_of_if_untyped.sndl` | A `let` with no type written, whose value is an `if` of two functions, one with an exit |
| T-989 | `fn_types_in_list.sndl` | A list of functions that need an effect, given where a list of functions with none is expected |
| T-3493 | `for_gives_close_needs.sndl` | A `for` that is given its items may close those that are left, so its function needs what their `close` needs |
| T-3492 | `for_gives_dropped.sndl` | The body of a `for` that is given its items drops one |
| T-3498 | `for_gives_multishot.sndl` | A `@multishot` operation does not run in a `for` that gives items away |
| T-3494 | `for_gives_no_name.sndl` | A `for` or a clause that owns an item gives each resource a name |
| T-1179 | `for_pattern_fails.sndl` | The pattern of a `for` that can fail |
| T-1139 | `foreign_exit.sndl` | A foreign function that writes an exit |
| T-1180 | `format_digits_kind.sndl` | A format specifier with digits and the kind `x` |
| T-1142 | `format_float_hex.sndl` | The specifier `x` on a float |
| T-490 | `format_kind.sndl` | A specifier of a kind that the type has no function for |
| T-1011 | `forward_gap.sndl` | ..inner of a narrower type leaves an observation without a clause |
| T-1012 | `forward_other_signature.sndl` | ..inner does not forward an observation of another signature |
| T-1181 | `function_name_capital.sndl` | A function whose name starts with a capital |
| T-350 | `function_named_like_op.sndl` | A function for a borrowed list named like an operation of `Seq` |
| T-727 | `function_no_parentheses.sndl` | A function with no parentheses |
| T-3514 | `function_type_argument.sndl` | A function type with no `keep` fills a type variable of `Code` only |
| T-1182 | `functions_later_parameter.sndl` | Two functions of one name differ in the second parameter only |
| T-1183 | `generic_calls_one_type.sndl` | Generic code calls a function declared for one type |
| T-1326 | `given_clause_twice.sndl` | Two clauses for one operation in a given |
| T-892 | `given_item_type.sndl` | A list of Int is given where a sequence of Float is needed |
| T-247 | `given_not_fixed.sndl` | A call that needs a given and has nothing to fix the type |
| T-239 | `given_uses_effect.sndl` | A clause of a given that calls an effect operation |
| T-1630 | `guard_takes.sndl` | The guard of an arm moves nothing: when it is false, the arms below match the value |
| T-1325 | `handle_clause_twice.sndl` | Two clauses for one operation in a `handle` |
| T-1111 | `handle_leaves_operation.sndl` | A `handle` leaves out an operation that no other handler takes |
| T-831 | `handler_of_far_task.sndl` | A handler around a call of a function whose branches perform its operation |
| T-832 | `handler_of_parmap.sndl` | A handler around a `parMap` whose function performs its operation |
| T-667 | `handler_other_task.sndl` | A handler stays in its task: an operation in a branch does not reach the one around `par` |
| T-680 | `handler_two_types.sndl` | One clause for an operation that the block performs at two types |
| T-1738 | `held_place_more_ways.sndl` | A place that a borrow with a name holds is not changed where the borrow is used after by a way that is easy to miss: after a loop that may run no round, by a lambda that runs again, by a `defer`, or by the generator that a `for` walks |
| T-997 | `held_rest_of_result.sndl` | A function that a parameter gives leaves by a rest that the result does not write |
| T-980 | `held_rest_unwritten.sndl` | A function inside a list leaves by a rest that the result does not write |
| T-505 | `import_case_alone.sndl` | An import of an operation without its effect |
| T-1023 | `import_missing_hint.sndl` | A function of a module that is not imported: the message names the module |
| T-1138 | `import_name_twice.sndl` | Two imports that bring one name for two functions |
| T-345 | `import_same_prefix/` | Two imports with the same prefix |
| T-504 | `import_unknown_name.sndl` | An import of a name the module does not declare |
| T-881 | `in_out_and_lent.sndl` | A call that is passed a list in-out is also lent a slice of it |
| T-885 | `in_out_and_named_function.sndl` | A function given by its name uses a variable that is passed in-out to the same call |
| T-878 | `in_out_function_type.sndl` | A function whose parameter is in-out where a plain one is expected |
| T-1185 | `in_out_in_kept.sndl` | A kept function captures an in-out parameter |
| T-1186 | `in_out_into_rest.sndl` | A rest parameter takes no variable by `!` |
| T-842 | `in_out_no_mark.sndl` | A call that leaves out the `!` of an in-out argument |
| T-875 | `in_out_no_place.sndl` | An in-out argument that is no `var` |
| T-1427 | `in_out_place_twice.sndl` | One field is not passed in-out twice in one call, nor a list with one of its items |
| T-888 | `in_out_to_its_user.sndl` | A list is passed in-out to a local function that uses it by its name |
| T-882 | `in_out_twice.sndl` | A variable is passed in-out twice in one call |
| T-1365 | `index_keeps_collection.sndl` | The operation of `Index` is lent its collection, and cannot keep it |
| T-1719 | `index_makes_borrow.sndl` | An `Index` that lends a value it makes |
| T-383 | `inline_and_noinline.sndl` | `@inline` and `@noinline` on one function |
| T-384 | `inline_calls_itself.sndl` | An `@inline` function that calls itself |
| T-507 | `inline_in_out.sndl` | An `@inline` function with an in-out parameter |
| T-509 | `inline_local.sndl` | `@inline` on a local function |
| T-1187 | `inline_object.sndl` | An `@inline` function that gives an object |
| T-1188 | `inline_rest.sndl` | An `@inline` function with a rest of exits |
| T-508 | `inline_with_defer.sndl` | An `@inline` function whose body has a `defer` |
| T-506 | `inline_with_lambda.sndl` | An `@inline` function whose body has a lambda |
| T-914 | `inout_item_no_store.sndl` | An item of a library type with no given of `IndexStore` is lent in-out |
| T-1189 | `inplace_captured.sndl` | A kept function captures an `@inplace` variable, which is used after |
| T-3471 | `inplace_on_fn.sndl` | `@inplace` on a function, which it says nothing about |
| T-909 | `inplace_second.sndl` | A value of a variable marked `@inplace` is kept a second time |
| T-1190 | `insertion_empty.sndl` | An empty insertion |
| T-722 | `insertion_only_string.sndl` | An insertion that holds only a string |
| T-3425 | `item_moved_by_index.sndl` | An item that is not plain moves out of an array by its index |
| T-1000 | `jump_out_of_operation.sndl` | A block given to an operation leaves by no `return` where the operation has only the needs of the block |
| T-1605 | `kept_captures_pinned.sndl` | A kept function captures no pinned value |
| T-850 | `kept_fn_assigns_var.sndl` | A kept function that only assigns a `var` captures it |
| T-971 | `kept_function_needs.sndl` | What a function that an object keeps needs is needed where the object is made |
| T-821 | `kept_local_fn_var.sndl` | A local function that changes a `var` is returned as a plain function |
| T-1191 | `kept_resume_borrow.sndl` | A handled block that is a borrow, and its clause keeps `resume` |
| T-1192 | `kept_resume_lends.sndl` | A handled block lends an object of outside, and its clause keeps `resume` |
| T-1193 | `kept_resume_var.sndl` | A block reads a `var` of outside, and its clause keeps `resume` |
| T-1194 | `key_path_join.sndl` | Two key paths whose types do not chain |
| T-3455 | `key_path_tuple_item.sndl` | A dot function names an item that the tuple does not have |
| T-1195 | `lambda_count.sndl` | A lambda with one parameter too many |
| T-865 | `lambda_uses_lent.sndl` | A lambda of a call uses the object that the call is lent |
| T-2715 | `law_in_out.sndl` | A law with an in-out parameter |
| T-2716 | `law_named_as_operation.sndl` | A law with the name of an operation |
| T-395 | `law_needs_effect.sndl` | A law that needs an effect |
| T-2717 | `law_needs_order.sndl` | A law uses `<` and its interface has no `Ord` |
| T-397 | `law_not_a_condition.sndl` | A law whose body is no `Bool` |
| T-1196 | `law_replaced_by_given.sndl` | A given does not write a law |
| T-396 | `law_takes_exit.sndl` | A law that takes an exit |
| T-2714 | `law_with_default.sndl` | A law with a default for a parameter |
| T-998 | `lazy_rest_unwritten.sndl` | What a lazy value does leaves by a rest that the private function which reads it does not write |
| T-863 | `lent_to_its_user.sndl` | A local function uses an object, and is lent the same one |
| T-853 | `lent_twice_two_loops.sndl` | The elements of two loops over one list are lent in one call |
| T-1413 | `list_for_slice.sndl` | A list of small numbers where a slice is expected, at a parameter that is not the first: only an array of them holds them packed |
| T-1415 | `list_for_slice_store.sndl` | A list is lent to a function that stores through its slice: the store would change a value that another name holds too |
| T-3426 | `list_joined_used_after.sndl` | A list of unique items is used after a `+` took it |
| T-1379 | `list_no_storing_slice.sndl` | A slice that stores into a list is taken from a list that no variable holds |
| T-1736 | `list_of_c_numbers.sndl` | A list of a small number of C or of data with C's layout does not lend as a slice, and nor does a part of one: foreign code would read other numbers |
| T-1377 | `list_part_where_list.sndl` | `&xs[a..b]` of a list is a slice, and does not pass where a list is asked |
| T-1197 | `list_pattern_text.sndl` | A list pattern for a text |
| T-1737 | `list_ptr.sndl` | A list has no address for C, whatever it holds: it is a value, and C could change it |
| T-382 | `list_read_moves_item.sndl` | The block of a list's `read` moves out the element it borrows |
| T-1730 | `list_slice_run_twice.sndl` | A slice that stores into a list is held where a `@multishot` operation runs |
| T-1378 | `list_small_no_slice.sndl` | A list of small numbers does not lend as a slice: it holds a word for each item, and an array holds them packed |
| T-1728 | `list_stored_and_lent.sndl` | A call stores into a list through a slice, and is given the list a second time |
| T-1376 | `list_stored_beside_part.sndl` | A list is stored into while a part of it, lent as a slice with a name, is still used |
| T-682 | `list_two_rests.sndl` | A list pattern with two rests |
| T-1729 | `list_used_while_stored.sndl` | A list is used while a slice that stores into it has a name that is still used |
| T-1198 | `literal_minus_unsigned.sndl` | A negative literal for an unsigned type |
| T-1199 | `literal_no_default.sndl` | A literal with several candidates and none for its default |
| T-245 | `literal_too_big.sndl` | A literal that does not fit its type |
| T-1511 | `literals_need_the_operator.sndl` | A product of literals as a `T` needs `Mul<T, T => T>` |
| T-968 | `local_function_names.sndl` | A named argument of a local function names a parameter of it, once |
| T-234 | `local_hides_import.sndl` | A prefix that a top-level declaration of its name hides |
| T-1402 | `long_lambda_first.sndl` | A lambda over several lines is the last argument |
| T-331 | `main_returns_int.sndl` | `main` returns an `Int` |
| T-1706 | `map_gives_borrow.sndl` | `map` gives back the borrow of a unique object |
| T-1705 | `map_takes_over.sndl` | A function that takes its argument over is given to `map`, which lends |
| T-874 | `mark_as_not.sndl` | The mark `!` where no argument is passed in-out |
| T-3417 | `mask_cast_size.sndl` | A mask cast to wider lanes |
| T-228 | `match_missing_case.sndl` | A `match` that misses a case |
| T-3481 | `match_only_reads.sndl` | `match x` takes what its pattern names, also where `x` is a name of a `use`: an arm that only reads matches `&x` |
| T-1626 | `match_takes_half.sndl` | An arm that takes one resource of a pattern takes them all, also where the value has a name of a `use` |
| T-3524 | `matrix_name_twice.sndl` | A parameter that `@matrix` names twice |
| T-3519 | `matrix_no_list.sndl` | A parameter that `@matrix` gives no list |
| T-3518 | `matrix_no_parameter.sndl` | A list of `@matrix` that names no parameter |
| T-3525 | `matrix_sees_parameter.sndl` | A list of `@matrix` that names another parameter |
| T-3523 | `matrix_twice.sndl` | A second `@matrix` on a test |
| T-3517 | `matrix_unless_alone.sndl` | `@unless` on a test with no `@matrix` |
| T-3520 | `matrix_wrong_type.sndl` | A list of `@matrix` of another type than its parameter |
| T-637 | `member_need_missing.sndl` | A clause cannot show a value of the member's own type variable without a need |
| T-235 | `minus_power.sndl` | A unary minus directly on the base of `**` |
| T-246 | `missing_provider.sndl` | A `main` that calls code whose effect has no provider |
| T-724 | `modifier_no_meaning.sndl` | A modifier where it has no meaning |
| T-725 | `modifier_twice.sndl` | A modifier written twice |
| T-355 | `module_doc_in_src/` | A `//!` in a file directly in `src/`, the module with no name |
| T-354 | `module_doc_other_file/` | The file named after the module, with the module's doc comment |
| T-3005 | `multishot_lent_value.sndl` | A value with no name that holds a kept continuation, lent to a function that performs a `@multishot` operation |
| T-3483 | `multishot_not_plain.sndl` | Nothing that is not plain is held where a `@multishot` operation runs, when it is used afterwards or must be closed |
| T-3003 | `multishot_once_function.sndl` | A function that runs once, held where a `@multishot` operation runs |
| T-3008 | `multishot_once_function_guard.sndl` | A function that runs once, called in an arm below a guard that performs a `@multishot` operation: a guard that fails goes on to that arm |
| T-3007 | `multishot_once_function_loop.sndl` | A function that runs once, called in a loop before a `@multishot` operation of the same loop: the next round calls it after the operation |
| T-3009 | `multishot_once_function_round.sndl` | A function that runs once, called in another arm than a `@multishot` operation, in a loop: the next round reaches that arm after the operation |
| T-3004 | `multishot_walked_list.sndl` | A list with no name that holds kept continuations, walked where a `@multishot` operation runs |
| T-357 | `named_first_two_ways.sndl` | A call whose named arguments name the first parameter of two functions of one name |
| T-987 | `named_fn_exit.sndl` | A function that can leave by an exit, given by its name to a `keep` type that does not name the exit |
| T-988 | `named_fn_field.sndl` | A function that needs an effect, given by its name to the field of a record whose type does not name the effect |
| T-986 | `named_fn_needs.sndl` | A function that needs an effect, given by its name to a `keep` type that does not name the effect |
| T-374 | `named_given_field_no_derive.sndl` | A name on a field of a type that derives nothing the name gives |
| T-372 | `named_given_gives_nothing.sndl` | A name on a type for which it declares no given |
| T-1333 | `named_given_idle_in_call.sndl` | A name in a call that gives none of what the function needs |
| T-375 | `named_given_one_set.sndl` | One type variable takes a type with a name and the type without it |
| T-373 | `named_given_requires.sndl` | A named `Ord` with no `Eq` of the same name |
| T-376 | `named_given_set_no_ord.sndl` | A name with no `Ord` on the item of a set |
| T-1200 | `named_given_twice.sndl` | Two givens of one interface and one name for one type |
| T-371 | `named_given_type_differs.sndl` | A list of `Str` where a list of `Str by noCase` is expected |
| T-370 | `named_given_unknown.sndl` | A name after `by` that no named given declares |
| T-1201 | `neutral_with_no_type.sndl` | `neutral()` needs a type from its place |
| T-1019 | `number_in_branch_range.sndl` | A number in a branch does not fit the type the place asks for |
| T-1020 | `number_past_int.sndl` | A number with no other type is an `Int`, and must fit it |
| T-567 | `number_type_called.sndl` | A number type called as a function |
| T-1606 | `object_captures_pinned.sndl` | An object holds a pinned value when its type is marked `@pinned` |
| T-1406 | `object_taken_over_used.sndl` | An observation that names `self` moves its object |
| T-1145 | `obsolete_type_error/` | A use of a type marked obsolete with `error: true` |
| T-1143 | `omit_no_option.sndl` | `@omit` on a field that is no `Option` |
| T-293 | `on_nothing_to_handle.sndl` | An `on` clause for an exit the expression cannot take |
| T-242 | `on_two_types.sndl` | One `on` clause that binds the value of two exits of one name and different types |
| T-1202 | `opaque_mixed.sndl` | Two opaque types over one representation |
| T-729 | `open_data_no_fallback/` | A match with no fallback on the open data of another package |
| T-3463 | `open_record_by_place/` | A pattern by place on the open record of another package |
| T-3461 | `open_record_no_rest/` | A pattern that names every field of the open record of another package and has no rest |
| T-679 | `open_type.sndl` | Nothing fixes the type of a name: the exit comes from the lines after the call |
| T-1408 | `operation_and_core_function/` | An operation of an imported effect with the name of a function of core, where both fit the call |
| T-877 | `operation_in_out.sndl` | An operation declares an in-out parameter |
| T-999 | `operation_need_in_result.sndl` | An operation given by its name brings its need into the rest of a result |
| T-1400 | `operation_needs_effect.sndl` | The `needs` of an operation holds givens, and no effect |
| T-1121 | `operations_clash.sndl` | A bare call that operations of two effects fit |
| T-244 | `ord_without_eq.sndl` | `derives Ord` on a type with no `Eq` |
| T-292 | `orelse_nothing_to_handle.sndl` | An `orelse` after an expression that can take no exit |
| T-238 | `overlapping_givens.sndl` | Two givens that could match one type |
| T-1022 | `overload_slices.sndl` | Two functions of one name over slices of two item types |
| T-625 | `pack_and_rest.sndl` | One variable as a pack of types and as a rest of effects |
| T-626 | `pack_taken_apart.sndl` | A pack is passed on whole, never one of its values |
| T-858 | `par_alias_fn.sndl` | An alias names the type of a borrowed function, and two branches call it |
| T-790 | `par_changes_var.sndl` | A branch of `par` changes a `var` from outside |
| T-791 | `par_changes_var_in_fn.sndl` | A branch of `par` calls a local function that changes a `var` |
| T-829 | `par_chosen_fn.sndl` | Two branches call a function that an `if` chose, and it changes a `var` |
| T-860 | `par_element_and_list.sndl` | One branch uses an element of a loop, and another the list |
| T-861 | `par_lambda_param.sndl` | The parameter of a lambda may be the object that the lambda uses too |
| T-792 | `par_lent_fn.sndl` | A borrowed function parameter used in a branch of `par` |
| T-857 | `par_local_fns_one_name.sndl` | Two local functions have one name, and a branch calls the outer one, which changes a `var` |
| T-852 | `par_named_fn_object.sndl` | Two branches reach one object, one of them through a lambda with a name |
| T-867 | `par_one_slice.sndl` | Two branches change one slice |
| T-862 | `par_self_and_state.sndl` | One branch of a clause calls its own object, and another uses what the object holds |
| T-1374 | `par_slice_store_and_read.sndl` | One branch stores through a slice, and another reads a slice of the same array |
| T-866 | `par_slices_overlap.sndl` | Two slices of one array overlap, and two branches change them |
| T-822 | `par_two_branches_object.sndl` | Two branches of `par` use one object that keeps state |
| T-823 | `par_wrapped_fn.sndl` | A branch of `par` calls a borrowed function through a lambda |
| T-1339 | `parameter_pattern_fails.sndl` | A pattern in the place of a parameter must take every value |
| T-1405 | `parentheses_effect.sndl` | A dot call that needs an effect keeps its parentheses, also when the effect is worked out |
| T-1404 | `parentheses_receiver_changes.sndl` | A dot call that changes its receiver keeps its parentheses |
| T-827 | `parmap_local_fn.sndl` | A function given to `parMap` changes a `var` through a local one |
| T-1631 | `part_left_behind.sndl` | What takes one part of a value takes each part that is a resource: a field, and a part of a pattern with no name |
| T-248 | `partial_exits.sndl` | A private function that writes one of its exits and not the other |
| T-2107 | `passed_on_ring/` | Two modules that pass on one name to each other |
| T-2106 | `passed_on_star/` | A module names what it passes on |
| T-2105 | `passed_on_twice/` | A name is passed on once, and not beside a declaration of its own |
| T-477 | `pattern_call_effect.sndl` | A function with an effect in a record pattern |
| T-478 | `pattern_call_uncovered.sndl` | A match whose one arm names a function that has an exit |
| T-1616 | `pattern_drops_resource.sndl` | A resource that a pattern took out is closed or passed on |
| T-1141 | `pattern_insertion.sndl` | A text with an insertion as a pattern |
| T-876 | `pattern_name_assigned.sndl` | A name that a pattern binds is no `var` |
| T-1323 | `pattern_name_twice.sndl` | A name stands twice in one pattern |
| T-363 | `pinned_in_par.sndl` | A pinned value lent into a branch of `par` |
| T-364 | `pinned_in_race.sndl` | A pinned value held by a record, moved into a branch of `race` |
| T-366 | `pinned_in_shared.sndl` | A pinned value stored in a `Shared` |
| T-362 | `pinned_in_spawn.sndl` | A pinned value captured by a spawned task |
| T-780 | `pinned_kept_call.sndl` | A pinned value held in a function across an operation that a clause keeps |
| T-781 | `pinned_kept_lambda.sndl` | A pinned value in a block given to a function that keeps the rest of it |
| T-782 | `pinned_kept_pull.sndl` | A pinned value held across `yield` by a generator that is pulled |
| T-365 | `pinned_on_channel.sndl` | A channel of a pinned type |
| T-377 | `pinned_resource_unique_var.sndl` | A pinned resource fills a type variable marked `unique` |
| T-367 | `pinned_unique_var.sndl` | A pinned type fills a type variable marked `unique` |
| T-379 | `pinned_var_dropped.sndl` | The body of a `pinned T` drops a `T`, which may be a resource |
| T-1203 | `pointer_called.sndl` | A `Ptr` of a function type is called without `unsafe` |
| T-1421 | `program_body_and_main.sndl` | A program file with a body and a `main` |
| T-1360 | `program_body_exit.sndl` | An exit that leaves the body of a program |
| T-1358 | `program_gives_text.sndl` | A program whose last line is a text |
| T-1359 | `program_manifest_late.sndl` | A line of the manifest below the first line of code |
| T-1422 | `program_name_in_function.sndl` | A function beside the body of a program that reads a name of the body |
| T-3034 | `provider_gives_captured.sndl` | A clause of a provider gives away the unique value the object captured, so two holders of the provider would own it |
| T-825 | `provider_keeps_inout.sndl` | A function returns a provider that changes its in-out parameter |
| T-618 | `provider_state_block.sndl` | A provider that keeps state runs a function whose effects are open |
| T-361 | `provider_state_waits.sndl` | A provider that keeps state waits in a clause |
| T-1204 | `ptr_plus.sndl` | There are no operators on a `Ptr` |
| T-1205 | `pub_given.sndl` | A given is always public |
| T-815 | `pull_in_search.sndl` | A generator given to `pull` and held across a `choose` |
| T-3512 | `quoted_code_field.sndl` | Quoted code is not the type of a field |
| T-3513 | `quoted_code_result.sndl` | Quoted code is not the type of a result |
| T-3515 | `quoted_code_stored.sndl` | Quoted code is not stored |
| T-3511 | `quoted_code_value.sndl` | Quoted code is written where it is given |
| T-3522 | `quoted_package_run_time.sndl` | `package.quoted` outside a `comptime` block |
| T-793 | `race_changes_var.sndl` | A branch of `race` changes a `var` from outside |
| T-830 | `race_two_branches_object.sndl` | Two branches of `race` use one object that keeps state |
| T-1206 | `range_assigned.sndl` | A range is no index to store at |
| T-1024 | `range_less.sndl` | A range is not written `0..<n` |
| T-721 | `range_no_end.sndl` | A range with no end outside an index |
| T-568 | `refined_no_argument.sndl` | A refinement type called with no value |
| T-481 | `refinement_constant.sndl` | A computed constant that does not fit its refinement |
| T-482 | `refinement_constant_on.sndl` | `on invalid` on a computed constant of a refinement |
| T-1113 | `refinement_effect.sndl` | The condition of a refinement performs an effect |
| T-1112 | `refinement_exit.sndl` | The condition of a refinement has an exit |
| T-923 | `refinement_given.sndl` | A given of the base that a refinement does not take |
| T-921 | `refinement_literal.sndl` | A literal that does not fit the refinement it is given for |
| T-1207 | `refinement_of_local.sndl` | A local is no constant, so the exit `invalid` stays |
| T-1104 | `reply_exit_wrong_name.sndl` | A mock replies with an exit that the operation does not have |
| T-1103 | `reply_exit_wrong_value.sndl` | A mock replies with an exit whose value has another type |
| T-1107 | `resource_closed_in_loop.sndl` | A resource is closed in a loop that may not run |
| T-1106 | `resource_closed_one_arm.sndl` | A resource is closed in one arm of a `match` |
| T-1105 | `resource_closed_one_way.sndl` | A resource is closed on one way out and not on the other |
| T-1350 | `resource_dropped_by_break.sndl` | A `break` out of a block leaves the resource that the block was given |
| T-1332 | `resource_dropped_by_exit.sndl` | An exit that leaves a block drops the resource the block was given |
| T-1351 | `resource_dropped_by_far_return.sndl` | A `return` in a block inside a block leaves the resource of the outer one |
| T-1329 | `resource_dropped_by_lambda.sndl` | A block that is given a resource as its parameter must close it or pass it on |
| T-1330 | `resource_dropped_by_local_fn.sndl` | A local function that takes a resource over closes it on every way |
| T-1331 | `resource_dropped_no_name.sndl` | A parameter `_` takes a resource over like any other |
| T-1208 | `resource_in_out.sndl` | A resource is not passed in-out |
| T-380 | `resource_list_dropped.sndl` | A list of resources is dropped without being closed |
| T-229 | `resource_not_used.sndl` | A resource that is not bound with `use` |
| T-1628 | `resource_only_lent.sndl` | A resource with no name that is only lent: nothing closes it |
| T-1108 | `resource_open_on_exit.sndl` | An exit leaves a function before it closes its resource |
| T-378 | `resource_unique_var.sndl` | A resource fills a type variable marked `unique` |
| T-3485 | `resource_variable.sndl` | What a type variable marked `resource` does not take, and what the body does not do with its value |
| T-3038 | `rest_alias_exit.sndl` | An alias with a rest for exits: the exit that its use writes is not taken where the function is called |
| T-3039 | `rest_alias_needs.sndl` | An alias with a rest for effects: the effect that its use writes is not provided where the function is called |
| T-1209 | `rest_by_name.sndl` | A rest parameter is not passed by name |
| T-991 | `rest_dropped.sndl` | A public function that calls a parameter with `..R` and writes no `..R` after its result |
| T-3037 | `rest_held_lambda.sndl` | A lambda held in a list needs an effect, and the function that the call gives back is called with no provider |
| T-1137 | `rest_in_out.sndl` | A rest parameter that is in-out |
| T-3036 | `rest_second_argument.sndl` | The second argument that names a rest brings an effect that `main` does not provide; the first one needs nothing |
| T-854 | `result_is_borrow.sndl` | A function that is lent nothing gives a borrow back |
| T-665 | `result_not_kept.sndl` | A function that is given back is kept, so its type says `keep` |
| T-668 | `resume_captured.sndl` | A kept function may not call `resume(v)` |
| T-1110 | `resume_in_loop_unmarked.sndl` | An operation with no `@multishot` is resumed in a loop |
| T-1109 | `resume_twice_unmarked.sndl` | An operation with no `@multishot` is resumed twice |
| T-1210 | `resume_two_values.sndl` | A `resume` with two values |
| T-1337 | `return_in_kept_block.sndl` | A block that is kept may run when its function is over, so no `return` leaves that |
| T-1336 | `return_in_spawn.sndl` | The block of `spawn` runs in another task, so no `return` leaves the function |
| T-674 | `return_no_value.sndl` | A `return` with no value in a lambda that gives one |
| T-1211 | `same_fields_two_types.sndl` | A type with the same fields is another type |
| T-670 | `scope_value.sndl` | A `scope` is a statement, so nothing takes the value of its last line |
| T-389 | `select_arm_types.sndl` | The arms of a `select` give two types |
| T-387 | `select_dropped_item.sndl` | An arm that receives an item and does not name it |
| T-390 | `select_moved_by_operand.sndl` | An operand of one arm moves a value that the body of another uses |
| T-386 | `select_no_wait.sndl` | An arm of `select` that is no wait |
| T-388 | `select_pattern_fails.sndl` | An arm whose pattern can fail |
| T-620 | `self_other_value.sndl` | Another value passed as `self` |
| T-1401 | `set_item_no_ord.sndl` | The item of a `Set` in a signature has an `Ord` |
| T-462 | `shape_no_block.sndl` | `shape<T>` outside a `derive` and a `comptime` block |
| T-1212 | `shared_no_eq.sndl` | `Shared` has no `Eq` |
| T-619 | `shared_update_waits.sndl` | The function given to `update` of a `Shared` waits |
| T-1428 | `slice_array_replaced.sndl` | The array of a slice with a name gets no new value, and is not passed in-out, while the slice is still used |
| T-841 | `slice_for_array.sndl` | A slice where an `Array` or `Bytes` is made or taken |
| T-840 | `slice_for_list.sndl` | A slice where a `List` is expected |
| T-1721 | `slice_in_a_var.sndl` | A slice is bound to a `var` |
| T-872 | `slice_in_list.sndl` | A slice is stored in a list |
| T-870 | `slice_in_spawn.sndl` | A spawned task captures a slice that has a name |
| T-871 | `slice_in_type_variable.sndl` | A slice fills a type variable, and gets a name that nothing follows |
| T-868 | `slice_lent_twice.sndl` | One slice is lent twice in one call |
| T-1372 | `slice_parts_overlap.sndl` | Two parts of one array in one call, one of them stores, and the bounds do not show that they are apart |
| T-1734 | `slice_pattern_kept.sndl` | The rest of a pattern on a slice is a slice too: it holds what the slice is made from, and does not outlive it |
| T-1371 | `slice_reads_marked.sndl` | `!` before a slice that reads makes none that stores |
| T-1368 | `slice_reads_store.sndl` | An item is stored through a slice that reads |
| T-1437 | `slice_reads_to_store.sndl` | A slice that reads is given where one that stores is expected |
| T-1718 | `slice_result_local.sndl` | A function gives back a slice of its own array |
| T-1373 | `slice_store_beside.sndl` | An item of an array is stored while a slice of it with a name is still used |
| T-1369 | `slice_store_no_mark.sndl` | An array goes to a slice that stores with no mark at the call |
| T-873 | `slice_to_generic.sndl` | A slice is given to a generic function, whose body may use it in two branches |
| T-1025 | `some_of_exit.sndl` | A test for `Some` on a call that takes the exit `none` |
| T-1601 | `spawn_captures_resource.sndl` | The block of a task captures no resource: it is handed over |
| T-1602 | `spawn_drops_handed.sndl` | The block of a task owns the resource it was handed |
| T-1603 | `spawn_hands_pinned.sndl` | A pinned value is not handed to a task |
| T-836 | `spawn_inout.sndl` | A spawned task uses an in-out parameter |
| T-835 | `spawn_local_fn_reads.sndl` | A task calls a local function that reads a `var`, while the block around it changes it |
| T-834 | `spawn_local_fn_var.sndl` | A task calls a local function that changes a `var`, and a second task does too |
| T-1604 | `spawn_used_after_handed.sndl` | A value handed to a task has left its owner |
| T-1433 | `start_handler.sndl` | A handler around `start`: the task does not reach it |
| T-1434 | `start_not_owned.sndl` | The task that `start` gives is a resource, and is not dropped |
| T-1435 | `start_pinned.sndl` | A pinned value captured by a started task |
| T-1436 | `start_resource.sndl` | A resource captured by a started task |
| T-1213 | `statement_function_result.sndl` | A statement function gives nothing |
| T-3497 | `step_constant.sndl` | A range with a constant step that is not above zero |
| T-1136 | `step_of_zero.sndl` | A range with a step of zero |
| T-828 | `stored_lambda_var.sndl` | A lambda that changes a `var` is stored in a list, and a task takes the list |
| T-1214 | `sum_of_refinement.sndl` | The sum of a refinement is not that type |
| T-1403 | `tag_unknown.sndl` | A name in the argument of an annotation is a name of the module |
| T-3467 | `template_check_limit.sndl` | The check of a template that never ends |
| T-3469 | `template_check_mark.sndl` | `@checked` on a function that takes no template, with the name of no function, and with functions that are no check: one with an effect, one with a result, one with two parameters |
| T-3466 | `template_check_refuses.sndl` | A template whose fixed parts the check of its function refuses, by an exit and by a bug |
| T-3468 | `template_check_system.sndl` | The check of a template that reads a file |
| T-479 | `template_specifier.sndl` | A format specifier in a template |
| T-3465 | `template_value_no_given.sndl` | A value that the type of a template's values has no given for |
| T-691 | `test_kept_no_handler.sndl` | A kept continuation is resumed in a test with no handler of its effect around |
| T-638 | `test_no_provider.sndl` | A test calls a function whose effect has no provider in the test, also inside `expectBug` |
| T-1215 | `text_indexed.sndl` | No character of a text is read by index |
| T-1216 | `text_line_left.sndl` | A line of a text left of its closing quotes |
| T-566 | `text_no_argument.sndl` | A text made from nothing |
| T-1120 | `text_size.sndl` | A text has no plain `size` |
| T-1217 | `text_stored_into.sndl` | A text takes no assignment to a part |
| T-1218 | `total_calls_module_value.sndl` | A `@total` function calls no function held in a value |
| T-513 | `total_calls_unmarked.sndl` | A `@total` function that calls a public one with no mark |
| T-1219 | `total_for_over_generator.sndl` | A `@total` function does not run a generator |
| T-515 | `total_given_itself.sndl` | A `@total` given whose `less` goes round through a default of `Ord` |
| T-517 | `total_local.sndl` | `@total` on a local function |
| T-1220 | `total_loop.sndl` | A `loop` in a `@total` function |
| T-514 | `total_needs_effect.sndl` | A `@total` function that needs an effect |
| T-511 | `total_not_a_part.sndl` | A `@total` function whose call of itself gets no part of a parameter |
| T-1221 | `total_other_position.sndl` | The part must stand at the position it is taken from |
| T-512 | `total_while.sndl` | A `while` in a private function that a `@total` one calls |
| T-1222 | `total_with_provider.sndl` | A `@total` function installs no provider |
| T-723 | `tuple_of_one.sndl` | A tuple of one element |
| T-1134 | `two_default_providers.sndl` | An effect with two default providers |
| T-1014 | `two_fields_same.sndl` | One call changes a field and is lent the same field |
| T-1407 | `two_modules_one_name/` | A dot call that a generic function of two imported modules fits |
| T-851 | `two_providers_one_var.sndl` | Two providers assign one `var` |
| T-1223 | `two_rests.sndl` | A function takes one rest parameter |
| T-1224 | `type_argument_exits.sndl` | An exit in the type argument of a `List` |
| T-1225 | `type_name_small.sndl` | A type whose name starts with a small letter |
| T-726 | `type_variable_bound.sndl` | A bound on a type variable |
| T-1226 | `type_variable_in_no_parameter.sndl` | A type variable that no argument fixes is written |
| T-1227 | `type_variable_named_type.sndl` | A type variable with the name of a type of the module |
| T-2113 | `type_variable_not_installed.sndl` | A block that needs a type variable runs where nothing installs it |
| T-1228 | `type_variable_not_listed.sndl` | A type variable is written before it is used |
| T-943 | `types_before_dot.sndl` | Types written before the dot of a call on a type |
| T-1140 | `underscore_after_prefix.sndl` | An underscore after the prefix of a number |
| T-1135 | `update_key_twice.sndl` | One literal key twice in an update |
| T-226 | `use_after_move.sndl` | A unique value used after it was moved |
| T-236 | `use_in_search.sndl` | A `use` inside a block that is resumed many times |
| T-844 | `use_no_resource.sndl` | A `use` of a value that holds no resource |
| T-556 | `value_array_refined.sndl` | An empty array where a size above zero is asked |
| T-1229 | `value_as_type.sndl` | A `const` parameter where a type stands |
| T-546 | `value_as_written.sndl` | Two sums of parameters that are written in another order |
| T-1230 | `value_for_option.sndl` | A value does not become an Option by itself |
| T-1231 | `value_in_given_head.sndl` | A given whose head has an expression |
| T-1232 | `value_no_type.sndl` | A `const` parameter with no type |
| T-1233 | `value_not_at_hand.sndl` | A `const` parameter read in a default of a codata type |
| T-548 | `value_not_found.sndl` | A size that no argument fixes |
| T-1234 | `value_not_refined.sndl` | A plain `const` parameter passed where a refined one is asked |
| T-555 | `value_op_param.sndl` | An operation with a `const` parameter of its own |
| T-553 | `value_overflow.sndl` | An expression in a type with no value |
| T-552 | `value_param_type.sndl` | A `const` parameter of a type that has no small values |
| T-551 | `value_refined.sndl` | A value outside the parameter's refinement |
| T-545 | `value_result_mismatch.sndl` | A sum of sizes that is not the size written |
| T-544 | `value_size_mismatch.sndl` | A product of matrices whose sizes do not meet |
| T-549 | `value_type_mixed.sndl` | A type where a value is expected |
| T-547 | `value_unit_mismatch.sndl` | Meters and seconds in one sum |
| T-550 | `value_wrong_type.sndl` | A value of another type than the parameter's |
| T-241 | `var_after_keep.sndl` | A `var` used after it moved into a kept function |
| T-3412 | `vector_call_size.sndl` | A call that makes a vector of five lanes |
| T-3416 | `vector_cast_size.sndl` | A cast to lanes of another size |
| T-3420 | `vector_half_of_16.sndl` | The half of a vector of 16 bytes |
| T-3422 | `vector_ieee_whole.sndl` | An IEEE comparison of whole numbers |
| T-3418 | `vector_lane_index.sndl` | A lane that the vector does not have |
| T-3410 | `vector_lane_type.sndl` | A vector of texts |
| T-3413 | `vector_literal_size.sndl` | A list of two numbers for four lanes |
| T-3414 | `vector_literal_spread.sndl` | A spread in the literal of a vector |
| T-3419 | `vector_load_list.sndl` | Narrow lanes from a list |
| T-3423 | `vector_load_ptr.sndl` | `Simd.loadPtr` with no `unsafe` |
| T-3421 | `vector_order.sndl` | `<` on two vectors |
| T-3415 | `vector_plus_whole.sndl` | `+` on lanes of whole numbers |
| T-3411 | `vector_size.sndl` | A vector of three lanes |
| T-1732 | `view_kept.sndl` | A data type that holds a slice is stored, captured by a task, or outlives what it is made from |
| T-1144 | `view_of_codata.sndl` | A view whose target is a codata type |
| T-1235 | `view_with_effect.sndl` | A view that needs an effect |
| T-1236 | `view_with_exit.sndl` | A view that takes an exit |
| T-623 | `weak_plain_value.sndl` | `weak` takes a `Shared` value: another value has no identity |
| T-1102 | `with_data_type.sndl` | A `with` that names a data type |
| T-1237 | `with_no_fields.sndl` | A `with` whose right side is a value |
| T-1238 | `with_owned_in_search.sndl` | A `with` that closes stands in no such block either |
| T-1239 | `with_plain_value.sndl` | A `with` whose value is no provider |
| T-1353 | `with_type_variable.sndl` | `with` for a type variable cannot install what is no effect |
| T-1707 | `yield_borrow_kept.sndl` | `toList` over a generator that lends |
| T-1100 | `yield_other_type.sndl` | A `yield` of a text under `needs Yield<Int>` |

## Notes

- `lang/tests/syntax/source_crlf.sndl` holds carriage returns and `source_bom.sndl` a byte order mark, on purpose. A tool that rewrites line endings must leave them alone.
- A generator wrote the files of `lang/tests/diff/`. Do not edit them by hand.
- `tests/foreign/` has a binding of zlib with its tests and an app. They need the system's zlib and a target with glibc, so the run of the suite leaves the folder out. `cli/scripts/check-foreign-sample.sh` runs them.
- The libraries of `compiler/`, `std/` and `ext/` have their own tests, and so has the checker: one small program for each of its messages, in `compiler/check/tests/cases.d/`.
