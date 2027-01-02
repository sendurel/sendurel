# sqlite3

SQLite databases: open one, run statements with bound values, read rows, and keep several changes together in a transaction. The library of SQLite is inside the program; the package [libsqlite3](../libsqlite3/README.md) carries it.

```
import ext/sqlite3 { * }
```

```
// package.toml
[dependencies]
"ext/sqlite3" = { version = "0.1",
  grant = ["native", "unsafe"],
  allow = ["Async"] }
```

```
// src/app/app.sndl
import ext/sqlite3 { * }

fn main(): U8 =
  notes("milk") on db(e) =>
    print("failed: {e.message}")
    return 1
  0

fn notes(note: Str) | db: SqliteError
    needs Sqlite, Async, Console =
  use db = sqlite3.open("notes.db")
  db.script(
    "create table if not exists notes (t)")
  use tx = db.begin()
  let _ = db.run(
    "insert into notes values (?)",
    Text(note))
  tx.commit()
  use s = db.prepare(
    "select rowid, t from notes")
  while s.step()
    print("{s.int(0)} {s.text(1)}")
```

- Only native code runs it, since the calls go into C. `sndl eval` and compile time stop at the first one with a bug.
- It is built for Linux now. [libsqlite3](../libsqlite3/README.md) says which targets have a library.

## Values

```
pub data Value =
  | Null
  | Integer(Int)
  | Real(Float)
  | Text(Str)
  | Blob(Bytes)
```

A value of a parameter or of a column is one of the five kinds that SQLite stores.

- **A value is bound.** The SQL has a `?` in its place, and the value travels beside the text. No function of the package puts a value into SQL, so a quote in a text is a character of that text.
- `Null` is SQL's `NULL`.
- An `Integer` has all 64 bits of an `Int`.
- A `Real` that is not a number is stored as `NULL`. That is SQLite's rule.
- A `Text` may hold a zero byte, and comes back whole.
- A name of a table or a column cannot be bound. A program that takes one from outside checks it against the names it knows.

## Where databases are

```
pub effect Sqlite =
  .open(name: Str, mode: Mode = Create,
        busy: Duration = 5.sec): Database
      | db: SqliteError

pub fn files(): Sqlite
pub fn inMemory(): Sqlite
```

`Sqlite` is the effect that opens a database. Its default provider is `files()`, so a program installs nothing.

- `name` is the name of a file, as SQLite takes it. `:memory:` is a database of this one connection that is kept nowhere. A name that begins with `file:` is a URI of SQLite.
- `mode` is `Create`, `ReadWrite` or `ReadOnly`. `Create` reads and writes, and makes the file when it is missing.
- `busy` is how long a call waits for a database that another connection holds. "A busy database" below has the rest.
- **SQLite opens the file itself,** and not through `Fs`. A provider of `Fs` that keeps a program inside one folder does not bound it.

**A test runs in memory.** With `inMemory()` each name is a database in memory.

```
test "a note is kept" {
  with Sqlite = inMemory()
  notes("milk")
  use db = sqlite3.open("notes.db")
  ...
}
```

- A second connection to a name sees the same database, as with a file.
- A database is gone when its last connection closes.
- Two providers share nothing, so two tests with the same name do not meet.

## A connection

```
pub resource codata Database

pub fn run(db: &Database, sql: Str,
    ..values: Value): Int
    | db: SqliteError needs Async
pub fn query(db: &Database, sql: Str,
    ..values: Value): List<List<Value>>
    | db: SqliteError needs Async
pub fn script(db: &Database, sql: Str)
    | db: SqliteError needs Async
pub fn prepare(db: &Database, sql: Str)
    : Statement
    | db: SqliteError needs Async
pub fn changes(db: &Database): Int
pub fn lastId(db: &Database): Int
pub fn inTransaction(db: &Database): Bool
```

