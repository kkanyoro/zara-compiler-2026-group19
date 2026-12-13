# Week 01 Progress Update
## 1. Week 1 Objectives

1. Design and implement a symbol table for the Zara programming language supporting all five core data types (`int`, `float`, `string`, `array`, and `stack`), as well as `void` and user-defined class types.
2. Support core symbol table operations: **adding**, **searching**, **retrieving**, and **updating** symbols across nested scopes.
3. Align symbol metadata and error reporting with the group's shared contracts (`src/common/ast_nodes.py`, `src/common/tac.py`, and `src/common/error_handler.py`).
4. Demonstrate and verify symbol table accuracy using a sample Zara program containing variable declarations and subprograms alongside automated unit tests.

---

## 2. Completed Deliverables

| File Path | Role & Description |
| :--- | :--- |
| `src/symbol_table/__init__.py` | Package initializer exporting `SymbolTable`, `Symbol`, `SymbolKind`, `Scope`, `SymbolTableError`, and `BASE_ZARA_TYPES`. |
| `src/symbol_table/symbol_table.py` | Core lexically scoped symbol table implementation, error reporting integration, and formatted ASCII table dump (`format_table()`). |
| `examples/valid/week1_symbol_table.zara` | Sample Zara program declaring global variables across all five Zara data types and two subprograms (`computeFinal` and `processCohort`). |
| `tests/test_symbol_table.py` | Automated `unittest` suite verifying type storage, subprogram scoping/shadowing, symbol updates, and semantic error reporting. |

---

## 3. Architecture & Implementation Details

### Symbol Representation (`Symbol` & `SymbolKind`)
Each entry in the symbol table is modeled as a `Symbol` dataclass categorized by `SymbolKind` (`VARIABLE`, `PARAMETER`, `FUNCTION`, `CLASS`, `FIELD`, `METHOD`). To integrate smoothly with downstream compiler phases without schema changes, each `Symbol` records:
- **Core identity & location:** `name`, `data_type`, `scope_name`, `scope_level`, `line`, and `column`.
- **Compound & OOP metadata:** `element_type` (for `array` and `stack` declarations matching `TypeAnnotation`), `params` (for `func` signatures), and `parent_class` (for class hierarchies).
- **Code generation & value tracking:** `value` (for tracking initialized/updated values) and `tac_name` (for mapping identifiers to Three-Address Code temporaries).

### Lexical Scoping & Scope Archiving
- **Scope Stack (`_scope_stack`):** Initializes with a `global` scope at `level = 0`. Calling `enter_scope(scope_name)` pushes nested scopes (such as `func:computeFinal` or `func:processCohort`) at `level = 1+`, and `exit_scope()` pops the active scope on subprogram exit.
- **Name Resolution & Shadowing:** Lookups search from the innermost active scope outward to `global`, allowing local variables inside subprograms to shadow global identifiers of the same name while keeping outer bindings intact.
- **Scope Archiving (`_all_scopes`):** Exited subprogram scopes remain archived so `get_all_symbols()` and `format_table()` display the complete symbol table across all scopes after traversal.

### Core Operations & Error Handling
- **`add()`:** Validates that `data_type` is either a built-in Zara type or a declared class, prevents duplicate declarations within the same scope, and registers the new `Symbol`.
- **`search()` & `exists()`:** Perform non-throwing lookups from the innermost scope outward (or restricted to `current_scope_only=True`).
- **`retrieve()`:** Returns the resolved `Symbol` or reports an undeclared identifier error.
- **`update()`:** Updates a symbol's tracked `value`, `element_type`, `tac_name`, or `attributes` using sentinel defaults so `None` values can be assigned intentionally.
- **`ErrorHandler` Integration:** When an `ErrorHandler` instance is supplied, duplicate declarations and undeclared identifier lookups log structured `CompilerError` entries under `ErrorPhase.SEMANTIC` with exact line and column numbers before raising `SymbolTableError`.

---

## 4. Verification & Test Results

### Sample Zara Program (`examples/valid/week1_symbol_table.zara`)
Verified symbol table behavior against a Zara source program containing:
- Global declarations for all five Zara types: `int maxCapacity`, `float passThreshold`, `string unitCode`, `array marks[5]`, and `stack undoHistory`.
- Subprogram `func float computeFinal(int rawMark, float weight)` verifying parameter registration (`SymbolKind.PARAMETER`), local variable insertion (`weighted`), and outer-scope resolution of global `passThreshold`.
- Subprogram `func void processCohort(int count)` verifying local shadowing of `maxCapacity` (local value `30` vs. global value `100`) and array updates (`marks`).

### Unit Test Execution (`tests/test_symbol_table.py`)
Executed via `python -m unittest discover -s tests` (4/4 tests passing):
1. **`test_add_and_retrieve_all_five_zara_types`:** Confirmed accurate insertion and retrieval of `int`, `float`, `string`, `array` (`element_type="int"`), and `stack` (`element_type="string"`).
2. **`test_subprogram_scoping_and_shadowing`:** Confirmed that inner subprogram declarations shadow global variables at `scope_level = 1` without mutating the `scope_level = 0` global symbol after `exit_scope()`.
3. **`test_update_symbol_value_and_tac_alias`:** Confirmed in-place updates to stored values and `tac_name` mappings.
4. **`test_duplicate_and_undeclared_errors_report_to_error_handler`:** Confirmed that duplicate declarations and undeclared lookups raise `SymbolTableError` and record `ErrorPhase.SEMANTIC` diagnostics in `ErrorHandler`.

### Issues Encountered & Resolved
- **Module Import Consistency:** Running `tests/test_symbol_table.py` with `from src.common.error_handler` caused `ModuleNotFoundError` when invoked directly and created duplicate `ErrorPhase` enum instances under `unittest discover`. Standardized imports across `tests/` and `src/symbol_table/` to `from common.error_handler import ...` with `src/` added to `sys.path`, matching `src/main.py`.

---

## 5. Next Steps

- Proceed to **Week 2 (`src/lexer/lexer.py`)** to implement Zara's regular-expression lexical analyzer aligned with `src/common/tokens.py` and `src/main.py`.

## Team Updates

## Kevin Kanyoro - Repo & Integration Lead
- **Completed:**
  - Set up `zara-compiler-2026-group19` workflow and finalized `CONTRIBUTING.md` and `README.md`.
  - Implemented and merged Phase 0 shared data contracts (`src/common/tokens.py`, `ast_nodes.py`, `tac.py`, `error_handler.py`).
  - Built the CLI pipeline driver (`src/main.py`) and sample program (`examples/valid/demo.zara`).
- **Verification:** Tested `src/main.py` CLI flags and confirmed graceful stage handling on unimplemented modules.

## Grace Ngina
- **Completed:**
- **Verification:**

## Shem Wamwea
- **Completed:**
- **Verification:**

## Nathaniel Maina
- **Completed:**
- **Verification:**

## Beth Njeri
- **Completed:**
- **Verification:**
