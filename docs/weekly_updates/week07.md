# Week 07 Progress Update - Three-Address Code Generation

## Completed Tasks
- **Shared TAC Contract (`src/common/tac.py`):** Added `FUNC_PARAM` (`param_def name, index`) for callee parameter binding and `ARRAY_NEW` (`t0 = new_array N`) for array allocation, and updated `NEW_OBJ` formatting to display optional constructor argument counts while keeping zero-arg `new ClassName` unchanged.
- **TAC Generator (`src/sdt_ir/tac_generator.py`):** Subclassed `SyntaxDirectedTranslator` as `TACGenerator` (keeping Week 6 `sdt.py` untouched) and exposed `generate_tac(ast, error_handler) -> list[TACInstruction]` matching `src/main.py`.
- **Conditionals, Collections & I/O:** Implemented scoped `IfStmt` (`if` and `if-else`), loop scoping for `ForStmt` and `DoWhileStmt`, `ArrayLiteral` and `IndexAccess` (`ARRAY_NEW`/`ARRAY_GET`/`ARRAY_SET`), type-checked stack operations (`STACK_PUSH`/`STACK_POP` only on `"stack"` receivers), and 1-argument `print(...)` (`PRINT`).
- **Subprograms, OOP & Program Entry:** Added formal parameter binding via `FUNC_PARAM`, signature pre-pass with cycle-safe inheritance lookups, `void`-aware `CALL`/`METHOD_CALL` lowering (`result=None`), `ClassDecl` methods labeled `method_<Class>.<method>` with `this` as param `0`, `NewExpr`/`MemberAccess` lowering, and `call func_main, 0` before jumping past definitions in `Program`.
- **Architecture Contract (`docs/architecture.md`):** Documented all `TACOp` operand slots, calling conventions, and program layout for Week 8 optimization, Week 9 OOP, and Week 10 code generation.
- **Review Fixes:** Updated `visit_MethodCall` and `visit_MemberAccess` to read `obj_res.data_type` before falling back to `_resolve_expr_type()`, switched class method labels to collision-free `method_<ClassName>.<method>`, and added regression tests for `DoWhileStmt` scoping, call-result receiver types, and label collisions.
- **Validation Example:** Added `examples/valid/week7_tac.zara` covering conditionals, `for`/`do-while` loops, arrays, stacks, inheritance, `this`, `new`, and `print`.

## Pull Request
- Week 7 PR: #<PR_NUMBER> (`week7-tac-generator`)

## Verification & Test Results
- Added automated unit tests in `tests/test_tac_generator.py` covering conditionals, arrays, stack vs. non-stack methods, `print`, formal parameters and `void` calls, class inheritance/OOP lowering, constructor arguments, scope isolation, error reporting, and `generate_tac()`.
- Executed `python3 -m unittest discover -s tests -v`; all Week 6 and Week 7 tests pass.