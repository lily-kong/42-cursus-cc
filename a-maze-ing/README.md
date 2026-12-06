*This project has been created as part of the 42 curriculum by thaga, yakong.*

# A-Maze-ing

## Description

A-Maze-ing is a maze generator written in Python 3.10+. It reads a configuration
file, generates a maze with one of two algorithms (randomized depth-first search
or randomized Prim), writes it to a file using a hexadecimal wall encoding, and
shows it in the terminal with an animated, colour-themed display and an
interactive menu.

The goals of the project are to practise:

- **Algorithms**: maze generation (randomized DFS, randomized Prim, braiding)
  and shortest-path search (BFS).
- **Code quality**: type hints, docstrings, flake8 and mypy.
- **Error handling**: the program never crashes on bad input.
- **Reusable design**: the maze generation logic lives in a standalone,
  pip-installable package (`mazegen`) that does not depend on the rest of the
  program.

### Overview

- Two modes:
  - **Perfect maze** (`PERFECT=True`): exactly one path between any two cells.
  - **Pac-Man style board** (`PERFECT=False`, default of the library): fully
    connected, at least two independent loops, open corners and centre, no 3×3
    open areas, and only two dead ends, both forced by the shape of the "42"
    pattern.
- **Two generation algorithms**, selected with the `ALGORITHM` key: `DFS`
  (default) or `PRIM`. Both work in both modes.
- A visible **"42" pattern** made of fully closed cells is drawn in the centre
  of the maze.
- **Reproducible** results with a random seed (`SEED` key).
- **Shortest path** from entry to exit computed with BFS, written to the output
  file and optionally displayed.
- **Interactive terminal display**: animated generation, regenerate, show/hide
  the shortest path, change the colour theme.

## Instructions

### Requirements

- Python 3.10 or later
- pip (dependencies: `pydantic>=2`, `flake8`, `mypy`, `pytest`, `build`)
- A terminal that supports ANSI 256 colours and Unicode block characters

### Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
make install
```

### Running

```bash
make run                              # python3 a_maze_ing.py config.txt
python3 a_maze_ing.py my_config.txt   # use another configuration file
```

The program takes exactly one argument: the configuration file. It generates
the maze (with the generation animation), writes it to `OUTPUT_FILE`, and then
opens the interactive menu:

| Key | Action                                                     |
|-----|------------------------------------------------------------|
| 1   | Generate a new maze (the output file is overwritten)       |
| 2   | Show / hide the shortest path                              |
| 3   | Cycle the wall colour (Green, Yellow, Red, Blue)           |
| 4   | Exit                                                       |

Any other input prints an error and waits for ENTER. `Ctrl-C` / `Ctrl-D` exit
quietly.

### Building the `mazegen` package from source

Everything needed to rebuild the package is in the repository
(`pyproject.toml` + `mazegen/`). In a fresh virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install build
python3 -m build          # creates dist/mazegen-1.0.0-py3-none-any.whl and .tar.gz
# or simply: make package (also copies the .whl to the repository root)
```

### Makefile targets

| Target             | Description                                                        |
|--------------------|--------------------------------------------------------------------|
| `make` / `make all`| Same as `make run`                                                 |
| `make install`     | Install the dependencies                                           |
| `make run`         | Run the program with `config.txt`                                  |
| `make debug`       | Run the program under `pdb`                                        |
| `make clean`       | Remove `__pycache__`, `.mypy_cache`, `.pytest_cache`, `build`, `dist`, `*.egg-info` |
| `make lint`        | Run flake8 and mypy with the flags required by the subject         |
| `make lint-strict` | Run flake8 and `mypy --strict`                                     |
| `make package`     | Build the `mazegen` package and copy the `.whl` to the repository root |

mypy flags used by `make lint`:

| Flag                       | Meaning                                                                 |
|----------------------------|-------------------------------------------------------------------------|
| `--warn-return-any`        | Warn when a function declared to return a non-`Any` type returns `Any`  |
| `--warn-unused-ignores`    | Warn about `# type: ignore` comments that are no longer needed          |
| `--ignore-missing-imports` | Ignore errors for imports that cannot be resolved (libraries without type information, not installed, or misspelled) |
| `--disallow-untyped-defs`  | Disallow functions with no type annotations, or with only partial ones (a missing parameter or return type) |
| `--check-untyped-defs`     | Type-check the body of functions even if they have no annotations       |

