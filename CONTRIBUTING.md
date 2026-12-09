# Contributing and Engineering Workflow
  
**Tech stack:** Python 3.10+ (standard library: `dataclasses`, `typing`, `re` and `unittest`)

This document is the single source of truth for how the team builds, integrates, tests, and submits the Zara compiler across all 11 weeks.

## 1. Group members and module ownership

| Member              | Registration number | Assigned phases and directories                                                                                                                             |
| ------------------- | ------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Kevin Kanyoro**   | `C026-01-0749/2024` | Repository and integration lead (`src/main.py`); shared contracts (`src/common/`); Week 6 (`src/sdt_ir/`); Week 7 (`src/sdt_ir/`); Week 10 (`src/codegen/`) |
| **Shem Wamwea**     | `C026-01-0752/2024` | Grammar specification (`docs/architecture.md`); Week 3 (`src/parser_top_down/`); Week 4 (`src/parser_bottom_up/`)                                           |
| **Grace Ngina**     | `C026-01-2420/2024` | Week 1 (`src/symbol_table/`); Week 2 (`src/lexer/`); Week 11 (`src/errors/`)                                                                                |
| **Nathaniel Maina** | `C026-01-0786/2024` | Week 5 (`src/semantic/`); Week 8 (`src/optimizer/`); Week 9 (`src/oop/`)                                                                                    |

## 2. Python coding and project standards

1. **Python version and dependencies:** Target Python 3.10 or later. Prefer the standard library (`dataclasses`, `typing`, `enum`, `re` and `unittest`) for core compiler modules to keep setup simple across Linux and Windows. `pytest` may be used for tests if the project is configured for it.
2. **Type annotations:** Add type hints to shared data structures and public module interfaces. Use `@dataclass` for suitable data structures.
3. **Standard CLI entry point:** Wire all phases into `src/main.py` so that Zara files can be run consistently:

   ```bash
   python3 src/main.py examples/valid/demo.zara
   ```

4. **Zara language specification:**
  - **Data types:** `int`, `float`, `string`, `array`, `stack` (plus `void` for subprograms)
  - **Operators:** `=`, `+`, `-`, `*`, `/`, `<`, `>`, `==`
   - **Control structures:** `if-else`, `do-while`, `for`
   - **Subprograms and OOP:** Functions, methods, classes, objects, and inheritance

## 3. Contract-first parallel workflow

Compiler stages depend on data produced by earlier stages. To allow parallel work, agree on the shared interfaces early and build against mock inputs while integration is in progress.

### Shared data contracts

1. **`src/common/tokens.py`** — Supports Weeks 2–4.
   - Defines `TokenType` for keywords, data types, operators, delimiters, identifiers, literals, and EOF.
   - Defines a `Token` dataclass with `type: TokenType`, `value: str`, `line: int`, and `column: int`.
   - Shem can build both parsers with mock token lists while Grace builds the lexer.

2. **`src/common/ast_nodes.py`** — Supports Weeks 5–7 and 9.
   - Defines typed AST dataclasses, including `Program`, `VarDecl`, `AssignStmt`, `UnaryOp`, `BinaryOp`, `IfStmt`, `ForStmt`, `DoWhileStmt`, `FuncDecl`, `FuncCall`, `ClassDecl`, `NewExpr`, and `MethodCall`.
   - Include object-oriented nodes, such as class declarations, inheritance, and method calls, from the start to reduce parser rework in Week 9.
   - Nathaniel and Kevin can develop and test their semantic analysis, SDT, and TAC modules against hand-constructed ASTs before the parser is complete.

3. **`src/common/tac.py` and `src/common/error_handler.py`** — Support Weeks 7, 8, and 11.
  - `tac.py` defines the `TACOp` enum and a `TACInstruction` dataclass with `op: TACOp`, `arg1: str | None`, `arg2: str | None`, and `result: str | None`. Nathaniel can test optimizations on sample TAC while Kevin develops TAC generation.
  - `error_handler.py` defines `ErrorPhase`, `CompilerError`, and the shared `ErrorHandler` collector for the lexer, parser, and semantic analyzer, so error reporting is consistent across stages.

## 4. Phased sprint integration roadmap

