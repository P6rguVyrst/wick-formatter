# `wick-formatter` — Specification

**Version:** `v0.1.0`
**Status:** Specification. Authoritative over the design doc at
`playground/superpowers/specs/2026-04-11-wick-formatter-design.md`
where the two disagree.
**Audience:** An implementing agent or a contributor who needs to
build, modify, or verify an implementation of `wick-formatter`.

This document is written to be **self-contained**. An implementing
agent should not need to consult any other document to produce a
working implementation. All examples are transcribed in-line.

---

## 1. Overview

`wick-formatter` is a Python library, CLI, and stdio MCP server for
encoding JSON-serializable data into compact text formats optimised
for LLM consumption. It ships two formats in `v0.1.0`:

- **`lean`** — LLM-Efficient Adaptive Notation. The primary format.
- **`json`** — a baseline for benchmark A/B comparison, implemented
  as a thin wrapper around the Python standard-library `json`
  module.

### 1.1 Goals

- Losslessly round-trip JSON-serializable Python values through a
  compact text form.
- Compress better than uncompressed JSON on tabular structured
  data — specifically, by at least 30% character reduction on the
  benchmark corpora described in §6.
- Preserve LLM answer accuracy within 3 absolute percentage points
  of the equivalent JSON encoding.
- Ship with zero runtime dependencies outside the standard library
  and `mcp`.
- Leave the door open to a future compiled (Rust, via PyO3) hot
  path without a repo restructure.

### 1.2 Non-goals

- Human-editable configuration. LEAN is not a substitute for YAML,
  TOML, or HCL.
- Storage or network data interchange. LEAN is not a substitute for
  Protobuf, MessagePack, or CBOR.
- Prose compression. LEAN's sweet spot is structured tabular data;
  prose is better handled by other approaches.
- Lossy compression. Any lossy variant would be a separate format
  entry, not a LEAN option.
- Host-agent steering via MCP `instructions`. See §5.2.4.

### 1.3 Terminology

- **Format.** A named encoder/decoder pair registered with the
  library, exposed through the CLI and MCP server.
- **Strategy.** One of the four LEAN encoding strategies: tabular,
  semi-tabular, dot-flatten, block.
- **Hybrid picker.** The algorithm that selects a strategy per
  input shape, defined in §2.6.
- **Scalar.** One of the six primitive types: string, integer,
  float, True, False, None. (Note: Python ints and floats are
  distinct scalars; `True` and `False` are also counted separately
  because LEAN encodes them as distinct reserved tokens.)
- **Container.** A dict or a list.
- **Row.** One element of a list of dicts, in the context of
  tabular or semi-tabular encoding.
- **Column.** One key that is common to all rows in a tabular
  encoding.
- **Extra.** A key in a semi-tabular row that is not a column.

### 1.4 Document layout

| §   | Topic                                    |
| --- | ---------------------------------------- |
| 1   | Overview                                 |
| 2   | LEAN format specification                |
| 3   | Round-trip contract                      |
| 4   | Error cases                              |
| 5   | Runtime surface (CLI and MCP)            |
| 6   | Benchmark harness                        |
| 7   | Packaging (`pyproject.toml`)             |
| 8   | Naming rationale                         |
| 9   | Attribution                              |

---

## 2. LEAN format specification

### 2.1 Lexical tokens

LEAN is a line-oriented text format. Lines are separated by
newlines (`\n`, `U+000A`). A trailing newline on the encoded output
is permitted but not required; the decoder MUST accept both forms.

The byte encoding is UTF-8. The decoder MUST accept valid UTF-8
input and MUST raise `LeanDecodeError` on invalid byte sequences.

Within a line, cells are separated by horizontal tab (`\t`,
`U+0009`). Tab is the delimiter in tabular and semi-tabular
strategies and is also used as the indentation unit in block
strategy.

#### 2.1.1 Scalars

LEAN encodes six scalar types: `True`, `False`, `None`, integer,
float, and string. Each has a canonical text form.

**Booleans and None.** These are reserved single-character tokens.

| Python value | LEAN form |
| ------------ | --------- |
| `True`       | `T`       |
| `False`      | `F`       |
| `None`       | `_`       |

These three tokens are reserved. No bare string may decode to
exactly `T`, `F`, or `_` — strings with those contents MUST be
encoded as quoted strings (see below).

**Integers.** Decimal by default. The decoder also accepts hex
(`0x` prefix) and octal (`0o` prefix) literals for decode. Because
Python's `int` does not preserve source base, the encoder always
emits decimal; `decode(encode(0xFF))` produces `255`, not `0xFF`.

```
42
-1
0
255
```

Hex and octal forms accepted on decode:

```
0xFF       -> 255
0o17       -> 15
-0xFF      -> -255
```

A leading `+` is NOT accepted; `+42` is a decode error.

**Floats.** JSON-style decimal notation. Scientific notation is
accepted on decode; the encoder emits the shortest round-trippable
representation (`repr(float)` in Python 3 gives this).

```
3.14
-0.5
1.0
1e10          (decode only; encoder emits 10000000000.0)
```

`NaN`, `Infinity`, and `-Infinity` are NOT representable in LEAN
and MUST raise `LeanEncodeError`.

**Strings.** Two forms:

*Bare strings.* A sequence of characters matching the regex
`[A-Za-z0-9_\-]+` that does NOT also parse as one of:

- An integer literal.
- A float literal.
- The reserved tokens `T`, `F`, `_`.

Bare strings encode as their literal characters with no delimiters.

```
alice
hello_world
abc-123
```

The string `"42"` (four-two as text) is NOT a valid bare string
because it parses as the integer 42. The encoder MUST emit it as a
quoted string: `"42"`.

Similarly, the strings `"T"`, `"F"`, `"_"`, `"true"`, `"false"`,
and `"null"` ARE ambiguous-looking but are actually fine as quoted
strings; only `"T"`, `"F"`, `"_"` would collide with reserved
tokens, so only those three must be quoted to avoid collision. The
strings `"true"`, `"false"`, `"null"` may be bare because LEAN does
not reserve them.

