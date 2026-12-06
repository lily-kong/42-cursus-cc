# mazegen

A small, reusable maze generation library.

It can generate two types of mazes: **Perfect Mazes** and **Pac-Man Style Boards**.

- **Perfect Maze**: A maze in which there is exactly one path between any two cells.
- **Pac-Man Style Board**: A maze with loops and no dead ends, except within the "42" pattern. It needs at least 2 rows, 2 columns and 6 cells in total (see [Validation Rules](#validation-rules)).

## Installation

```bash
pip install mazegen-1.0.0-py3-none-any.whl
```

Requires Python 3.10 or later.

(`pydantic>=2` is installed automatically.)

## Basic Usage

```python
from mazegen import MazeGenerator

gen = MazeGenerator(width=20, height=15, seed=42)

maze = gen.generate()           # list[list[int]], accessed as maze[y][x]
path = gen.solve()              # [(0, 0), (0, 1), ...]: path from entry to exit

print(gen.solve_letters())      # "SSEEN...": movement directions as a string
```

## Custom Parameters

`width` and `height` are required. All other parameters are optional.

| Parameter | Default | Description |
|---|---|---|
| `width` | **Required** | Maze width (number of columns). Range: 1 to 1000 |
| `height` | **Required** | Maze height (number of rows). Range: 1 to 1000 |
| `seed` | Random | Random seed. The same seed produces the same maze |
| `entry` | `(0, 0)` | Entry cell coordinates `(x, y)` |
| `exit` | `(width-1, height-1)` | Exit cell coordinates `(x, y)` |
| `perfect` | `False` | Set to `True` to generate a perfect maze |
| `algorithm` | `"DFS"` | Maze generation algorithm: `"DFS"` (Depth-First Search) or `"PRIM"` (Prim's algorithm). Case-insensitive |

Example:

```python
gen = MazeGenerator(
    width=30,
    height=20,
    seed=7,
    perfect=True,
    entry=(0, 0),
    exit=(29, 19),
    algorithm="prim",
)
```

Values given as strings are converted when possible (for example `"20"` for a size, or `"0,0"` for `entry`).

You can also pass parameters as a dictionary:

```python
MazeGenerator(**{"width": 30, "height": 20})
```

If a parameter is missing, unknown or invalid, a `ValueError` is raised. See [Validation Rules](#validation-rules) for the full list.

## Validation Rules

These checks run when `MazeGenerator(...)` is created. If one of them fails, a `ValueError` is raised and no maze is generated.

| Rule | Details |
|---|---|
| Required parameters | `width` and `height` must be given |
| Size | `width` and `height` must be integers from 1 to 1000 |
| Unknown parameters | Any name that is not in the table above is rejected (this catches typos) |
| Entry and exit position | Must be inside the maze: `x` from 0 to `width-1`, `y` from 0 to `height-1` (top-left is `(0, 0)`) |
| Entry and exit must differ | `entry` and `exit` cannot be the same cell |
| Not on the "42" | `entry` and `exit` cannot be on a cell of the "42" pattern (this only applies when the pattern fits, see below) |
| Minimum size for `perfect=False` | At least 2 rows, 2 columns and 6 cells in total (enough room for two independent loops). `perfect=True` has no such limit |
| `algorithm` | Must be `"DFS"` or `"PRIM"` |
| `seed` | Must be an integer |

```python
try:
    MazeGenerator(width=1, height=5)      # perfect=False needs 2 columns or more
except ValueError as error:
    print(error)
```

## Warnings

If the maze is smaller than 9×7 cells, the "42" pattern cannot fit. This is **not** an error: the maze is generated without the pattern, `gen.pattern_cells` is an empty set, and a message is added to `gen.warnings`. The message is added as soon as the generator is created (before `generate()`), and the library never prints it by itself. Display it yourself:

```python
gen = MazeGenerator(width=7, height=5, seed=1)

for message in gen.warnings:
    print(f"Warning: {message}")
```

## Reading the Generated Maze

- `gen.maze[y][x]`: Represents the walls of each cell as a bitmask. A set bit indicates that the wall in that direction is closed.

  | Direction | Bit value |
  |---|---|
  | North (N) | `1` |
  | East (E) | `2` |
  | South (S) | `4` |
  | West (W) | `8` |

  `15` represents a cell with all four walls closed.

- `gen.solve()`: Returns the shortest path as a list of cell coordinates `(x, y)`.
- `gen.solve_letters()`: Returns the shortest path as a string of `N` / `E` / `S` / `W` letters.
- `gen.algorithm`: Returns the algorithm actually used (`"DFS"` or `"PRIM"`).
- `gen.pattern_cells`: Returns the set of cells that form the "42" pattern. If the maze is too small to accommodate the pattern, an empty set is returned.
- `gen.warnings`: Returns a list of warning messages. For example, a warning is added if the maze is smaller than 9×7 and cannot accommodate the "42" pattern (see [Warnings](#warnings)).
- `gen.seed`: Returns the actual random seed used during generation. This value is available even if no seed was explicitly provided.

Calling `generate()` again generates a new maze.

To reproduce exactly the same maze, create a new `MazeGenerator` instance with the same `seed`.

## Generating a Maze Step by Step (`generate_steps()`)

The `generate_steps()` method allows you to receive an update each time a wall is removed. This is useful when you want to animate the maze generation process.

```python
from mazegen import MazeGenerator

gen = MazeGenerator(width=20, height=15, seed=42)

count = 0
for _ in gen.generate_steps():
    count += 1

maze = gen.maze
print(f"Total steps: {count}")    # The maze is complete when the loop finishes
print(gen.solve_letters())        # Retrieve the solution after generation is complete
```

- `generate_steps()` is an iterator that yields one `step` each time a wall is removed. When fully iterated using a `for` loop, it produces the same completed maze as calling `generate()`.
- The state of the maze during generation should be read from **`gen.maze`**, not from the yielded `step`.
- Internally, `generate()` simply runs `generate_steps()` until completion. Both methods produce exactly the same maze when using the same `seed`.
- The generation algorithm (`DFS` / `PRIM`) and the handling of `perfect=False` are managed automatically by `generate_steps()`. You do not need to handle these details yourself.

### Important Notes

- Initialization takes place **when the first iteration begins**. Simply calling `generate_steps()` does not start the generation process.
- During iteration, `gen.maze` represents an **incomplete maze**. Call methods such as `solve()` only after generation has finished.
- If you stop iteration before completion, the maze remains incomplete. You can start over by calling `generate()` again.

## Errors and Exceptions

This library may raise the following exceptions:

- `ValueError`:
  Raised when the parameters break one of the [Validation Rules](#validation-rules): a missing or unknown parameter, an invalid value, an entry or exit outside the maze, on the "42" pattern or identical, or a maze that is too small for `perfect=False`.

- `RuntimeError`:
  Raised when `solve()` or `solve_letters()` is called before `generate()`, or before the generation process is complete (i.e., while the exit has not yet been reached)

When integrating this library into your application, use `try/except` as needed to handle exceptions appropriately.

### Example: Exception Handling

```python
from mazegen import MazeGenerator

try:
    gen = MazeGenerator(width=20, height=15, seed=42)

    maze = gen.generate()
    path = gen.solve()

    print(gen.solve_letters())

except ValueError as error:
    print(f"Invalid parameters: {error}")

except RuntimeError as error:
    print(f"Maze is not ready: {error}")
```