#!/usr/bin/env python3
"""Trace sb2d instruction sequences and show the stack after each step.

Feed it a string of sb2d instructions (going RIGHT) and it simulates them,
printing the stack after each instruction. Useful for verifying arithmetic,
store/retrieve sequences, and loop body logic without running the full
interpreter.

Usage: python3 ai_help/trace_stack.py '125**8+25**25**8+25**'

Supports: digits, +, -, *, /, %, :, s, #, and string literals "...".
Does NOT support direction changes, ?, T, !, @, $, _, {, }, or I/O.
"""
import sys


def trace(code: str) -> None:
    stack: list[int] = []
    i = 0
    while i < len(code):
        ch = code[i]
        desc = ch
        if ch == '"':
            i += 1
            while i < len(code) and code[i] != '"':
                if code[i] == '\\' and i + 1 < len(code):
                    esc = code[i + 1]
                    if esc == 'n':
                        stack.append(10)
                        desc = f'"\\n"->10'
                    elif esc == 'r':
                        stack.append(13)
                        desc = f'"\\r"->13'
                    elif esc == '\\':
                        stack.append(92)
                        desc = '"\\\\"->92'
                    elif esc == '"':
                        stack.append(34)
                        desc = '"\\""->34'
                    else:
                        stack.append(ord(esc))
                        desc = f'\\{esc}->{ord(esc)}'
                    i += 2
                else:
                    stack.append(ord(code[i]))
                    desc = f'{code[i]}->{ord(code[i])}'
                    i += 1
                print(f"  {desc:20s} -> {stack}")
            i += 1
            continue
        elif ch.isdigit():
            stack.append(int(ch))
        elif ch == '+':
            stack.append(stack.pop() + stack.pop())
        elif ch == '-':
            s = stack.pop()
            stack.append(stack.pop() - s)
        elif ch == '*':
            stack.append(stack.pop() * stack.pop())
        elif ch == '/':
            d = stack.pop()
            stack.append(stack.pop() // d)
        elif ch == '%':
            m = stack.pop()
            stack.append(stack.pop() % m)
        elif ch == ':':
            stack.append(stack[-1])
        elif ch == 's':
            stack[-1], stack[-2] = stack[-2], stack[-1]
        elif ch == '#':
            stack.pop()
        elif ch == ' ' or ch == '=' or ch == '|':
            i += 1
            continue
        else:
            print(f"  {ch:20s}    (unsupported, skipped)")
            i += 1
            continue
        print(f"  {desc:20s} -> {stack}")
        i += 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} '<instruction_sequence>'")
        sys.exit(1)
    trace(code=sys.argv[1])