*Quoted strings.* A JSON-escaped string enclosed in double quotes.
The escape rules match JSON (RFC 8259 §7): `\"`, `\\`, `\/`, `\b`,
`\f`, `\n`, `\r`, `\t`, and `\uXXXX` for any BMP code point. The
character `\t` (tab) MUST be escaped in quoted strings because
literal tabs are delimiter bytes.

```
"alice"
"hello world"
"line\nbreak"
"tab\there"
""                    (empty string; bare cannot represent empty)
```

The empty string MUST always be emitted as `""`. The encoder
chooses the bare form when it is both valid and shorter; otherwise
it emits the quoted form.

#### 2.1.2 Empty container literals

Empty dicts and empty lists encode as the two-character reserved
tokens `{}` and `[]` respectively. These tokens behave as scalars
for the purposes of tabular cells, semi-tabular extras, dot-flatten
values, and block values. They are not subject to the hybrid
picker of §2.6 because there is no nested content to lay out.

See §2.8.5 for worked examples.

#### 2.1.3 Keys

Dict keys that appear in LEAN output MUST match the regex
`[A-Za-z_][A-Za-z0-9_\-]*`. Keys outside that class are a
round-trip exclusion for `v0.1.0` — see §3.2.

Keys are never quoted. A key that would require quoting (e.g.,
containing a space or a period) cannot appear in LEAN `v0.1.0` and
MUST raise `LeanEncodeError(path=...)` at the offending location.

Dict key order is insertion order, preserved by the encoder and the
decoder.

#### 2.1.4 Indentation

Block strategy uses a single tab (`\t`, `U+0009`) per level of
nesting. The decoder MUST reject any block input that uses spaces
for indentation.

### 2.2 Tabular strategy

Used for lists of dicts where every element has the same set of
keys in the same order.

#### 2.2.1 Shape

```
[N]:<col1>\t<col2>\t...\t<colK>
<val1,1>\t<val1,2>\t...\t<val1,K>
<val2,1>\t<val2,2>\t...\t<val2,K>
...
<valN,1>\t<valN,2>\t...\t<valN,K>
```

- The first line is the **header**. It begins with a
  length-prefix `[N]:` where `N` is the number of rows as a decimal
  integer. The colon is the separator between the length prefix
  and the first column name. The remaining columns are tab-joined.
- Each subsequent line is a **row**. Row values appear in the same
  column order as the header.
- Values are encoded using the scalar rules of §2.1.1.
- A row with fewer or more cells than the header's column count is
  a decode error (`LeanDecodeError`).

#### 2.2.2 Example

Python input:

```python
[
    {"name": "alice", "age": 30, "admin": True},
    {"name": "bob",   "age": 25, "admin": False},
    {"name": "carol", "age": 28, "admin": True},
]
```

LEAN tabular encoding:

```
[3]:name	age	admin
alice	30	T
bob	25	F
carol	28	T
```

(Tabs shown as literal tab characters.)

The tabular encoding above is 38 characters vs. 86 characters for
the compact JSON equivalent `[{"name":"alice","age":30,...}]`.

#### 2.2.3 When to use

The hybrid picker (§2.6) selects tabular iff:

- The input is a list.
- Every element of the list is a dict.
- Every element dict has an identical set of keys (compared as a
  set), AND the key order matches the first element's key order.
- The list is non-empty. (An empty list uses block strategy.)

If the key sets match as a set but the insertion orders differ
across rows, the encoder MUST NOT use tabular — it falls back to
semi-tabular or block per the picker rules. This ensures that
tabular encoding is reversible without loss of per-row key order.

### 2.3 Semi-tabular strategy (`~` marker)

Used for lists of dicts where most elements share a common set of
keys but some elements have additional or differing keys. This
strategy is the encoding path that appears in
`toon-mcp-server/lean.ts` in fiialkod's repositories but is NOT
documented in his `lean-format/SPEC.md`. `wick-formatter` formally
specifies it here for the first time.

#### 2.3.1 Shape

```
[N]:<col1>\t<col2>\t...\t<colK>
<val1,1>\t<val1,2>\t...\t<val1,K>[\t~\t<extrakey>=<extraval>...]
<val2,1>\t<val2,2>\t...\t<val2,K>
...
```

- The header has the same form as the tabular header: `[N]:` prefix
  followed by tab-separated **common** column names. The columns
  are the keys that appear in EVERY row.
- Each row line has `K` common cells in column order, optionally
  followed by `\t~\t` and one or more `<extrakey>=<extraval>`
  cells, each separated by `\t`.
- A row with no extras omits the trailing `~` entirely (it looks
  exactly like a tabular row).
- Extras appear in the order they first occur in the row's source
  dict. Different rows may have different extras.

#### 2.3.2 Extras syntax

Each extra is `<key>=<value>` where:

- `<key>` follows the key rules of §2.1.3 (no quoting; must match
  the key regex). The `=` is a literal.
- `<value>` is a scalar encoded per §2.1.1.

An extra whose value is itself a container (dict or list) is NOT
representable in semi-tabular `v0.1.0` and forces the hybrid picker
to fall back to block strategy. Extras in semi-tabular are scalar-
only in `v0.1.0`.

The `=` character inside a bare-string key is impossible (bare
strings do not contain `=`). The `=` character inside a value MUST
be quoted: a value of `"a=b"` encodes as `"a=b"` (quoted), not as
`a=b` (which would be parsed as a new extra).

#### 2.3.3 Example

Python input:

```python
[
    {"name": "alice", "age": 30, "role": "admin"},
    {"name": "bob",   "age": 25},
    {"name": "carol", "age": 28, "team": "eng", "level": "senior"},
]
```

LEAN semi-tabular encoding:

```
[3]:name	age
alice	30	~	role=admin
bob	25
carol	28	~	team=eng	level=senior
```

