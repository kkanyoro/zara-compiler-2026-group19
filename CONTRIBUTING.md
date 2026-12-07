# Contributing to the Zara Compiler


All group members are expected to contribute to coding, testing, documentation, and demonstrations throughout the 11-week schedule. Individual assessment tracks GitHub activity, including commits, branches, and pull requests, so follow the workflow below for all contributions.

## 1. Group members and module ownership

| Member              | Registration number | Assigned compiler phases and folders                                                                                           |
| ------------------- | ------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| **Kevin Kanyoro**   | `C026-01-0749/2024` | Repository management and integration (`src/main.*`); Week 6 (`src/sdt_ir/`); Week 7 (`src/sdt_ir/`); Week 10 (`src/codegen/`) |
| **Shem Wamwea**     | `C026-01-0752/2024` | Grammar specification (`docs/architecture.md`); Week 3 (`src/parser_top_down/`); Week 4 (`src/parser_bottom_up/`)              |
| **Grace Ngina**     | `C026-01-2420/2024` | Week 1 (`src/symbol_table/`); Week 2 (`src/lexer/`); Week 11 (`src/errors/`)                                                   |
| **Nathaniel Maina** | `C026-01-0786/2024` | Week 5 (`src/semantic/`); Week 8 (`src/optimizer/`); Week 9 (`src/oop/`)                                                       |

## 2. Branch and pull request workflow

Do not commit directly to `main`. Complete each weekly task or bug fix on a dedicated branch and submit it as a PR.

1. **Sync `main` before starting work:**

   ```bash
   git checkout main
   git pull origin main
   ```

2. **Create a descriptive feature or fix branch.** Use `week<number>-<short-topic>` or `fix/<short-topic>`, for example:

   ```bash
   git checkout -b week1-symbol-table
   ```

   Other examples: `week2-lexer-tokens`, `fix/parser-loop-recovery`.

3. **Commit progress incrementally.** Keep commits small, focused, and limited to a single logical change.

4. **Push your branch and open a PR:**

   ```bash
   git push -u origin week1-symbol-table
   ```

   Open a PR into `main`, summarize what you implemented and tested, and request a review from at least one teammate before merging.

## 3. Commit message convention

Use the format `<type>(<scope>): <description>`:

- `feat(lexer): add regex rules for Zara keywords and identifiers`
- `fix(parser): resolve shift-reduce conflict in if-else statement`
- `test(semantic): add invalid array and stack type mismatch test cases`
- `docs(weekly): add Week 3 progress update and contribution log`
- `refactor(tac): simplify temporary variable allocation`
- `chore(repo): update .gitignore and build scripts`

## 4. Coding, testing, and sample program standards

Each weekly deliverable must include verifiable code and test artifacts before its PR is merged.

1. **Modular placement:** Keep each compiler phase in its designated `src/<module>/` folder and expose a clear interface for `src/main.*`.
2. **Sample Zara programs:** Add valid `.zara` programs demonstrating the week's feature to `examples/valid/`. Add erroneous `.zara` programs demonstrating error detection and recovery to `examples/invalid/`.
3. **Automated tests:** Add unit or integration tests under `tests/` to verify valid outputs and expected lexical, syntax, or semantic errors. Ensure all existing tests pass before merging.
4. **Language specification alignment:** Implement features in accordance with the language specification:
   - **Data types:** `Integer`, `Float`, `String`, `Array`, `Stack`
   - **Operators:** `=`, `*`, `/`, `-`, `>`, `==`
   - **Control flow:** `if-else`, `do-while`, `for`
   - **Subprograms and OOP:** Functions, methods, classes, objects, and inheritance

## 5. Weekly progress and contribution tracking

- **Weekly progress update:** At the end of each week, add `docs/weekly_updates/weekXX.md` (for example, `week01.md`) with completed tasks, test results, blockers, and next steps.
- **Contribution log:** Each member should record weekly commits, PR links, and deliverables in `docs/contribution_report.md` to keep the final group contribution report up to date.
- **README maintenance:** Update `README.md` when adding build commands, dependencies, or CLI flags needed to run the compiler.