- A `Database` is one connection, and a resource: `use` closes it on every way out.
- `run` runs one statement and gives how many rows it added, changed or removed: 0 for a statement that changes no row, as `create table`.
- `query` gives every row of one query, each as the values of its columns.
- `run`, `query` and `prepare` take one statement. Two in one text are an exit, so a text from outside cannot add a second one.
- `script` runs the statements of a text one after the other, as a schema has them. It takes no values.
- `lastId` is the id of the row that the connection added last.
- One task uses a connection at a time. Tasks that work at the same time each open their own.

## A statement

```
pub resource codata Statement =
  .columns: List<Str>
  .parameters: Int
  .bind(..values: Value)
      | db: SqliteError
  .step(): Bool
      | db: SqliteError needs Async
  .value(i: Int): Value
      | db: SqliteError
  .int(i: Int): Int
  .float(i: Int): Float
  .text(i: Int): Str | db: SqliteError
  .bytes(i: Int): Bytes
  .row(): List<Value> | db: SqliteError
  .isNull(i: Int): Bool
  .reset()
  .close()

pub fn rows(s: &Statement)
    | db: SqliteError
    needs Yield<List<Value>>, Async
```

A statement is made ready once and runs many times.

```
use add = db.prepare(
  "insert into notes values (?)")
for n in notes
  add.bind(Text(n))
  let _ = add.step()

use q = db.prepare(
  "select t from notes where rowid > ?")
q.bind(Integer(10))
for r in q.rows()
  print("{r[0]}")
```

- `bind` puts the statement at its start and gives it all its values. Another number of values than `parameters` is an exit.
- `step` goes to the next row, and gives `false` after the last. The statement is then at its start again.
- `value(i)` reads a column by the kind that is stored. `int`, `float`, `text` and `bytes` read it as that type, and SQLite converts: a text `'7'` is 7 as an `int`.
- `row` gives the whole row, as `query` does.
- Columns count from 0.
- `columns` has the names. After a change of the schema, as `alter table`, SQLite makes the statement ready anew at its next step, and the names are those of that step.
- To read where the statement stands on no row, or a column that is not there, is a bug.
- A statement that is not at its end holds a lock on the database. `reset` lets it go, and so does the end of `rows`.
- `use` closes a statement on every way out.
- **A statement and a transaction hold their connection.** Either may be a result, and live longer than the name of its `Database`. The connection is closed with the last of them.

**A text that is not UTF-8.** SQLite stores any bytes as a text. `value` and `text` leave with the exit `db`, with `NotUtf8`, and change nothing. `bytes` reads the bytes as they are.

```
let name = s.text(0) on db(e) =>
  decodeLossy(s.bytes(0))
```

A database may keep its texts in UTF-16. They come as UTF-8 all the same, from `text`, `value` and `bytes`.

## A statement with its values in braces

```
pub opaque data Sql
pub fn text(q: Sql): Str
pub fn values(q: Sql): List<Value>

pub data SqlValue =
  | Bound(Value)
  | Piece(Sql)

pub fn sql(t: TemplateOf<SqlValue>): Sql

pub fn runSql(db: &Database, q: Sql): Int
    | db: SqliteError needs Async
pub fn querySql(db: &Database, q: Sql)
    : List<List<Value>>
    | db: SqliteError needs Async
pub fn prepareSql(db: &Database, q: Sql)
    : Statement
    | db: SqliteError needs Async
```

`sql"..."` is a statement whose values stand in braces. Each value is bound, and the text gets a `?` in its place.

```
let least = 10
let name = "ann"
let rows = db.querySql(sql"""
  select id from users
  where age > {least} and name = {name}
  """)
// the text: ... age > ? and name = ?
// the values: Integer(10), Text("ann")
```

- `runSql`, `querySql` and `prepareSql` do what `run`, `query` and `prepare` do.
- `q.text` and `q.values` are there for a program that writes a statement to a log.
- Each database package has a `sql` of its own, with its own check and values. A program that uses two imports one under another name, as `import ext/sqlite3 { sql as lite }`, and writes `lite"select ..."`.
- Only `sql"..."` makes a `Sql`. So the text of one is text that the program itself wrote, and never text from outside.

