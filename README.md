# sb2d

A stack-based, two-dimensional programming language.

Programs are written on a 2D grid. An instruction pointer traverses the grid, changing direction via arrow instructions. Execution ends when the pointer exits the grid, with the top of the stack as the exit code.

## Usage

```
./sb2d source_file
```

Implemented in Python 3. No external dependencies.

## Execution Model

- The instruction pointer starts at `(row=0, col=-1)` moving **right**.
- Direction is changed with `>`, `v`, `<`, `^`.
- When the pointer leaves the grid bounds, the program exits with the top stack value as the exit code.
- Tabs are forbidden. Lines are padded with spaces to form a rectangle.

## Instruction Set

### Direction

| Instruction | Description |
|---|---|
| `>` `v` `<` `^` | Set direction to right, down, left, up |
| `?` | Up if top of stack is truthy, down if falsy |
| `T` | Right if top of stack is truthy, left if falsy |

### Stack

| Instruction | Description |
|---|---|
| `0`-`9` | Push integer literal |
| `"..."` | Push each character as its ASCII code (supports `\\`, `\"`, `\n`) |
| `_name_` | Push a string variable name (reversed if moving left or up) |
| `:` | Duplicate top |
| `s` | Swap top two |
| `o` | Push copy of second element |
| `r` | Rotate third element to top |
| `#` | Pop and discard |

### Auxiliary Stack

| Instruction | Description |
|---|---|
| `}` | Move top of main stack to aux stack |
| `{` | Move top of aux stack to main stack |
| `;` | Peek aux stack (copy top to main stack) |
| `A` | Append entire aux stack onto main stack, clearing aux |

### Arithmetic

| Instruction | Description |
|---|---|
| `+` `-` `*` `/` `%` | Pop two, push result. `/` is integer division. |

For `-`, `/`, `%`: second-to-top is the left operand, top is the right operand.

### Comparison

| Instruction | Description |
|---|---|
| `g` | Push 1 if top > second, else 0 (does not pop) |
| `l` | Push 1 if top < second, else 0 (does not pop) |
| `e` | Push 1 if top == second, else 0 (does not pop) |

### I/O

| Instruction | Description |
|---|---|
| `.` | Pop and print as character |
| `,` | Read one character from stdin, push its ASCII code (-1 on EOF) |

### Heap

| Instruction | Description |
|---|---|
| `$` | Store: `heap[pop()] = top` (pops the key, value remains) |
| `@` | Retrieve: pop key, push `heap[key]` |

### No-ops

Space (` `), `=`, and `|` do nothing. Use them to route the instruction pointer visually.

### Debug

| Instruction | Description |
|---|---|
| `p` | Print heap, aux stack, and main stack to stdout |

Any character not listed above is pushed onto the stack as-is.

## Examples

### Hello World

```
>                v
v"hello, worldn\"<     Exit
> ............ .     0 == >
```

The pointer moves right, drops down, goes left through the string literal (pushing characters), drops down again, then moves right printing each character. Exits with 0.

### Minimal Echo

```
v  .#<
>,:1+?
```

Reads a character, checks for EOF (`-1 + 1 = 0` is falsy), and either prints it and loops or exits.

### Echo (visual)

```
v           ECHO

>     v ============ <
      |              |

      ,              .
      :              #

      |              |
      > ==== 1+ ==== ?
         check EOF   |
                     |
                     v Exit
```

Same logic as minimal echo, laid out for readability. `=` and `|` are no-ops used as visual wires. Text outside the pointer's path is never executed.

### Fibonacci

```
,"0"- 1- i$ # 0 1 > : r + v
                          |
                  #       |
                  $       |
                  i       |
                          |
                  ? -1 @i <

                  #
                  > "0"+. "\n".  0 === >
```

Reads a digit from stdin, computes that many Fibonacci numbers, and prints the last one.

### Factorial

```
5 1- : : 1+ > * s 1- s o v
            +
            1
            ?    -1      <
            s
```

Computes `5!`. The loop multiplies an accumulator by a descending counter until the counter reaches 0.

## Standard Library

The `stdlib/` directory contains reusable code fragments:

- **atoi** -- Convert a null-prefixed string to an integer (`0"125"` -> `125`).
- **reverse** -- Reverse a null-prefixed string (`0"abcd"` -> `0"dcba"`).
- **itora** -- Convert an integer to a reversed, null-terminated string (`125` -> `0"521"`).

These are meant to be integrated into programs manually (there is no import mechanism).