The common columns are `name` and `age` (keys present in every
row). Alice and carol have per-row extras; bob does not.

#### 2.3.4 When to use

The hybrid picker selects semi-tabular iff:

- The input is a list.
- Every element of the list is a dict.
- There is a non-empty intersection of keys across all elements.
  (Call this the **common set**.)
- At least one element has a key outside the common set.
  (Otherwise tabular is strictly better.)
- Every extra's value is a scalar.
- The tabular insertion-order requirement is either met on the
  common columns (strict), or the encoder has decided that reordering
  within a row is acceptable under the round-trip contract (§3).

If the common set is empty, semi-tabular cannot be used and the
picker falls back to block.

#### 2.3.5 Common-column order

When the common set is determined, the encoder MUST order the
columns by their first appearance in the first element of the list.
Subsequent elements' insertion orders are preserved for extras
only; their common keys are rewritten in the canonical column
order. This means the round-trip contract §3 does NOT preserve
per-row insertion order for common columns across a semi-tabular
encode/decode cycle. This is a documented lossiness at the
dict-order level; value equality is preserved.

### 2.4 Dot-flatten strategy

Used for a dict (or a list of dicts) where nested structures are
better expressed as dotted paths than as indented blocks.

#### 2.4.1 Shape

Each line is `<path>: <value>` where:

- `<path>` is a dot-joined sequence of keys, each matching the key
  regex of §2.1.3.
- `: ` (colon, single space) is the separator.
- `<value>` is a scalar encoded per §2.1.1.

Lists inside a dot-flatten use numeric indices as path segments:
`parent.0.child`, `parent.1.child`. Indices are 0-based decimal.

Dot-flatten cannot represent a value whose path ambiguously
collides with another key. If a dict has both key `"a.b"` (as a
single key with a literal dot) and a nested path `a -> b`, the
ambiguity MUST raise `LeanEncodeError`. In practice this does not
occur because key regex §2.1.3 forbids dots in keys.

#### 2.4.2 Example

Python input:

```python
{
    "user": {
        "name": "alice",
        "prefs": {
            "theme": "dark",
            "tz": "UTC",
        },
    },
    "version": 2,
}
```

LEAN dot-flatten encoding:

```
user.name: alice
user.prefs.theme: dark
user.prefs.tz: UTC
version: 2
```

#### 2.4.3 When to use

The hybrid picker tries dot-flatten on dict-rooted inputs and
compares its character length against block strategy; it picks the
shorter.

### 2.5 Block strategy

Used as the fallback for any structure that does not fit tabular,
semi-tabular, or dot-flatten. Block is the most general strategy
and can represent any JSON-serializable value.

#### 2.5.1 Shape

Block strategy is line-oriented and tab-indented. The indentation
unit is a single `\t` per level of nesting.

A dict becomes:

```
key1: value1
key2:
\tnested_key: nested_value
```

A value on the same line as its key (separated by `: `) is a
scalar. A key followed immediately by a newline is a container
(dict or list); the container's content begins on the next line,
indented one level deeper.

A list becomes a length-prefixed block:

```
[N]:
\titem1
\titem2
\t...
```