**The connection keeps the statement.** `runSql` and `querySql` make a statement ready at its first use, and the connection keeps it until it closes. The next call with the same text binds the new values and runs.

```
for id in ids
  let rows = db.querySql(sql"""
    select name from users
    where id = {id}
    """)
```

- The statement is made ready once, not once for each `id`. A short query by its key takes about half the time.
- A connection keeps 64 statements. A text past those is made ready each time.
- `prepareSql` gives a statement of the caller's own, with its values bound. The connection does not keep it.

**A piece of SQL in braces.** A `Sql` in braces is no value: its text goes into the text, and its values among the values.

```
let columns = comptime { sql"id, name" }

fn older(than: Int): Sql =
  sql"age > {than}"

let q = sql"""
  select {columns} from users
  where {older(30)} and city = {city}
  """
// select id, name from users
// where age > ? and city = ?
// the values: Integer(30), Text(city)
```

- A piece is checked as every `sql"..."` is, so it is text of the program too. A `Str` in braces is always a value, and never a piece.
- A piece that is always the same is a module constant in a `comptime` block. Source that a program generates writes its pieces as `sql"..."` as well.
- A piece may hold pieces.
- A piece goes in as text with a blank on each side, so it never grows together with what stands beside it. It gets no brackets. A condition that holds an `or` gets its own: `sql"(a = 1 or b = 2)"`.
- A text may not end inside a `--` comment, since as a piece it would hide the rest of the line it goes into.
- An empty piece, `sql""`, is refused, since the check takes it for a statement with nothing in it.

**A value is bound by its type.**

| The value | Is bound as |
| --- | --- |
| An `Int` | `Integer` |
| A `Float` | `Real` |
| A `Str` | `Text` |
| `Bytes` | `Blob` |
| A `Bool` | `Integer`, 1 or 0 |
| An `Option` of one of these | The value, and `Null` for `None` |
| A `Value` | Itself |
| A `Sql` | No value: a piece of the text |