The linters also read their own configuration files: `.flake8` (flake8) and
`[tool.mypy]` in `pyproject.toml` (mypy). Both exclude `.venv`, `build`, `dist`, etc., so a virtual environment created inside the repository is not linted.

### Error handling

The program never crashes. For any of the following it prints a clear message
prefixed with `Error:` to **stderr** and exits with status **1**:

- wrong number of command-line arguments
- configuration file missing, unreadable, or larger than 1 MiB
- syntax errors (line without `=`, empty key or value, duplicate key)
- missing required keys or unknown keys
- invalid or impossible values (non-integer or out-of-range size, invalid
  `SEED`, unknown `ALGORITHM`, entry/exit outside the maze, entry == exit,
  entry/exit on the "42" pattern, board too small for loops)
- output file name too long or output file not writable

Validation errors from pydantic are reformatted into one readable line per
problem.

If the maze is too small to contain the "42" pattern, this is **not** an error:
the maze is generated without it and a warning is printed to stderr (see
[Validation rules](#validation-rules)).

## Configuration file

A default configuration file, `config.txt`, is included at the root of the
repository.

### Format

- One `KEY=VALUE` pair per line. Spaces around the key and the value are
  stripped.
- Empty lines and lines starting with `#` are ignored. Comments must be on
  their own line: `WIDTH=20 # width` is an error, because the value would be
  `20 # width`.
- Keys must be written in **upper case** exactly as listed below.
- Every key may appear only once.
- Unknown keys are rejected (this catches typos such as `SEDD=3`).

### Complete example (`config.txt`)

```ini
# A-Maze-ing default configuration
WIDTH=20
HEIGHT=15
ENTRY=0,0
EXIT=19,14
OUTPUT_FILE=maze.txt
PERFECT=True
ALGORITHM=PRIM
# SEED=42
```

### Keys

| Key           | Required | Format / range               | Description                                                   |
|---------------|----------|------------------------------|---------------------------------------------------------------|
| `WIDTH`       | yes      | integer, 1–1000              | Number of columns                                             |
| `HEIGHT`      | yes      | integer, 1–1000              | Number of rows                                                |
| `ENTRY`       | yes      | `x,y`                        | Entry cell (top-left is `0,0`)                                |
| `EXIT`        | yes      | `x,y`                        | Exit cell                                                     |
| `OUTPUT_FILE` | yes      | 1–255 characters             | Path of the output file                                       |
| `PERFECT`     | yes      | `True` / `False`             | `True`: perfect maze. `False`: braided Pac-Man style board    |
| `SEED`        | no       | integer                      | Random seed. If omitted, a random seed is chosen              |
| `ALGORITHM`   | no       | `DFS` or `PRIM` (case-insensitive) | Generation algorithm. Default: `DFS`                    |

If a required key is missing, the program refuses to run and lists the missing
keys.

### Validation rules

- `ENTRY` and `EXIT` must be inside the maze and must be different cells.
- `ENTRY` and `EXIT` must not be on a cell of the "42" pattern.
- With `PERFECT=False`, the maze needs at least 2 rows, 2 columns and 6 cells
  in total (enough room for two independent loops).
- If the maze is smaller than 9×7, the "42" pattern cannot fit. The maze is
  still generated without it, and a warning is printed to stderr.

### Pac-Man board requirements (`PERFECT=False`)

| Requirement                         | How it is guaranteed                                                    |
|-------------------------------------|-------------------------------------------------------------------------|
| Full connectivity                   | Built on top of a perfect maze (DFS or Prim); braiding only removes walls |
| Four corners and centre open        | The "42" is centred so that the middle cell is the gap between the 4 and the 2; corners are never pattern cells |
| At least two independent loops      | Loops are counted (`passages − cells + 1`) and walls are removed until there are ≥ 2 |
| No 3×3 open area                    | Every wall removal is checked and undone if it would create one         |
| Dead ends rare (the "42" excluded)  | Every dead end that can be opened is opened (see below)                 |

## Output file format

One hexadecimal digit per cell, one line per maze row. After the maze rows come
an empty line, the entry, the exit and the shortest path. Every line ends with
`\n` (enforced on every OS).

```text
<row 0: WIDTH hex digits>
...
<row HEIGHT-1: WIDTH hex digits>

<entry x,y>
<exit x,y>
<shortest path as N/E/S/W letters>
```

Each digit encodes the **closed** walls of a cell (bit set = wall closed). The
digits are written in lower case (`a`–`f`).

| Bit     | Direction | Value |
|---------|-----------|-------|
| 0 (LSB) | North     | 1     |
| 1       | East      | 2     |
| 2       | South     | 4     |
| 3       | West      | 8     |

For example, `9` (`1001`) means the north and west walls are closed, and `f`
is a fully closed cell (a cell of the "42" pattern). Neighbouring cells always
agree on their shared wall, and the outer border is always closed.

## Maze generation algorithms

Generation is a pipeline of up to three steps:

1. **Carve a spanning tree** over all free cells with the algorithm chosen by
   `ALGORITHM` (`DFS` or `PRIM`). The result is a perfect maze.
2. If `PERFECT=False`, **braid** the maze: remove extra walls to create loops
   and remove dead ends (see below).
3. Compute the **shortest path** with BFS (on demand).

Both carving algorithms start with every wall closed, mark the cells of the
"42" pattern as visited before they start (so the pattern's walls are never
removed), use the generator's own seeded random number generator, and `yield`
after each removed wall so the display can animate them.

### Algorithm 1: randomized depth-first search (`ALGORITHM=DFS`, default)

The "recursive backtracker", implemented with an **explicit stack** instead of
recursion.

1. Start from the entry cell and mark it as visited.
2. Look at the cell on top of the stack and collect its unvisited neighbours.
3. If there is at least one, pick one at random, remove the wall between the
   two cells, mark the neighbour as visited and push it onto the stack.
4. Otherwise, pop the current cell (backtrack).
5. Stop when the stack is empty.

### Algorithm 2: randomized Prim (`ALGORITHM=PRIM`)

Prim's algorithm grows the maze from a visited region and a list of *frontier*
walls (walls between a visited cell and an unvisited one).

1. Start from the entry cell, mark it as visited and add its walls towards
   unvisited neighbours to the frontier list.
2. Pick a random wall from the frontier (swapped with the last element and
   popped, so the pick is O(1)).
3. If the cell behind that wall has been visited in the meantime, discard the
   wall. Otherwise remove it, mark that cell as visited and add its own walls
   towards unvisited neighbours to the frontier.
4. Stop when the frontier is empty.

### Comparison of the two algorithms

Both visit every free cell exactly once and produce a spanning tree, so both
give a valid perfect maze. They differ in the shape of the result. Measured on
40 perfect mazes of 40×30 cells (entry top-left, exit bottom-right):

| Property                     | DFS                              | Prim                                 |
|------------------------------|----------------------------------|--------------------------------------|
| Look                         | Long winding corridors, few branches | Many short branches, "bushy"     |
| Average solution length      | 373 steps                        | 75 steps (the minimum is 68)         |
| Dead ends (share of cells)   | about 10 %                       | about 32 %                           |

### Non-perfect mode (`PERFECT=False`): braiding

The perfect maze (from either algorithm) is then "braided" to add loops:

- Every dead end (a cell with three closed walls) gets one extra wall removed,
  in random order. Removing one wall can fix two dead ends at once, so each
  dead end is checked again before it is processed.
- A wall is only removed if this does **not** create a 3×3 open area
  (corridors may be 2 cells wide, never 3). If it would, the wall is restored
  and another direction is tried.
- The number of independent loops is computed as
  `passages − free_cells + 1`. If it is below 2, extra walls are removed until
  there are at least two loops.
- Two cells next to the "2" of the pattern are enclosed by pattern cells on
  three sides, so they are always dead ends and cannot be opened without
  breaking the "42". These are the only dead ends left: in our test runs (both
  algorithms, 11 different sizes including 9×7, 18×18, 50×40, 9×50 and 40×9,
  25 seeds each), every board had exactly these two.

Starting from a perfect maze is safe: removing walls never breaks
connectivity, so every free cell stays reachable.

### Shortest path

The shortest path is computed with a **breadth-first search** from the entry,
recording the parent of every visited cell, then walking back from the exit.
Because every move has the same cost, BFS always finds a shortest path, even
when the maze has loops.

### Reproducibility

Each generator owns its own `random.Random(seed)` instance, so the same seed
and the same `ALGORITHM` always give the same first maze, independently of any
other code that uses `random`. Changing the algorithm changes the maze. A new
maze generated with menu option 1 continues the same random sequence, so it
differs from the first one, but the whole sequence is reproducible from the
seed.

### Why these algorithms

- **DFS** is simple to implement, test and explain. It produces long, winding
  corridors with few branches, so the solution is not obvious at a glance.
- **Prim** is just as simple and gives a very different style (short branches,
  many dead ends before braiding). Having both shows that the carving step can
  be swapped without touching braiding, solving, output or display.
- Seeding the random generator makes results reproducible.
- Pre-marking the "42" cells as visited is an easy way to protect the pattern
  with either algorithm.
- DFS uses an explicit stack and Prim a plain list, so neither is limited by
  Python's recursion limit (both tested with a 1000×1000 maze).
- A perfect maze is a good base for braiding, because it is guaranteed to be
  fully connected.
- Written as Python generators (`yield` after each carved wall), the same code
  is used both for instant generation and for the step-by-step animation.

## Display

The maze is drawn in the terminal with ANSI 256-colour escape codes and Unicode
block characters (`▀ ▄ █`), in a retro "DOS" style.

- **Layout**: a title banner, a *Maze information* panel (size, start, exit,
  current wall theme, solution visible/hidden), the maze itself, and the
  control menu.
- **Walls**: each cell is 3 characters wide. Wall junctions are chosen from the
  walls meeting at each corner, so the lines join cleanly.
- **Wall colours** (menu option 3): *Green*, *Yellow*, *Red* and *Blue*. The
  "42" pattern is filled with `▒` and changes colour together with the walls.
- **Entry / exit**: the entry is marked with an `▀` in yellow and the exit
  (the goal) with an `▀` in red.
- **Shortest path** (menu option 2): drawn in purple. Each path cell uses a
  symbol that matches the directions it connects to (straight or corner), so
  the path looks like a continuous line.
- **Animation**: see [Bonus](#bonus).

## Checking the output

The subject provides `maze_analyzer.py`. It checks that the wall encoding of an
output file is coherent and reports whether the maze is perfect or a playable
board:

```bash
python3 a_maze_ing.py config.txt     # writes maze.txt, then press 4 to quit
python3 maze_analyzer.py maze.txt
```

## Reusable module: `mazegen`

The generation logic is a standalone class, `MazeGenerator`, in its own
package. It contains no `print`, no file access and no display code: it takes
parameters and returns data. Build it with `make package`; the file
`mazegen-1.0.0-py3-none-any.whl` is copied to the repository root.

### Install

```bash
pip install mazegen-1.0.0-py3-none-any.whl
```

Requires Python 3.10+ (`pydantic>=2` is installed automatically). The package
ships a `py.typed` marker, so mypy uses its type hints.

### Basic example

```python
from mazegen import MazeGenerator

gen = MazeGenerator(width=20, height=15, seed=42)
maze = gen.generate()           # list[list[int]], indexed maze[y][x]
path = gen.solve()              # [(0, 0), (0, 1), ...]  entry -> exit
print(gen.solve_letters())      # "SSEEN..."  (N / E / S / W)
```

### Parameters

`width` and `height` are required; everything else is optional. Values may
also be strings that can be converted (`"20"`, `"0,0"`).

| Parameter   | Default                | Meaning                                       |
|-------------|------------------------|-----------------------------------------------|
| `width`     | **required**           | Number of columns (1–1000)                    |
| `height`    | **required**           | Number of rows (1–1000)                       |
| `seed`      | random                 | Same seed gives the same maze                 |
| `entry`     | `(0, 0)`               | Entry cell `(x, y)`                           |
| `exit`      | `(width-1, height-1)`  | Exit cell `(x, y)`                            |
| `perfect`   | `False`                | `True` for a perfect maze                     |
| `algorithm` | `"DFS"`                | `"DFS"` or `"PRIM"` (case-insensitive)        |

```python
gen = MazeGenerator(width=30, height=20, seed=7, perfect=True,
                    entry=(0, 0), exit=(29, 19), algorithm="prim")
gen = MazeGenerator(**{"width": 30, "height": 20})   # a dict works too
```

### Reading the result

- `gen.maze[y][x]`: wall bits of a cell (`N=1, E=2, S=4, W=8`; `15` = fully
  closed).
- `gen.solve()`: shortest path as a list of `(x, y)` cells.
- `gen.solve_letters()`: shortest path as an `N/E/S/W` string.
- `gen.pattern_cells`: set of cells forming the "42" (empty if omitted).
- `gen.warnings`: messages, e.g. when the maze is too small for the "42".
- `gen.seed`: the seed actually used (useful when none was given).
- `gen.algorithm`: the algorithm actually used (`"DFS"` or `"PRIM"`).
- `gen.generate_steps()`: a generator that yields after each removed wall
  (carving and braiding), for animations or step-by-step visualisation. During
  iteration `gen.maze` holds the unfinished maze; call `solve()` only after the
  loop has ended. `generate()` simply runs it to the end.

Calling `generate()` again builds a new maze. To reproduce a maze exactly,
create a new `MazeGenerator` with the same seed.

### Exceptions

- `ValueError`: missing `width`/`height`, unknown parameter name or invalid
  value (pydantic's `ValidationError` is a subclass of `ValueError`).
- `RuntimeError`: `solve()` or `solve_letters()` called before `generate()`,
  or while the generation is still running and the exit cannot be reached yet.

```python
try:
    gen = MazeGenerator(width=20, height=15, seed=42)
    gen.generate()
    print(gen.solve_letters())
except ValueError as error:
    print(f"Invalid parameters: {error}")
```

### What is reusable, and how

| Part                                   | Reusable?        | Notes                                                    |
|----------------------------------------|------------------|----------------------------------------------------------|
| `mazegen/` (`MazeGenerator`)           | **yes**          | Pure data in, data out. Install the wheel and `from mazegen import MazeGenerator` |
| `mazegen/maze_param.py` (`MazeParams`) | internal         | Parameter validation used by `MazeGenerator`; not exported by the package |
| `app/parser.py`                        | project-specific | Parses the `KEY=VALUE` configuration file                |
| `app/output.py`                        | project-specific | Writes the hexadecimal output file                       |
| `app/display.py`                       | project-specific | Terminal rendering, animation and interactive menu       |
| `a_maze_ing.py`                        | project-specific | Entry point: reads the config and runs the program       |

Dependencies go in one direction only: the program depends on `mazegen`, and
`mazegen` never depends on the program.

## Project structure

```text
.
├── a_maze_ing.py           # entry point
├── app/
│   ├── __init__.py
│   ├── parser.py           # configuration file parsing
│   ├── output.py           # output file writer
│   └── display.py          # terminal display, animation, menu
├── mazegen/                # reusable package
│   ├── __init__.py
│   ├── generator.py        # MazeGenerator (DFS, Prim, braiding, BFS)
│   ├── maze_param.py       # MazeParams (pydantic validation)
│   ├── pattern.py          # "42" pattern
│   ├── py.typed
│   └── README.md
├── config.txt
├── maze.txt
├── mazegen-1.0.0-py3-none-any.whl
├── pyproject.toml          # packaging + mypy settings
├── .flake8                 # flake8 settings
├── Makefile
├── LICENSE.md
├── .gitignore
└── README.md
```

## Bonus

### Multiple maze generation algorithms

`ALGORITHM=DFS` and `ALGORITHM=PRIM` (see
[Maze generation algorithms](#maze-generation-algorithms)). They share the same
interface, so braiding, solving, output and display work with both.

### Animated maze generation

The generation is animated in the terminal: the carving (DFS or Prim) is shown
step by step, followed by the braiding step (when `PERFECT=False`), and the
finished maze is then displayed.

- `MazeGenerator.generate_steps()` is a Python generator that `yield`s after
  each removed wall, so the display can redraw between steps without
  duplicating the algorithm.
- The screen is redrawn every 3 steps with a 0.03 s delay.
- When the output is not a terminal (e.g. redirected to a file), the animation
  is skipped and only the final maze is printed.
- The animation plays at start-up and every time a new maze is generated
  (menu option 1).
- The delay is fixed, so on very large mazes (e.g. 100×100) the animation
  takes minutes. Redirecting the output skips it.

### Braided board (no dead ends outside the "42")

With `PERFECT=False`, every dead end that can be opened is opened, without
creating 3×3 open areas, and at least two independent loops are guaranteed (see
[Non-perfect mode](#non-perfect-mode-perfectfalse-braiding)). The only dead
ends left are the two that the shape of the "42" forces.

## License

The reusable `mazegen` module and the rest of the project are distributed under
the license in [`LICENSE.md`](LICENSE.md), which explicitly allows later
projects to reuse, modify and redistribute the maze generator.

## Team and project management

### Roles

| Member   | Responsibilities                                                                                   |
|----------|----------------------------------------------------------------------------------------------------|
| `thaga`  | `mazegen` package (DFS, Prim, braiding, BFS, "42" pattern, pydantic validation), packaging, configuration parser, output file writer, main program and error handling |
| `yakong` | Terminal display (`app/display.py`): rendering, colour themes, shortest-path drawing, generation animation, interactive menu |

### Planning and how it evolved

- **Initial plan**: split the work into the generator package (thaga) and the
  display (yakong), connected only through the `MazeGenerator` public
  attributes (`maze`, `entry`, `exit`, `pattern_cells`, `solve()`).
- **Recursive DFS → explicit stack**: the first DFS was recursive. It hit
  Python's recursion limit on large mazes, so it was rewritten with an
  explicit stack.
- **Animation**: to animate generation without copying the algorithm into the
  display, the carving and braiding steps were turned into generators that
  yield after each step. They are now chained by a single public method,
  `generate_steps()`.
- **Second algorithm**: Prim's algorithm was added later as an option
  (`ALGORITHM` key). Both algorithms only differ in how the first spanning tree
  is carved, so braiding, BFS, the output writer and the display did not need
  to change.
- **Braiding rules**: the 3×3 open-area rule and the minimum loop count took
  more time than expected to get right and to test.

### What worked well, and what could be improved

Worked well:

- The clear separation between `mazegen` and `app` let us work in parallel
  with few merge conflicts.
- The display and the generator connected without problems thanks to the small
  public interface.
- pydantic gave us parameter validation and readable error messages with
  little code.

Could be improved:

- More automated tests, especially for the display and for edge cases of the
  configuration file.
- Agree on the interface between the generator and the display earlier, so
  that features like the animation are planned from the start.
- The animation uses a fixed delay, so it is slow on very large mazes.

### Tools

- **Git**: version control
- **GNU Make**: task automation
- **Python venv**: virtual environment
- **flake8**: style checking
- **mypy**: static type checking
- **pytest**: automated tests
- **pydantic**: data validation
- **setuptools** and **build**: packaging

No dedicated project-management tool was used.

## Resources

### References

- Maze generation algorithms (Japanese): https://zenn.dev/megeton/articles/5b16208f5d9678
- Generating mazes with backtracking (Japanese): https://qiita.com/hextomino/items/d0bda1bf3bc62ec60f9c
- BFS and DFS (Japanese): https://zenn.dev/convers39/articles/1c315cd96a991f
- Python recursion limit (Japanese): https://note.nkmk.me/python-sys-recursionlimit/
- Shortest path with BFS (Japanese): https://qiita.com/valusun/items/46bce86ef090e5649c60
- Wikipedia, *Maze generation algorithm*: https://en.wikipedia.org/wiki/Maze_generation_algorithm
- Wikipedia, *Prim's algorithm*: https://en.wikipedia.org/wiki/Prim%27s_algorithm
- Python documentation (`random`, `collections.deque`, `enum`, `typing`,
  `dataclasses`): https://docs.python.org/3/
- Pydantic documentation: https://docs.pydantic.dev/
- Python Packaging User Guide: https://packaging.python.org/
- mypy documentation: https://mypy.readthedocs.io/
- flake8 documentation: https://flake8.pycqa.org/
- ANSI escape codes: https://en.wikipedia.org/wiki/ANSI_escape_code

### Use of AI

An AI was used for:

- **Understanding the subject**: translating and explaining the requirements.
- **Design discussions**: comparing maze generation algorithms, the split
  between the reusable package and the program, the validation strategy, and
  the braiding / 3×3 rules.
- **Code review**: e.g. replacing the recursive DFS with an iterative one,
  spotting mistakes in default parameter values, and checking the final code
  against the subject.
- **Drafts**: Makefile, `pyproject.toml`, the output file writer, tests, and
  this README (including its final update to match the finished code).

All AI-generated content was read, tested (pytest, flake8, mypy) and reviewed
by the team. Each member can explain the code they are responsible for.