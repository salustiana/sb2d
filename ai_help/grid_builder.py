#!/usr/bin/env python3
"""Grid builder for sb2d programs.

Provides a Grid class that tracks exact cell positions and catches
conflicts and overflows at build time rather than at runtime.

Usage:
    from grid_builder import Grid

    g = Grid(width=40, height=4)
    g.place(row=0, col=0, text="> 9v")
    g.place(row=1, col=3, text=">#body?")
    print(g.render())
    g.verify()        # prints all directional chars with positions
    g.write("output_file")
"""


class Grid:
    def __init__(self, width: int, height: int) -> None:
        self.w = width
        self.h = height
        self.cells: list[list[str]] = [[" "] * width for _ in range(height)]

    def place(self, row: int, col: int, text: str) -> None:
        """Place a string on the grid at (row, col). Raises on conflict or overflow."""
        for i, ch in enumerate(text):
            c = col + i
            if c >= self.w:
                raise ValueError(
                    f"Overflow at ({row},{c}): grid width is {self.w}"
                )
            if row >= self.h:
                raise ValueError(
                    f"Overflow at ({row},{c}): grid height is {self.h}"
                )
            old = self.cells[row][c]
            if old != " " and old != ch:
                raise ValueError(
                    f"Conflict at ({row},{c}): existing '{old}' vs new '{ch}' "
                    f"from text {text!r}"
                )
            self.cells[row][c] = ch

    def render(self) -> str:
        """Render grid as a string with trailing spaces stripped."""
        lines = ["".join(row).rstrip() for row in self.cells]
        while lines and lines[-1] == "":
            lines.pop()
        return "\n".join(lines) + "\n"

    def verify(self) -> None:
        """Print the position of every directional character."""
        for i, row in enumerate(self.cells):
            line = "".join(row)
            for ch in "<>v^?T":
                idx = line.find(ch)
                while idx != -1:
                    print(f"  row {i:2d} col {idx:3d}: {ch}")
                    idx = line.find(ch, idx + 1)

    def write(self, path: str) -> None:
        """Write the rendered grid to a file."""
        with open(path, "w") as f:
            f.write(self.render())
        print(f"Written to {path}")
