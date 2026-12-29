# Week 03 Progress Update - Top-Down Parser

## Completed Tasks
- **Grammar (`docs/architecture.md`):** Wrote the Zara EBNF grammar.
- **Recursive-descent parser (`src/parser_top_down/parser.py`):** Parses declarations, classes, functions, statements and expressions into the shared AST.
- **Error recovery:** Panic-mode synchronization on `;` and `}` so that several syntax errors are reported in one run.

## Verification & Test Results
- Added `tests/test_parser_top_down.py`, plus valid and invalid Week 3 sample programs.
- `python -m unittest discover -s tests`: all tests pass.

## Open Issues
- Resolved in review: `func` is optional; arrays are declared as `array marks;` (the Week 1 sample is being updated to match).

## Next Steps
- Week 4: bottom-up LR parser.