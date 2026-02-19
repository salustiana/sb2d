# Writing sb2d Programs: Hard-Won Notes

## Helper tools

The `ai_help/` directory contains scripts for building and debugging programs:

- `verify_alignment.py <file>` -- Print row/col of every directional char. Run after every edit.
- `grid_builder.py` -- `Grid` class for programmatic grid construction with conflict detection.
- `trace_stack.py '<code>'` -- Simulate an instruction sequence and print stack after each step.
- `test_server.py [port]` -- Minimal HTTP server for testing socket syscalls.

## Critical semantics to internalize

### `?` and `T` do NOT pop
`?` reads `stack[-1]` to decide direction but leaves the stack unchanged. Same for `T`.
This means any value you compute just for branching stays on the stack. You must
explicitly `#` it after the branch converges, or account for it in every path.

### Comparisons (`g`, `l`, `e`) do NOT pop either
They read `stack[-1]` and `stack[-2]`, then push 0 or 1 on top. The compared values
remain below. The stack grows by 1 on every comparison.

### `$` (store) evaluation order
The Python implementation is `heap[stack.pop()] = stack[-2]`. Due to Python's bytecode
evaluation order, `stack[-2]` is evaluated BEFORE `stack.pop()`. So `$` reads the
value from the original stack, then pops the key.

For stack `[..., value, key]`: `$` stores `heap[key] = value`, pops `key`, leaves
`value` on the stack. The value is NOT consumed.

### `@` (retrieve) is just pop-and-lookup
`stack.append(heap[stack.pop()])`. Push the key first, then `@`.
Correct: `_name_ @`. Wrong: `@ _name_`.

### `_name_` syntax limitations
Variable names are delimited by `_`. The parser collects characters between the opening
and closing `_`. This means:
- **Names CANNOT contain underscores.** `_socket_connect_` parses as `_socket_` (name
  "socket") then `connect` (five individual char pushes) then `_` (starts another name).
- **Adjacent names need separators.** `_foo__bar_` parses as `_foo_` then `_bar_`, which
  is correct. But `@_foo_` is `@` (pops current top) then `_foo_` (pushes "foo") --
  the `@` fires too early. Use `_foo_@` (push "foo" then retrieve) or `_foo_ @` with a space.
- **Direction-aware:** going LEFT or UP, the collected word is reversed. `_abc_` going
  LEFT pushes "cba". For single-char names this doesn't matter.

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

### `?` goes DOWN on exit, not right
When `?` sends the pointer DOWN (falsy), the pointer continues in the DOWN direction.
The exit path must include a `>` to redirect horizontally before pushing the exit code
and leaving the grid. Forgetting this causes the pointer to fall through additional
rows or exit the grid going down at an unexpected column.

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

### Methodology: build programs with `grid_builder.py`

For anything beyond trivial programs, use `ai_help/grid_builder.py`:

1. **Compute column positions arithmetically** from the lengths of instruction segments.
   Define each segment as a Python string and use `len()`.
2. **Place segments on the grid** with `grid.place(row, col, text)`. The builder will
   catch conflicts and overflows.
3. **Call `grid.verify()`** to print all directional characters with positions.
4. **Check that every vertical pair shares the same column number.**

Never hand-edit a grid file directly. Always regenerate from the builder script.

### Verification

Run `ai_help/verify_alignment.py` after every edit:

```
python3 ai_help/verify_alignment.py examples/my_program
```

### Why this is so hard

- String literals inflate unpredictably: `"hello"` is 7 source columns, `"\n"` is 4.
- There's no assembler or grid visualizer -- you're manually computing character offsets.
- Errors are silent: the pointer enters a no-op region and drifts off-grid, giving a
  wrong exit code with no diagnostic.
- A fix to one row's content shifts all columns to its right, breaking every vertical
  connection through that region.

## Loop patterns

### Standard loop (2 rows + bridge)

```
    v         <     row 0: bridge (loopback going left to v, drop into body)
    > # body  ?     row 1: loop body ending with conditional
              |     row 2: exit routing
         0 == >     row 3: set exit code, leave grid
```

`?` goes UP on truthy (loop) and DOWN on falsy (exit).