Each item appears on its own line, indented one level. If an item
is itself a container, its representation is indented two levels
total (one for "inside the list", one for "inside the nested
container's block").

#### 2.5.2 Example

Python input:

```python
{
    "name": "alice",
    "tags": ["admin", "beta", "owner"],
    "profile": {
        "email": "alice@example.com",
        "age": 30,
    },
}
```

LEAN block encoding (tabs shown as `→`):

```
name: alice
tags:
→[3]:
→→admin
→→beta
→→owner
profile:
→email: "alice@example.com"
→age: 30
```

Note that `"alice@example.com"` is quoted because `@` and `.` are
outside the bare-string character class.

#### 2.5.3 When to use

The hybrid picker uses block as the fallback for:

- Any dict that the dot-flatten comparison does not win.
- Any list whose element-uniformity checks rule out both tabular
  and semi-tabular.
- Any input whose extras include containers (which semi-tabular
  cannot represent).

### 2.6 Hybrid picker algorithm

Given an input value `v`, the encoder selects a strategy as
follows. All length comparisons are in characters (code points),
which is a stable proxy for tokens. The comparison does not
tokenize the output; it uses `len(encoded)` directly.

```
def pick(v):
    if not isinstance(v, (dict, list)):
        return "scalar"          # §2.1.1 scalar, no strategy wrap

    if isinstance(v, dict):
        dot = try_dot_flatten(v)
        block = encode_block(v)
        # Ties go to dot-flatten (use <=, not <)
        if dot is not None and len(dot) <= len(block):
            return ("dot", dot)
        return ("block", block)

    assert isinstance(v, list)
    if len(v) == 0:
        return ("block", encode_block(v))

    if all(isinstance(item, dict) for item in v):
        first_keys = list(v[0].keys())
        first_key_set = set(first_keys)
        all_match_exact = all(
            list(item.keys()) == first_keys for item in v
        )
        if all_match_exact:
            return ("tabular", encode_tabular(v))

        common = set.intersection(*(set(item.keys()) for item in v))
        if common:
            # All values (common AND extras) must be scalars or empty
            # containers, since semi-tabular cells use scalar encoding.
            all_values_scalar = all(
                not isinstance(val, (dict, list)) or len(val) == 0
                for item in v
                for val in item.values()
            )
            if all_values_scalar:
                return ("semi-tabular", encode_semi(v, common))

    return ("block", encode_block(v))
```

Rules in plain English:

1. Scalars are encoded directly; they do not pick a strategy.
2. Dicts always compare dot-flatten against block and pick the
   shorter. Ties go to dot-flatten.
3. Empty lists use block.
4. Lists of dicts with exactly matching keys (as an ordered list)
   use tabular.
5. Lists of dicts with a non-empty common subset of keys AND where
   all extras are scalars use semi-tabular.
6. Everything else uses block.

The encoder is deterministic: given the same input, it always
produces the same output. Tie-breaking is resolved in the order
listed above.

### 2.7 EBNF grammar

The grammar below is intentionally permissive about the specific
scalar content; it delegates to the lexical rules of §2.1.

```ebnf
lean_document   = container_enc | scalar
container_enc   = tabular
                | semi_tabular
                | dot_flatten
                | block_dict
                | block_list

(* Tabular *)
tabular         = tab_header NEWLINE tab_rows
tab_header      = "[" int_lit "]" ":" key ( TAB key )*
tab_rows        = tab_row ( NEWLINE tab_row )*
tab_row         = value ( TAB value )*

(* Semi-tabular *)
semi_tabular    = tab_header NEWLINE semi_rows
semi_rows       = semi_row ( NEWLINE semi_row )*
semi_row        = value ( TAB value )* ( TAB "~" TAB extras )?
extras          = extra ( TAB extra )*
extra           = key "=" value

(* Dot-flatten *)
dot_flatten     = dot_line ( NEWLINE dot_line )*
dot_line        = dot_path ": " value
dot_path        = key ( "." key | "." int_lit )*

(* Block *)
block_dict      = block_dict_line ( NEWLINE block_dict_line )*
block_dict_line = key ":" [ " " value | NEWLINE indent container_enc ]
block_list      = "[" int_lit "]" ":" NEWLINE block_list_items
block_list_items= ( indent block_item NEWLINE )+
block_item      = value | container_enc

(* Scalars *)
value           = quoted_string
                | bare_string
                | int_lit
                | float_lit
                | "T"
                | "F"
                | "_"
                | "{}"                 (* empty dict literal, see §2.8.5 *)
                | "[]"                 (* empty list literal, see §2.8.5 *)

bare_string     = /[A-Za-z0-9_\-]+/   (* minus reserved tokens and numerics *)
quoted_string   = '"' ( char | escape )* '"'
key             = /[A-Za-z_][A-Za-z0-9_\-]*/
int_lit         = ( "-" )? ( "0x" hex_digits | "0o" oct_digits | dec_digits )
float_lit       = ( "-" )? dec_digits "." dec_digits [ exp ]
exp             = ( "e" | "E" ) ( "+" | "-" )? dec_digits

NEWLINE         = "\n"
TAB             = "\t"
indent          = TAB+            (* one TAB per level of nesting *)
```

The grammar is not strictly LL(1); a decoder implementation may
use one-character lookahead to distinguish `tabular` from
`semi_tabular` (identical until a `~` marker appears) and to
distinguish `block_dict` from `block_list` (headers start with a
key vs. `[`). The reference implementation in
`src/wick_formatter/formats/lean/decoder.py` uses a hand-written
recursive-descent parser.

### 2.8 Worked examples

The following examples are transcribed in full so that an
implementer can verify encoder and decoder behaviour against
known-good outputs.

#### 2.8.1 Scalar at the root

Python: `42`
LEAN: `42`

Python: `"hello world"`
LEAN: `"hello world"`

Python: `True`
LEAN: `T`

Python: `None`
LEAN: `_`

#### 2.8.2 Flat dict (dot-flatten wins)

Python:

```python
{"name": "alice", "age": 30, "admin": True}
```

Dot-flatten candidate:

```
name: alice
age: 30
admin: T
```

(= 23 characters, excluding the trailing newline)

Block candidate:

```
name: alice
age: 30
admin: T
```

(= 23 characters — identical because there is no nesting)

Result: dot-flatten wins the tie by rule §2.6.

#### 2.8.3 Uniform list of dicts (tabular)

Python:

```python
[
    {"id": 1, "name": "alice"},
    {"id": 2, "name": "bob"},
    {"id": 3, "name": "carol"},
]
```

LEAN:

```
[3]:id	name
1	alice
2	bob
3	carol
```

#### 2.8.4 Non-uniform list of dicts (semi-tabular)

Python:

```python
[
    {"id": 1, "name": "alice", "role": "admin"},
    {"id": 2, "name": "bob"},
    {"id": 3, "name": "carol", "team": "eng"},
]
```

Common set: `{"id", "name"}`. Column order follows the first
element: `id, name`.

LEAN:

```
[3]:id	name
1	alice	~	role=admin
2	bob
3	carol	~	team=eng
```

#### 2.8.5 Empty containers

An empty dict encodes as the literal two-character token `{}`.
An empty list encodes as the literal two-character token `[]`.
Both are treated as scalar-class primitives by the decoder — they
are lexical tokens, not container markers. They may appear as
values in tabular cells, semi-tabular extras, dot-flatten values,
and block positions.

Python:

```python
{"items": [], "tags": {}, "count": 0}
```

LEAN (dot-flatten):

```
items: []
tags: {}
count: 0
```

At the document root, an empty dict encodes as `{}` and an empty
list encodes as `[]`. The decoder MUST accept either form as the
entire document.

The bare strings `{}` and `[]` cannot occur under the bare-string
character class of §2.1.1 (braces and brackets are not in
`[A-Za-z0-9_\-]`), so there is no ambiguity with actual string
values.

#### 2.8.6 Nested dict (block fallback)

Python:

```python
{
    "host": "api.example.com",
    "ports": [80, 443],
    "tls": {"enabled": True, "version": "1.3"},
}
```

Dot-flatten candidate (lists use numeric indices):

```
host: "api.example.com"
ports.0: 80
ports.1: 443
tls.enabled: T
tls.version: "1.3"
```

Block candidate:

```
host: "api.example.com"
ports:
	[2]:
		80
		443
tls:
	enabled: T
	version: "1.3"
```

Dot-flatten is shorter; the picker chooses it.

---

## 3. Round-trip contract

### 3.1 The equality property

For any Python value `v` that satisfies the constraints of §3.2,
the following property holds:

```python
from wick_formatter import get
fmt = get("lean")
assert fmt.decode(fmt.encode(v)) == v
```

Equality is Python `==`. This means:

- `dict` equality is order-insensitive at the top level, but
  insertion order is nevertheless preserved by the encoder and the
  decoder where the strategy allows it (tabular, dot-flatten, and
  block all preserve order; semi-tabular does NOT preserve per-row
  key order for common columns — see §2.3.5).
- `list` equality is order-sensitive. LEAN preserves list order.
- `str` equality is exact. No normalisation.
- `int` equality is value-based. Hex/octal input is converted to
  decimal on encode; `decode(encode(0xFF)) == 0xFF` is True
  because `0xFF == 255`.
- `float` equality follows Python rules (`nan != nan`, but
  NaN cannot enter LEAN in the first place — see §4).

### 3.2 Round-trip exclusions

The equality property does NOT hold for inputs that violate any of
the following constraints. Such inputs MUST raise
`LeanEncodeError` at encode time rather than silently producing
non-round-trippable output.

1. **Special-character keys.** Any dict contains a key that does
   not match the key regex `[A-Za-z_][A-Za-z0-9_\-]*`.
2. **NaN or Infinity.** Any float is `NaN`, `+Infinity`, or
   `-Infinity`.
3. **Unsupported types.** Any value that is not a `dict`, `list`,
   `str`, `int`, `float`, `bool`, or `None`. Subclasses of these
   types are accepted but normalised to the base type on decode
   (e.g., a `defaultdict` round-trips as a `dict`).
4. **Containers as semi-tabular extras.** Covered by the picker:
   the encoder falls back to block rather than raising. The
   user-visible effect is that a value that looks like it should
   be semi-tabular is emitted as block.

### 3.3 Lossiness in semi-tabular common-column reordering

The semi-tabular strategy reorders common columns to match the
first row's order. Subsequent rows that had a different key order
for those common columns will lose that per-row order on
round-trip. The resulting dicts still compare equal by Python's
`==` operator, so the round-trip property holds at the value
level. Per-row insertion order is NOT part of the contract.

Extras DO preserve per-row insertion order, because they are
encoded row-by-row.

---

## 4. Error cases

### 4.1 Error hierarchy

```python
# src/wick_formatter/formats/lean/errors.py

class LeanError(Exception):
    """Base class for all LEAN encode/decode errors."""


class LeanEncodeError(LeanError):
    """Raised when a value cannot be encoded.

    Attributes:
        path: tuple of dict keys and list indices identifying
              the offending location within the input value.
    """

    def __init__(self, message: str, path: tuple[str | int, ...]) -> None:
        super().__init__(message)
        self.path = path


class LeanDecodeError(LeanError):
    """Raised on a parse error in encoded input.

    Attributes:
        line:   1-based line number of the error.
        column: 1-based column number of the error.
    """

    def __init__(self, message: str, line: int, column: int) -> None:
        super().__init__(message)
        self.line = line
        self.column = column
```

### 4.2 Encode errors

The encoder MUST raise `LeanEncodeError` with a descriptive
message and the `path` tuple pointing at the offending location
for each of the following conditions:

- **`E001` unsupported type:** a value's type is not one of the
  seven supported types (§3.2.3).
- **`E002` NaN or Infinity:** a float value is NaN, +Infinity, or
  -Infinity.
- **`E003` invalid key:** a dict key does not match the key regex
  or is not a `str`.
- **`E004` key collision in dot-flatten:** theoretically possible
  if the key regex is ever relaxed; raises for `v0.1.0` if a
  future change introduces it. Not reachable under `v0.1.0`'s key
  regex.
- **`E005` non-serialisable sub-value:** a sub-value is itself
  not serialisable (e.g., a bytes object inside a list).

The error code identifiers (`E001`, etc.) are internal; they are
NOT part of the message or the exception attributes. They are
used only in this document for cross-referencing and in test case
names.

### 4.3 Decode errors

The decoder MUST raise `LeanDecodeError` with a descriptive
message and the 1-based `line` and `column` of the error for each
of the following:

- **`D001` invalid UTF-8:** the input bytes are not valid UTF-8.
- **`D002` malformed header:** a `[N]:` header is missing, has a
  non-integer `N`, or has a zero-length `N`.
- **`D003` row count mismatch:** the number of rows in a tabular
  or semi-tabular body does not equal `N`.
- **`D004` column count mismatch:** a row in a tabular body has a
  different number of cells than the header.
- **`D005` unquoted tab in value:** a bare or unquoted scalar
  contains a literal tab, making the column boundary ambiguous.
- **`D006` invalid escape:** a quoted string contains an escape
  sequence that is not one of `\"`, `\\`, `\/`, `\b`, `\f`, `\n`,
  `\r`, `\t`, or `\uXXXX`.
- **`D007` unterminated string:** a quoted string lacks a closing
  `"`.
- **`D008` invalid indentation:** a block line uses spaces instead
  of tabs, or has a non-monotonic indentation level.
- **`D009` unknown marker:** a semi-tabular row uses a marker
  other than `~` in the extras position.
- **`D010` duplicate key:** a dict encoding (any strategy)
  contains two entries for the same key.

Decoders MUST fail on the first error. LEAN `v0.1.0` does not
provide multi-error recovery — if a single input has multiple
problems, only the first is reported.

### 4.4 Error message style

Error messages SHOULD:

- Include the error condition (e.g., "unexpected tab in bare
  string").
- Include the offending value or token if safe to include.
- NOT include the entire input.
- NOT include Python traceback frames beyond the standard
  exception wrapping.

Example:

```
LeanDecodeError: row 2 has 3 cells, header declared 4 columns
(line=3, column=1)
```

---

## 5. Runtime surface

`wick-formatter` exposes three entry points: a Python API, a CLI,
and a stdio MCP server. This section specifies each.

### 5.1 Python API

#### 5.1.1 Top-level module

```python
from wick_formatter import Format, get, list_formats

fmt: Format = get("lean")
encoded: str = fmt.encode({"a": 1, "b": 2})
decoded = fmt.decode(encoded)
assert decoded == {"a": 1, "b": 2}

for f in list_formats():
    print(f.name, f.description)
```

- `get(name: str) -> Format` — returns the registered `Format`
  instance for the given name. Raises `ValueError` on unknown
  names.
- `list_formats() -> list[Format]` — returns all registered
  formats, sorted by name.
- `Format` — frozen dataclass with fields `name`, `version`,
  `description`, `encode`, `decode`. See §5.1.2.

#### 5.1.2 `Format` dataclass

```python
from dataclasses import dataclass
from typing import Any, Callable

@dataclass(frozen=True)
class Format:
    name: str
    version: str
    description: str
    encode: Callable[[Any], str]
    decode: Callable[[str], Any]
```

The `encode` callable takes a JSON-serializable Python value and
returns an encoded `str`. The `decode` callable takes an encoded
`str` and returns the original value (subject to the round-trip
contract of §3).

#### 5.1.3 Error classes

The LEAN-specific error classes are exported from
`wick_formatter.formats.lean.errors`:

```python
from wick_formatter.formats.lean.errors import (
    LeanError,
    LeanEncodeError,
    LeanDecodeError,
)
```

The `json` format uses the standard library `json.JSONDecodeError`
unchanged.

### 5.2 CLI

#### 5.2.1 Invocation

```
wick-formatter [--format=NAME] {encode,decode}
wick-formatter --list-formats
wick-formatter --version
wick-formatter --help
```

- Default format: `lean`.
- The CLI reads its input from stdin and writes its output to
  stdout. There is no `--input-file` or `--output-file` flag;
  users compose with shell redirection.
- The CLI uses `argparse` from the standard library. No `typer`,
  `click`, or similar dependency.

#### 5.2.2 Exit codes

| Code | Meaning                                           |
| ---- | ------------------------------------------------- |
| `0`  | Success.                                          |
| `1`  | Runtime error — unknown format, encode/decode failure, malformed JSON input on encode. |
| `2`  | CLI usage error — argparse-generated (missing argument, unknown subcommand, etc.). |

On a runtime error, the CLI SHOULD print the error message to
stderr (not stdout) and exit with code `1`. The stdout output
MUST be empty on an error to avoid polluting downstream pipelines.

#### 5.2.3 Encode subcommand

`wick-formatter encode` reads a JSON document from stdin and
writes an encoded document (default format `lean`) to stdout.

Example:

```sh
$ echo '[{"id":1,"name":"alice"},{"id":2,"name":"bob"}]' \
    | wick-formatter --format=lean encode
[2]:id	name
1	alice
2	bob
```

#### 5.2.4 Decode subcommand

`wick-formatter decode` reads an encoded document from stdin and
writes the equivalent JSON document (compact, single-line) to
stdout.

Example:

```sh
$ printf '[2]:id\tname\n1\talice\n2\tbob\n' \
    | wick-formatter --format=lean decode
[{"id": 1, "name": "alice"}, {"id": 2, "name": "bob"}]
```

The decode output MUST be a valid JSON document. Python's
`json.dumps(value)` is the reference implementation.

### 5.3 MCP server

#### 5.3.1 Invocation

```
python -m wick_formatter.mcp
```

The server is stdio-only. Launching it binds to stdin/stdout and
speaks the MCP wire protocol per the `mcp` library's conventions.

#### 5.3.2 Server metadata

The server's initialisation response MUST report:

- `server_name = "wick-formatter"`
- `server_version = "0.1.0"` (matching the package version)
- `instructions = ""`  **(explicitly empty)**

**The empty `instructions` field is a policy decision.**
`wick-formatter` does not inject steering into the host agent's
system prompt. Users who want agent-side rules install them via
their client's own plugin system. This is non-negotiable for
`v0.1.0`.

#### 5.3.3 Tools

The server exposes exactly two tools.

**`wf_encode`**

```json
{
  "name": "wf_encode",
  "description": "Encode a JSON-serializable value into the named wick-formatter format. Returns the encoded string.",
  "inputSchema": {
    "type": "object",
    "properties": {
      "value": {
        "description": "The JSON-serializable value to encode."
      },
      "format": {
        "type": "string",
        "description": "The format to use. Defaults to 'lean'.",
        "default": "lean"
      }
    },
    "required": ["value"]
  }
}
```

The `value` field is deliberately typeless in the schema — it
accepts any JSON-serializable value (string, number, boolean,
null, array, object). The server validates the type at runtime.

**`wf_decode`**

```json
{
  "name": "wf_decode",
  "description": "Decode a wick-formatter-encoded string back into the original JSON-serializable value.",
  "inputSchema": {
    "type": "object",
    "properties": {
      "text": {
        "type": "string",
        "description": "The encoded string to decode."
      },
      "format": {
        "type": "string",
        "description": "The format the text is encoded in. Defaults to 'lean'.",
        "default": "lean"
      }
    },
    "required": ["text"]
  }
}
```

#### 5.3.4 Error reporting

MCP tool calls that fail MUST return an `isError: true` response
with a human-readable message matching the CLI's stderr output
for the same error condition. The error message SHOULD start with
`wick-formatter:` to make the source of the error identifiable in
host agent logs.

Example error content:

```
wick-formatter: LeanDecodeError at line 3, column 1 — row 2 has 3
cells, header declared 4 columns
```

---

## 6. Benchmark harness

### 6.1 Location

```
tests/benchmarks/
├── run.py
├── ollama_client.py
├── wtq_loader.py
├── custom/
│   ├── case01.jsonl
│   ├── case02.jsonl
│   └── ...
├── data/       (gitignored — HuggingFace dataset cache)
└── results/    (gitignored — YYYY-MM-DD-HHMMSS.json runs)
```

`tests/benchmarks/` lives under the test tree because it is not
shipped as part of the installed package. It is an executable
tool that exercises the library.

### 6.2 Runner CLI

```
python tests/benchmarks/run.py
python tests/benchmarks/run.py --quick
python tests/benchmarks/run.py --endpoint URL --model NAME --api-key-env VAR
```

| Flag                  | Default                               | Purpose                                      |
| --------------------- | ------------------------------------- | -------------------------------------------- |
| `--quick`             | off                                   | Run 5 WTQ + 5 custom items (~2 min).         |
| `--endpoint`          | `http://localhost:11434/v1`           | OpenAI-compatible endpoint URL.              |
| `--model`             | `llama3.1:8b-instruct-q4_K_M`         | Model name passed in the OpenAI request.    |
| `--api-key-env`       | unset                                 | Environment variable to read API key from. |
| `--output`            | `tests/benchmarks/results/YYYY-...json`     | Results file path.                           |

### 6.3 Corpora

**WikiTableQuestions.** Loaded via HuggingFace `datasets` from the
`wikitablequestions` dataset's validation split. Filtered to
tables with 5 or more rows. The first 50 items (after filtering)
are used for the full run; `--quick` uses the first 5.

**Custom JSONL.** A hand-curated directory of JSONL files under
`tests/benchmarks/custom/`. Each line is one benchmark item with shape:

```json
{
  "id": "custom-001",
  "table": {...},
  "question": "What is ...",
  "gold": "..."
}
```

The user curates these from real use cases. The full run uses
all items in `custom/`; `--quick` uses the first 5.

### 6.4 Prompt template

The prompt is identical across formats except for the encoded
block. The template is:

```
You are answering questions about a structured data table.

Table:
<ENCODED>

Question: <QUESTION>

Answer with just the answer, no explanation.
```

Where `<ENCODED>` is the table encoded using the format being
benchmarked (`json` or `lean`) and `<QUESTION>` is the item's
question text.

### 6.5 Scoring

Normalised exact match. The answer string and the gold string are
both transformed by:

1. Lowercasing (`str.lower`).
2. Stripping leading and trailing whitespace.
3. Collapsing internal whitespace runs to a single space.
4. Removing punctuation (ASCII `string.punctuation`).

A match is a byte-wise string equality after transformation.
There is no fuzzy matching, token overlap, or LLM-as-judge in
`v0.1.0`.

### 6.6 Gate evaluation

After the loop completes:

1. **Compression ratio** =
   `1 - (sum(lean_chars) / sum(json_chars))`
   over all benchmark items. The compression gate passes iff this
   is ≥ `0.30`.
2. **Accuracy delta** = `json_accuracy - lean_accuracy`
   where each accuracy is the fraction of items where the
   normalised exact match succeeded. The accuracy gate passes iff
   this is ≤ `0.03` (i.e., LEAN is at most 3 percentage points
   worse).

`v0.1.0` ships iff both gates pass. A failing run's results JSON
is referenced in `docs/CHANGELOG.md` as evidence of the blocker.

### 6.7 Results file format

```json
{
  "run_id": "2026-04-12-001500",
  "timestamp": "2026-04-12T00:15:00Z",
  "model": "llama3.1:8b-instruct-q4_K_M",
  "endpoint": "http://localhost:11434/v1",
  "items": [
    {
      "id": "wtq-0001",
      "json_chars": 1243,
      "lean_chars": 742,
      "json_correct": true,
      "lean_correct": true,
      "json_wallclock_s": 2.41,
      "lean_wallclock_s": 2.55
    }
  ],
  "summary": {
    "compression_ratio": 0.403,
    "accuracy_json": 0.82,
    "accuracy_lean": 0.80,
    "accuracy_delta": 0.02,
    "compression_gate_pass": true,
    "accuracy_gate_pass": true,
    "overall_pass": true
  }
}
```

---

## 7. Packaging

### 7.1 `pyproject.toml`

```toml
[build-system]
requires = ["maturin>=1.4,<2.0"]
build-backend = "maturin"

[project]
name = "wick-formatter"
version = "0.1.0"
description = "Compact text formats for feeding structured data into LLM contexts."
readme = "README.md"
requires-python = ">=3.11"
license = { file = "LICENSE" }
authors = [
    { name = "wick-formatter contributors" },
]
keywords = ["llm", "format", "encoding", "lean", "mcp"]
classifiers = [
    "Development Status :: 3 - Alpha",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Operating System :: OS Independent",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3 :: Only",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Topic :: Software Development :: Libraries :: Python Modules",
    "Topic :: Text Processing :: Markup",
]
dependencies = [
    "mcp>=1.0,<2.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0,<9.0",
    "hypothesis>=6.100,<7.0",
]
benchmarks = [
    "datasets>=2.18,<3.0",
    "httpx>=0.27,<0.28",
]

[project.scripts]
wick-formatter = "wick_formatter.cli:main"

[project.urls]
Homepage = "https://github.com/EXAMPLE/wick-formatter"
Repository = "https://github.com/EXAMPLE/wick-formatter"
Changelog = "https://github.com/EXAMPLE/wick-formatter/blob/main/docs/CHANGELOG.md"

[tool.maturin]
features = ["pyo3/extension-module"]
python-source = "src"
module-name = "wick_formatter._native"
# _native is empty in v0.1.0 — the build system is wired up so
# that a future Rust extension can drop in without restructuring.
```

**Notes.**

- `requires-python = ">=3.11"` is the floor. `dict` insertion-order
  preservation is guaranteed from 3.7+, but 3.11+ gives us
  `tomllib`, `ExceptionGroup`, and clean `typing.Self` syntax. No
  reason to support older versions for a personal-time project.
- The `maturin` build backend is used even though `v0.1.0` ships
  zero Rust code. This is the "layout-ready" posture from §2.4: a
  future extension drops into `src/wick_formatter/_native/` and
  begins producing a compiled module without any `pyproject.toml`
  restructure.
- `[project.scripts]` registers the `wick-formatter` CLI entry
  point. The function `wick_formatter.cli:main` is the entry.
- The homepage / repository URLs use `EXAMPLE` as a placeholder
  until the repo has a hosted home.

### 7.2 `.gitignore` summary

The shipped `.gitignore` (already landed at the repo root) covers:

- Python build artifacts (`dist/`, `build/`, `*.egg-info/`, `*.whl`).
- Virtualenvs and Python bytecode (`venv`, `__pycache__/`, `*.pyc`).
- Compiled extensions (`*.so`, `*.dylib`, `*.dll`).
- Rust build artifacts (`target/`).
- Test and coverage output (`htmlcov/`, `coverage.xml`).
- Benchmark caches and results (`tests/benchmarks/data/`,
  `tests/benchmarks/results/`, `tests/benchmarks/cache/`).
- Dotfiles (`.*`) with a whitelist for `.gitignore`, `.gitattributes`,
  `.env-example`, `.githooks`, `.github`, `.editorconfig`.
- The `playground/` directory — brainstorming artifacts and
  design-history records that live locally but are not committed.

`Cargo.lock` is explicitly NOT ignored. `wick-formatter` is a
library + binary hybrid; the lockfile is committed so that
reproducible builds of the (future) Rust extension are possible.

---

## 8. Naming rationale

This section records why the project and its artifacts are named
as they are, so that future contributors do not re-litigate the
decisions.

### 8.1 Project name: `wick-formatter`

The bare name `wick` was the first preference — short, memorable,
and unrelated to LEAN (which is the format, not the tool). A PyPI
search during brainstorming found an existing `wick` package (a
reverse-engineering file-format helper), which made the name
unusable at the package level. `wick-formatter` was adopted as the
compromise: the primary concept is still `wick`, the package is
distinguishable, and the Python import (`wick_formatter`) is still
readable.

### 8.2 Format name: `lean`

`lean` is the name of the format, not the tool. It stands for
"LLM-Efficient Adaptive Notation" and is the name used in
fiialkod's original reference implementation. `wick-formatter`
inherits the name unchanged for compatibility and attribution
reasons — the text produced by `wick-formatter --format=lean` is
structurally the same format as the text produced by fiialkod's
reference, even though the code paths are clean-room independent.

### 8.3 MCP tool names: `wf_encode` and `wf_decode`

Short forms were chosen over the full `wick_formatter_encode` /
`wick_formatter_decode` for token efficiency in the host agent's
system prompt. A typical agent sees every tool name at least once
per context window (in the tool-list summary); long names
multiply by the number of tools and matter at the margin.

The `wf_` prefix is unambiguous once the tool is registered: host
agents see it alongside tools from other MCP servers that use
their own prefixes. A one-character collision with some other
MCP server's `wf_` tool is unlikely; if it happens, the client's
MCP plumbing handles server-scoped tool names.

The two-tool minimum (`wf_encode`, `wf_decode`) is a YAGNI call.
`wf_list_formats`, `wf_stats`, `wf_ping`, and similar tools are
deferred to `v0.2.0` pending a concrete use case.

### 8.4 Version number: `v0.1.0`

`v0.1.0` is used in preference to `v1.0.0` because this is a
personal-time project without a user base, without a production
deployment, and without a stability commitment. A `v1.0.0` claim
is a promise to consumers; `v0.1.0` explicitly signals that the
API and the wire format can still change between minor versions
if the specification requires it.

The first tagged release will be `v0.1.0` after both benchmark
gates pass (see §6.6).

---

## 9. Attribution

### 9.1 LEAN format

The LEAN format ("LLM-Efficient Adaptive Notation") was originally
designed and implemented by Denys Fiialko. The reference
implementation lives in TypeScript at:

  `https://github.com/fiialkod/lean-format`

The `wick-formatter` project is an **independent Python
implementation** of the same format. No source code, test cases,
or specification prose from the upstream repository has been
copied. The format rules and examples in this document were
written from scratch based on a structured audit of the upstream
source tree, not by paraphrasing upstream prose.

At the time of writing, `fiialkod/lean-format` is published
without an explicit license. We acknowledge the implied risk of
this (the all-rights-reserved default) and mitigate it through the
clean-room posture described above. We did not open an issue
asking for a license; the clean-room approach is pursued in
parallel to any future upstream licensing clarification.

### 9.2 Semi-tabular `~`-marker encoding

The semi-tabular encoding strategy described in §2.3 (with the
`~` marker for per-row extras) is not documented in
`fiialkod/lean-format`'s `SPEC.md`. It appears in the related
repository `fiialkod/toon-mcp-server` in the file `lean.ts`, where
it is implemented but not formally specified.

This document — `wick-formatter`'s `docs/SPEC.md` — is the first
formal specification of the `~`-marker semi-tabular encoding path.
The credit for the original implementation belongs to Denys
Fiialko; the credit for the first formal specification belongs to
`wick-formatter`.

### 9.3 Design document

The design decisions captured in this specification were developed
in a brainstorming session recorded at
`playground/braindump.txt`. After a content-filter crash
terminated the session before the design document was written, the
decisions were recovered via a three-subagent extraction pass into
`playground/brainstorm-extract/`. The consolidated recovery
document `RESUME.md` and the original per-shard extracts are the
primary source material for this specification.

### 9.4 Auditing pattern

The upstream audits that informed the KEEP list and the clean-room
boundary were conducted using the
`superpowers:auditing-untrusted-code` skill, which enforces a
write-to-disk pattern with subagents and prevents the main
session from directly ingesting potentially prompt-injection-
capable upstream content. The resulting audit trails are at:

- `/opt/playground/research/lean/audit/...`
- `/opt/playground/research/lean-ctx/audit/...`
- `/opt/playground/research/turboquant/audit/SYNTHESIS.md`

### 9.5 Contributor Covenant

The `CODE_OF_CONDUCT.md` at the repository root is the Contributor
Covenant v2.1, reproduced verbatim with the reporting-channel
placeholder cross-referenced to `SECURITY.md`. The Contributor
Covenant is available under the CC BY 4.0 license at:

  `https://www.contributor-covenant.org/`

---

**End of specification.**