| Milestone                                               | Scope and pipeline stage                         | Parallel workstreams                                                                                                                                                                      | Integration deliverable                                                             |
| ------------------------------------------------------- | ------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| **Phase 0: Contract lock**                              | Shared interfaces (`src/common/`)                | All four members review and agree on `tokens.py`, `ast_nodes.py`, `tac.py`, and `error_handler.py`.                                                                                       | Shared data contracts are agreed on before dependent work proceeds.                 |
| **Milestone 1: Front end**                              | `Source → Tokens → AST` (Weeks 1–4)              | **Grace:** symbol table and lexer.<br>**Shem:** top-down and bottom-up parsers, initially using mock tokens.<br>**Nathaniel and Kevin:** draft semantic and SDT visitors using mock ASTs. | `src/main.py` lexes and parses valid `.zara` programs into an AST and symbol table. |
| **Milestone 2: Middle end**                             | `AST → Validated AST → TAC` (Weeks 5–7)          | **Nathaniel:** type checking, scope rules, and `Array`/`Stack` validation.<br>**Kevin:** SDT rules and three-address code (TAC) generation.                                               | The validated AST is lowered into verified TAC instructions.                        |
| **Milestone 3: Optimization, OOP, and code generation** | `TAC → Optimized TAC → Target code` (Weeks 8–10) | **Nathaniel:** constant folding, dead-code elimination, loop-invariant code motion (LICM), and OOP class/inheritance dispatch.<br>**Kevin:** target assembly or machine-code generation.  | End-to-end compilation from `.zara` source, including OOP, to target instructions.  |
| **Milestone 4: Hardening and demo**                     | Recovery and submission (Week 11)                | **Grace:** lexical, syntax, and semantic error recovery across stages.<br>**All members:** final test suite, technical report, contribution log, and video.                               | Completed compiler and a YouTube demonstration of no more than 15 minutes.          |

## 5. Git and GitHub collaboration rules

Track all programming work in the GitHub repository `zara-compiler-2026-group19`.

### Branch and pull request workflow

Do not push directly to `main`. Complete each weekly task or fix on a branch and submit it as a pull request (PR).

1. **Sync `main` before starting work:**

   ```bash
   git checkout main
   git pull origin main
   ```

2. **Create a feature or fix branch.** Use `week<N>-<short-topic>` or `fix/<short-topic>`, for example `week1-symbol-table`, `week3-top-down-parser`, or `fix/tac-for-loop`.

   ```bash
   git checkout -b week1-symbol-table
   ```

3. **Commit small, clear increments** using `<type>(<scope>): <description>`. Examples:
   - `feat(symbol-table): support Integer, Float, String, Array, and Stack entries`
   - `feat(lexer): tokenize keywords, operators, and string literals`
   - `fix(parser): resolve operator precedence in binary expressions`
   - `test(semantic): add type mismatch tests for Array and Stack`
   - `docs(weekly): add Week 2 progress update`

4. **Push your branch and open a PR:**

   ```bash
   git push -u origin week1-symbol-table
   ```

   Open a PR into `main`, describe what you built and how you tested it, and request a review from at least one teammate before merging.

## 6. Testing, documentation, and final submission

Every weekly PR should include:

- **Sample Zara programs:** Valid programs in `examples/valid/` and programs with errors in `examples/invalid/`.
- **Automated tests:** Tests in `tests/` for expected outputs and error detection. Ensure all tests pass before merging.
- **Weekly progress log:** A summary in `docs/weekly_updates/weekXX.md` covering completed tasks, test results, and next steps.
- **Contribution record:** Each member's weekly commits, PR links, and deliverables in `docs/contribution_report.md`.

### Week 11 submission package

1. **GitHub repository link** with contributions from all four members represented in the commit and PR history.
2. **YouTube presentation link** for a presentation of no more than 15 minutes, with all four members speaking. Cover the group introduction, architecture, component walkthroughs, live demos of valid `.zara` programs and error recovery, the GitHub repository, and conclusions.
3. **Updated `README.md`** with exact setup and execution commands.
4. **Technical report** covering compiler architecture, implementation, testing, and challenges.
5. **Sample programs** in `examples/valid/` and `examples/invalid/`, plus the group contribution report in `docs/contribution_report.md`.