The `#` at the start of the body pops the leftover from `?` (which doesn't pop).
On first entry, use a **sacrificial duplicate** (push an extra value before the loop
so the first `#` has something to eat).

### Left-traversal work on the bridge row

When the bridge row goes LEFT (from `<` back to `v`), instructions on that row
execute in **right-to-left order**. This is useful for putting loop "work" on the
bridge row, but requires careful instruction ordering.

To execute `A B C` in that order on a left-traversal, write them on the grid
(left-to-right) as `C B A`. The pointer going right-to-left encounters `A` first,
then `B`, then `C`.

**Direction-aware operations on left-traversal:**
- `_name_@`: On grid (L-to-R) write `@_name_`. Pointer going R-to-L reads `_name_`
  (pushes name) then `@` (retrieves). Correct.
- `_name_$`: On grid (L-to-R) write `$_name_`. Pointer going R-to-L reads `_name_`
  (pushes name) then `$` (stores). Correct.
- `1-`: On grid (L-to-R) write `-1`. Pointer reads `1` then `-`. Correct.

### Multi-branch pattern (FizzBuzz style)

For sequential checks with detour paths (print something, then rejoin):

```
Row 0: > [init] v          <       (bridge: skip detour, going left to v)
Row 1:          > # body   ?       (main row: check, ? branches)
Row 2:          > # detour ^       (action row: do work, ^ back up)
```

When `?` goes UP (skip): row 0 catches with `>#` (pop check value), routes right
to `v`, drops back to row 1.

When `?` goes DOWN (act): row 2 catches with `>#` (pop check value), executes the
detour, `^` returns to row 1 at the merge point.

Both paths converge at the same column with `>` on row 1.

## Practical patterns

### Print a single-digit integer
```
:"0"+.
```

### Print a newline
```
"\n".
```

### Read a single-digit integer from stdin
```
,"0"-
```

### Push a multi-digit number
Can only push single digits (0-9). Build larger numbers with arithmetic:
```
25*       -> 10
25*::**   -> 1000    (10, dup, dup, mul, mul)
125**8+25**25**8+25**  -> 18080
```
Use `ai_help/trace_stack.py` to verify: `python3 ai_help/trace_stack.py '25*::**'`

### EOF check on input
```
,:1+?
```
Read char. Dup, add 1. If input was EOF (-1), result is 0 (falsy, go down). Otherwise
truthy (go up to process). Remember to `#` the check value after branching.

### Heap store and retrieve (going RIGHT)
```
value _name_ $ #    store value in heap["name"], pop value
_name_ @            retrieve heap["name"]
```
Note the ordering: push key, then `$` or `@`. NOT `@_name_` (that calls `@` before
the key is on the stack).

### Heap store and retrieve (going LEFT)
On the grid (left-to-right), write:
```
$_name_     store (pointer reads R-to-L: _name_ then $)
@_name_     retrieve (pointer reads R-to-L: _name_ then @)
```

### Syscalls
```
_sockconn_ !    socket connect (pop port, pop host, push fd)
_sockwr_ !      socket write (pop fd, pop null-terminated bytes, push sent)
_sockrd_ !      socket read (pop size, pop fd, push bytes then count)
_sockcl_ !      socket close (pop fd, push 0 or -1)
```
The `!` instruction pops a syscall name and dispatches.

## Common mistakes (ranked by how much time they waste)

1. **Column misalignment on vertical transitions.** This is the #1 time sink. Always
   verify with `ai_help/verify_alignment.py` after every edit. Do not eyeball it.

2. **Forgetting `?`/`T` don't pop.** You end up with growing stack garbage. Always
   plan where the leftover gets discarded.

3. **First loop iteration hitting cleanup code.** The `#` that cleans up the branch
   check value will also fire on the first entry. Use the sacrificial-duplicate
   pattern.

4. **Wrong order for `@` and `$`.** Push the key FIRST, then `@` or `$`. Writing
   `@_name_` is wrong -- `@` fires before `_name_` pushes the key. Write `_name_@`.

5. **Left-traversal instruction order.** When the pointer goes LEFT, grid characters
   are read right-to-left. To execute `A B C` in order, write `C B A` on the grid.
   Use `ai_help/trace_stack.py` to verify sequences.

6. **Variable names with underscores.** `_name_` uses `_` as delimiter. Names cannot
   contain underscores. Syscall names use short forms: `sockconn`, `sockwr`, etc.

7. **Editing one row and breaking another.** Inserting or removing characters on a row
   shifts all columns to its right. Every vertical connection through that row must
   be rechecked. Use the grid builder to regenerate rather than hand-editing.

8. **Confusing character push vs integer push.** Digits 0-9 push integers. Unrecognized
   characters push the character object. `"0"` pushes the integer 48 (ord('0')).

9. **Assuming direction after a no-op.** No-ops don't change direction. The pointer
   keeps its current heading. A `|` does NOT mean "go vertical" -- it's purely visual.

10. **Forgetting that `$` keeps the value on the stack.** After storing to heap, the
    value is still there. Pop it with `#` if you don't need it.

11. **Forgetting `>` on the exit path after `?`.** When `?` sends the pointer DOWN,
    the direction remains DOWN. Without a `>` to redirect, the pointer falls through
    rows and exits at the wrong place with the wrong stack state.

## Debugging

Use `p` to dump the full interpreter state (heap, aux stack, main stack) to stdout
at any point in execution. Place it on the pointer's path where you want to inspect.

For stack arithmetic, use `ai_help/trace_stack.py` to simulate sequences offline
without running the full interpreter.
