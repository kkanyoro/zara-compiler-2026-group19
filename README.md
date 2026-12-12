# Zara Programming Language Compiler

Zara is a compiler project for CCS 3207 – Compiler Construction. This repository implements the compiler phases across an 11-week schedule.

## Group members and responsibilities

| Name | Registration number | Primary responsibilities |
| --- | --- | --- |
| **Kevin Kanyoro** | `C026-01-0749/2024` | Repository and integration lead; Week 6 (SDT); Week 7 (TAC IR); Week 10 (machine code generation) |
| **Shem Wamwea** | `C026-01-0752/2024` | Week 3 (top-down recursive-descent parser); Week 4 (bottom-up LR parser); grammar specification |
| **Grace Ngina** | `C026-01-2420/2024` | Week 1 (symbol table); Week 2 (lexical analyzer) |
| **Nathaniel Maina** | `C026-01-0786/2024` | Week 5 (semantic analysis); Week 8 (code optimization) |
| **Beth Njeri** | `C026-01-0764/2024` | Week 9 (object-oriented features); Week 11 (error handling and recovery) |

## Supported Zara language features

- **Data types:** `int`, `float`, `string`, `array`, `stack`, plus `void` for subprograms
- **Operators:** `=`, `+`, `-`, `*`, `/`, `<`, `>`, `==`
- **Control structures:** `if-else`, `do-while`, `for`
- **Subprograms and OOP:** Functions, methods, classes, objects, and inheritance

## Repository structure

- `src/` — modular compiler phases for Weeks 1–11
- `examples/valid/` — valid `.zara` programs
- `examples/invalid/` — erroneous `.zara` programs for testing recovery
- `tests/` — automated unit and integration tests
- `docs/` — architecture notes, weekly progress updates, and contribution logs

## Setup and execution

### Prerequisites

- Python 3.10 or later
- Git

The compiler uses Python standard-library modules, including `dataclasses`, `typing`, `enum`, `re`, `argparse`, and `unittest`.

### Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/<org-or-username>/zara-compiler-2026-group19.git
   cd zara-compiler-2026-group19
   ```

2. Verify the Python version:

   ```bash
   python3 --version
   ```

### Running the compiler

Run a `.zara` source file through the full compilation pipeline:

```bash
python3 src/main.py examples/valid/demo.zara
```

#### Useful CLI options

Select a parser strategy:

```bash
python3 src/main.py examples/valid/demo.zara --parser bottom-up
```

Stop after a specific compiler stage:

```bash
python3 src/main.py examples/valid/demo.zara --stop-after tac
```

Inspect intermediate stage outputs without stopping:

```bash
python3 src/main.py examples/valid/demo.zara --show-tokens --show-tac --show-opt
```

Write target assembly to a file:

```bash
python3 src/main.py examples/valid/demo.zara -o build/demo.asm
```

### Running automated tests

Run the full unit and integration test suite from the repository root:

```bash
python3 -m unittest discover -s tests
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for branch naming rules, shared data contracts, weekly progress logs, and pull request guidelines.