- A value of another type is a compile error at its brace. An `I32`, a `Decimal` or a date is converted in the braces, as `{n.toInt}`, or bound by hand as a `Value`.
- A program makes a type of its own a value with a given of `TemplateValue<T, SqlValue>` that gives a `Bound`. [Templates](../../docs/spec/03-literals.md#templates) has the rule.

**The compiler checks the fixed text** of each `sql"..."` when the program is built. The check does not read SQL. It refuses what makes a value go astray:

| Refused | As in |
| --- | --- |
| A value inside quotes | `name = '{x}'` |
| A value inside a comment | `-- {x}` |
| A name or a digit right after a value | `{x}0` |
| A `?` | `id = ?` |
| A parameter with a name or a number | `id = :id`, `@id`, `$id`, `$1` |
| More than one statement | `select 1; select 2` |
| No statement | An empty text, or a comment only |
| Quotes or a `/*` comment that do not end | `name = 'ann` |
| A `--` comment with no end of its line | `id > 0 -- all` |

```
sql"select * from t where name = '{n}'"
// compile error, at the literal:
// `sql` refuses this template: a value
// stands inside quotes, where SQLite
// reads it as text and binds nothing:
// write the value alone, as `name = {x}`
```

- A mistake in the SQL itself, as a wrong word or an unknown table, is still the exit `db` when the statement is made ready.
- A `;` inside the text counts as the end of a statement. So `create trigger`, which holds statements, is written with `run` or `script`.
- A text quoted as `'...'`, a name quoted as `"..."`, `` `...` `` or `[...]`, and a comment are passed over, so a `?` inside them is fine.
- A name of a table or a column is not a value. A statement whose text the program builds goes through `run`, `query` and `prepare`, with the values beside it.

## A transaction

```
@finish
pub resource codata Transaction

pub fn begin(db: &Database,
    how: Begin = Deferred): Transaction
    | db: SqliteError needs Async
pub fn commit(tx: Transaction)
    | db: SqliteError needs Async
pub fn rollback(tx: Transaction)
```

```
fn move(db: &Database, from: Int,
    to: Int, sum: Int)
    | db: SqliteError needs Async =
  use tx = db.begin()
  let _ = db.run("""
    update accounts set sum = sum - ?
    where id = ?
    """, Integer(sum), Integer(from))
  let _ = db.run("""
    update accounts set sum = sum + ?
    where id = ?
    """, Integer(sum), Integer(to))
  tx.commit()
```

- **A transaction must be finished.** The type is marked `@finish`: a function that comes to its end with a transaction still open does not compile. It says `tx.commit()` or `tx.rollback()` on each normal way.
- **An exit, a bug and a cancel roll back.** The `use` does that, so the second `update` above needs no word for its failure.
- The statements of a transaction run on its connection, as any others.
- A `commit` that fails rolls back.
- `how` says when the lock is taken: `Deferred` at the first statement, `Immediate` at once for writing, `Exclusive` at once and against every other connection.
- A connection has one transaction at a time. A second `begin` is an exit.
- **SQLite may roll a transaction back itself,** as a table with `on conflict rollback` has it. What ran after that would be kept alone. So every statement then leaves with `RolledBack`, and so does `commit`, until the `Transaction` is finished.

## A busy database

Two connections cannot write one database at the same time. The second one waits.

- **The task waits, and not its thread.** A call that finds the database busy sleeps for a moment, as `sleep` does, and tries again. The other tasks of the program run meanwhile, and a cancel ends the wait.
- After the time `busy` of its connection the call leaves with the exit `db`, with `Busy`.
- **Where to wait cannot help, the call leaves at once.** Two transactions that both read and then both want to write hold each other. SQLite sees that, and one of them gets `Busy` without a wait. It rolls back and starts anew.
- A transaction that will write begins with `Immediate`. It then waits at its `begin`, and nowhere after it.
- A step of a statement may read and write the disk. It is marked `blocking`, so the scheduler may run the other tasks of its thread elsewhere.

## Errors

```
pub data SqliteError = (
  failure: Failure,
  code: Int,
  message: Str,
)
```

Every failure is the exit `db` with a `SqliteError`.

| `failure` | When |
| --- | --- |
| `Busy` | Another connection holds the database |
| `Constraint` | A constraint of a table does not hold |
| `ReadOnly` | The database or the connection only reads |
| `CannotOpen` | The file cannot be opened |
| `Damaged` | The file is not a database, or is damaged |
| `Io` | The disk is full, or a read or a write failed |
| `NotUtf8` | A text of a column is not UTF-8 |
| `RolledBack` | SQLite rolled the open transaction back itself |
| `Misuse` | The number of values or of statements does not fit, or the SQL has a zero byte |
| `Other` | A mistake in the SQL, and all else |

- `code` is the extended result code of SQLite, as 1555 for a primary key that is there twice. It is 0 where the package itself refused.
- `message` is SQLite's, in English.

## Not there

- A query builder, queries with types, a pool of connections, and an interface for databases in general.
- Savepoints, functions of SQL written in Sendurel, blobs read in pieces, backups.

## Checks

`scripts/check-refused.sh` builds a program with three `sql"..."` that the check must refuse, and looks for the three messages. It needs no library of SQLite.

```
SNDL=out/ci/sndl \
  sh ext/sqlite3/scripts/check-refused.sh
```

`scripts/compare.py` tries the package against the module `sqlite3` of Python on the same files. It is not a part of the suite.

```
sndl build -o out/sqlite3 \
  ext/sqlite3/tools/main.sndl
python3 ext/sqlite3/scripts/compare.py \
  out/sqlite3
```
