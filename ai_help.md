# Writing sb2d Programs: Hard-Won Notes

## Critical semantics to internalize

### `?` and `T` do NOT pop
`?` reads `stack[-1]` to decide direction but leaves the stack unchanged. Same for `T`.
This means any value you compute just for branching stays on the stack. You must
explicitly `#` it after the branch converges, or account for it in every path.

### Comparisons (`g`, `l`, `e`) do NOT pop either
They read `stack[-1]` and `stack[-2]`, then push 0 or 1 on top. The compared values
remain below. The stack grows by 1 on every comparison.

### `$` (store) pops only the key
`heap[pop()] = stack[-1]` -- the value is peeked, not popped. It remains on the stack.

### Unknown characters are pushed as-is
Any character not in the instruction set gets pushed onto the stack as the character
itself (not its ASCII code). This is a common source of silent bugs: a typo becomes
a mystery value on the stack rather than an error.

### Digits push integers, not ASCII
`9` pushes the integer 9, not 57. To print a digit as a character, add `"0"` (which
pushes 48) and then `.`.

### Exit code is `stack[-1]`
When the pointer leaves the grid, `sys.exit(stack[-1])` runs. If the stack is in an
unexpected state, you get a surprising exit code. Always ensure the top of stack is
the intended exit value (typically 0) on the exit path.

## The #1 difficulty: column alignment

This is by far the biggest source of bugs. Everything else is manageable once you
understand the semantics; alignment is what will actually waste your iterations.

When the pointer changes direction vertically (`v`, `^`, `?`, `T`), it continues in
the **exact same column**. The target cell on the destination row must be at that
precise column index. Off-by-one errors are silent -- the pointer hits a space or the
wrong instruction and the program does something completely different with no error.

**Do not trust manual character counting. You will get it wrong.** Strings like `"0"`
are 3 characters wide, not 1. Escape sequences like `"\n"` are 4 characters in source.
Multi-char instructions like `1-` or `:1+` shift everything to the right.

### Methodology: build column-first

Instead of writing a line and hoping the columns land right, work in this order:

1. **Decide the key columns first.** Identify which columns need vertical connections
   (loop branch, loop re-entry, exit path) and assign them explicit column numbers.
2. **Build each row to hit those columns exactly.** Pad with spaces or `=` as needed.
   If the body is too long to fit, adjust the column assignments.
3. **Verify with a script before running.** Never skip this step.

### Verification script

Use this after every edit, before running:

```python
python3 -c "
lines = open('program').read().splitlines()
for i, l in enumerate(lines):
    for ch in '<>v^?|':
        idx = l.find(ch)
        while idx != -1:
            print(f'  row {i} col {idx}: {ch}')
            idx = l.find(ch, idx+1)
"
```

Check that every vertical pair (a `v` on one row and the target `>`, `<`, `#`, etc.
on another row) shares the same column number. If they don't, fix it before doing
anything else.

### Why this is so hard

- String literals inflate unpredictably: `"hello"` is 7 source columns, `"\n"` is 4.
- There's no assembler or grid visualizer -- you're manually computing character offsets.
- Errors are silent: the pointer enters a no-op region and drifts off-grid, giving a
  wrong exit code with no diagnostic.
- A fix to one row's content shifts all columns to its right, breaking every vertical
  connection through that region.

### Loops require careful entry/re-entry design
A loop typically looks like:

```
    v         <     row 0: loopback path (left to v, drop into body)
    > body    ?     row 1: loop body ending with conditional
              |     row 2: exit path
         0 == >     row 3: set exit code, leave grid
```

The `?` goes UP on truthy (loop) and DOWN on falsy (exit).

The problem: if `?` doesn't pop, the re-entry path must include `#` to clean up the
check value. But the first entry into the loop must NOT hit that `#` (or must tolerate
it).

**Two solutions for the first-entry-vs-re-entry `#` problem:**

1. **Push a sacrificial duplicate before the loop.** If the loop body starts with `#`,
   push the initial value twice so the first `#` harmlessly pops the extra copy. On
   re-entry, `#` pops the conditional's leftover. Simple and reliable.

2. **Enter the loop body at different columns.** First entry drops past `#`; loopback
   drops onto `#`. Requires two vertical paths and more grid space.

Solution 1 is almost always better.

### No-ops are structural, not decorative
` `, `=`, and `|` are no-ops. Use them intentionally:
- `=` for horizontal wiring (visually distinct from spaces)
- `|` for vertical wiring
- Spaces for empty regions

They help you (and readers) see the pointer's intended path. But remember: the pointer
doesn't care about your visual intent. If it's at that cell, the instruction executes
(or doesn't, for no-ops), regardless of what you meant.

### Text outside the pointer's path is inert
Characters the pointer never visits have no effect. You can place comments anywhere
the pointer won't reach. The existing examples use this freely.

## Practical patterns

### Print a single-digit integer
```
:"0"+.
```
Duplicates the value (so it's not consumed), adds 48 (ASCII '0'), prints as char.

### Print a newline
```
"\n".
```
Pushes 10 (newline ASCII), prints as char.

### Read a single-digit integer from stdin
```
,"0"-
```
Reads a character, subtracts 48 to get the integer value.

### EOF check on input
```
,:1+?
```
Read char. Dup, add 1. If input was EOF (-1), result is 0 (falsy, go down). Otherwise
truthy (go up to process). Remember to `#` the check value after branching.

### Loop counter (count down from N)
```
> NN v                <
     >#:"0"+."\n".1-:1+?
                        |
                   0 == >
```
Push N twice (sacrificial dup). Loop: `#` pop leftover, `:` dup counter, print it,
`1-` decrement, `:1+` dup and add 1 for zero-check, `?` branch. When counter is -1,
`:1+` yields 0 (falsy), exit down.

### Heap as named variable
```
"a" _varname_ $
```
Pushes value, pushes variable name string, `$` stores `heap[varname] = value`.
Retrieve with `@_varname_` (pushes name, `@` pops it and pushes heap value).

## Common mistakes (ranked by how much time they waste)

1. **Column misalignment on vertical transitions.** This is the #1 time sink. Always
   verify with the script above after every edit. Do not eyeball it.

2. **Forgetting `?`/`T` don't pop.** You end up with growing stack garbage. Always
   plan where the leftover gets discarded.

3. **First loop iteration hitting cleanup code.** The `#` that cleans up the branch
   check value will also fire on the first entry. Use the sacrificial-duplicate
   pattern.

4. **Editing one row and breaking another.** Inserting or removing characters on a row
   shifts all columns to its right. Every vertical connection through that row must
   be rechecked. This is the second biggest time sink after initial alignment.

5. **Confusing character push vs integer push.** Digits 0-9 push integers. Unrecognized
   characters push the character object. `"0"` pushes the integer 48 (ord('0')).
   These are different types and mixing them causes subtle bugs.

6. **Assuming direction after a no-op.** No-ops don't change direction. The pointer
   keeps its current heading. A `|` does NOT mean "go vertical" -- it's purely visual.

7. **Forgetting that `$` keeps the value on the stack.** After storing to heap, the
   value is still there. Pop it with `#` if you don't need it.

## Debugging

Use `p` to dump the full interpreter state (heap, aux stack, main stack) to stdout
at any point in execution. Place it on the pointer's path where you want to inspect.
