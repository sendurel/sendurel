# template

Texts and HTML pages from a template: a text with values, conditions and loops in it.

```
import ext/template
```

The names read with the prefix: `template.parse`, `template.escapeHtml`. A template is read once and filled as often as needed.

```
// src/app/main.sndl
import ext/template

data Item = (name: Str, price: Float)
  derives Codec
data Cart = (user: Str, items: List<Item>)
  derives Codec

let page = comptime {
  template.parse(r"""
    <p>Hello, {{ user }}!</p>
    {% for i in items %}
    <li>{{ i.name }}: {{ i.price }}</li>
    {% else %}
    <p>Nothing here.</p>
    {% end %}
    """)
}

fn main() =
  let cart = Cart("Ann", [
    Item("tea & milk", 2.5)])
  let html = page.render(cart)
    on bad(e) => return print(e)
  print(html)
  // <p>Hello, Ann!</p>
  // <li>tea &amp; milk: 2.5</li>
```

- The values are those of any type with a `Codec`: a record by its fields, a map by its keys.
- A value is escaped for HTML, unless the template or the options say otherwise.
- A raw text, `r"..."`, takes the braces of a template as they are. An ordinary text needs `\{` for each.

## Reading and filling

```
pub fn parse(text: Str,
    options: Options = defaults)
    : TextTemplate
    | bad: TemplateError
pub fn render<T>(t: TextTemplate,
    value: T): Str
    | bad: TemplateError
    needs Codec<T>
pub fn escapeHtml(s: Str): Str
```

- `parse` finds every mistake in the form of the template: a tag with no end, a filter that is not there, a text to include that is not there.
- In a `comptime` block a mistake is a compile error, and the program holds the template ready. With `embed`, the template is a file of the package.
- `render` finds what only the values can show: a name that is not there, or a loop over a number.
- A value that is neither a record nor a map is a `bug`.

```
let letter = comptime {
  template.parse(
    embed<Str>("data/letter.txt"))
}
```

## Options

```
pub open data Options =
  (escaping: Escaping,
   includes: Map<Str, Str>,
   filters: Map<Str, Filter>)

pub data Escaping =
  | EscapeHtml | EscapeNone

pub alias Filter =
  keep (Plain, List<Plain>) -> Plain
    | wrong: Str

pub let defaults: Options =
  Options(EscapeHtml, [:], [:])
```

- `EscapeNone` writes values as they are, for a letter, a settings file or source code.
- `includes` has the texts for `include`, by name.
- `filters` has filters of the program, by name. One with the name of a built-in filter replaces it, except `raw`.
- A filter takes the value and its arguments as core's `Plain`. Its exit `wrong` becomes the message of the mistake.

```
fn stars(v: Plain, _: List<Plain>)
    : Plain | wrong: Str =
  match v
    PWhole(n) => PText("*".repeat(n))
    _ => exit wrong("a number is needed")

let t = template.parse(
  r"{{ rating | stars }}",
  template.defaults with (
    filters: ["stars": stars]))
```

## Values

```
{{ user }}
{{ order.lines[0].name }}
{{ order["max-size"] }}
{{ order.note? }}
```

- `.name` is a field, `[n]` an item of a list from 0, and `["key"]` a field whose name is not a plain word.
- A name has letters, digits and `_`, and does not start with a digit.
- A name that is not there is a mistake, so a misspelled name is found. A `?` after a name, a field or an item lets it be missing: it is then nothing.
- `None` is there and is nothing. Nothing is written as an empty text.
- A list, a record or a `Bytes` has no text of its own and is a mistake in an insertion. `join`, `json` or a loop writes it.
- A case with no fields is its name as a text. The fields of another are under its name, as `shape.Circle.r`, and the name of any other case is nothing. So a name that starts with a capital, asked of a text, is nothing and not a mistake.
- Literals are `"text"`, `12`, `-1.5`, `true` and `false`. In a text, `\"`, `\\`, `\n` and `\t` are escapes.
- `{{ "{{" }}` writes two braces.

## Conditions

```
{% if total > 100 and not paid %}
Pay soon.
{% else if paid %}
Thank you.
{% else %}
Nothing to do.
{% end %}
```

- False are nothing, `false`, an empty text, an empty list and an empty record. Everything else is true, the number 0 too.
- `and`, `or` and `not` give a flag, and parentheses group. `and` binds tighter than `or`.
- `==`, `!=`, `<`, `<=`, `>` and `>=` compare two numbers or two texts. Two flags have `==` and `!=`, and anything may be compared with nothing in the same way. Two values of other kinds are a mistake.

## Loops

```
{% for x in items %}
{{ loop.index }}. {{ x.name }}
{% else %}
No items.
{% end %}

{% for key, value in settings %}
{{ key }} = {{ value }}
{% end %}
```

- A list gives one name, and a record or a map two. A map goes by its keys in order.
- The part after `else` is for an empty list. Nothing counts as an empty list.
- In a loop, `loop.index` counts from 1, `loop.size` is the number of turns, and `loop.first` and `loop.last` are flags. They are those of the innermost loop.

## Including a text

```
{% include "head" %}
```

- The text sees the names of the place where it is included, the names of loops too.
- A text may include itself, as for a tree. More than 100 deep is a mistake.
- Blocks and parentheses nest at most 100 deep too. A chain of `else if` is one level.
- A page in a layout is filled first, and goes into the layout as a value: `{{ content | raw }}`.

## Lines and comments

```
<ul>
  {# one line for each #}
  {% for x in xs %}
  <li>{{ x }}</li>
  {% end %}
</ul>
```

- A tag `{% %}` or a comment `{# #}` alone on its line leaves no line behind. So the list above has only the lines of its items.
- A tag that shares its line with anything else, another tag too, takes only itself out.

## Filters

```
{{ name | trim | upper }}
{{ price | fixed(2) }}
```

| Filter | Gives |
| --- | --- |
| `raw` | The value with no escaping |
| `upper`, `lower`, `trim` | The text changed |
| `size` | The characters of a text, or the parts of a list or a record |
| `join(sep)` | The items of a list as one text |
| `fixed(n)` | A number with `n` digits after the point, 0 to 20 |
| `default(v)` | `v` where the value is nothing |
| `json` | The value as JSON; an infinite number is a mistake |
| `url` | The text with percent encoding, for a part of a link |

- A filter binds tighter than any operator: `a == b | upper` changes `b`.
- `raw` stands last in an insertion, and is for the whole of it: `{{ (a or b) | raw }}`.

## What escaping covers

`&`, `<`, `>` and both quotes are escaped. That is safe for text in an element and in an attribute **with quotes**. It is not enough in these places:

- An attribute with no quotes. Write the quotes.
- A link from outside in `href` or `src`, which may be `javascript:...`. Check the link in the program.
- A `<script>`. Write `{{ data | json | raw }}` there: `json` writes `<`, `>` and `&` as escapes of JSON, so the value cannot end the script.
- A `<style>` or an attribute such as `onclick`. Put no value from outside there.

A template is part of the program. One from a stranger can run no code and read nothing but the values, and it can still write any HTML and loop for long.

## Mistakes

```
pub open data TemplateError =
  (message: Str, file: Str,
   line: Int, column: Int)
```

- `file` is the name of the included text, and empty for the template itself.
- Its text has the place first: `head:3:7: no value`, then the name.

| Exit | Meaning |
| --- | --- |
| `bad` | The template is wrong, or a value does not fit it |

## Prelude

`import ext/template { * }` brings nothing.
