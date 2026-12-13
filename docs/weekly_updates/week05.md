# Week 5: Semantic Analysis

## 1. Introduction

During Week 5, we implemented the Semantic Analysis phase of the Zara Compiler. Semantic analysis checks whether a program follows the language's semantic rules by examining its Abstract Syntax Tree (AST).

The main objective was to detect semantic errors involving data types, variable declarations, scopes, functions, methods, classes, arrays, and stacks.

## 2. Implementation

### 2.1 Symbol Table and Scope Management

We implemented the symbol table in `src/semantic/symbol_table.py`.

It manages declared symbols and their associated information, including names, types, parameters, and return types.

The implementation supports:
- Declaring and looking up symbols.
- Detecting duplicate declarations within the same scope.
- Creating and exiting nested scopes.
- Accessing variables from parent scopes.

### 2.2 Semantic Analyzer

We implemented the semantic analyzer in `src/semantic/analyzer.py`.

It traverses the AST and performs semantic checks on:
- Variable declarations and assignments.
- Expressions and operators.
- Function declarations and calls.
- Class declarations and method calls.
- Conditional statements and loops.
- Return statements.
- Array and stack operations.

### 2.3 Type Checking

The analyzer checks compatibility between declared types and assigned values.

Supported types include:
- `int`
- `float`
- `string`
- `array`
- `stack`
- `void`
- User-defined class types.

It detects incompatible assignments, invalid type declarations, and inconsistent array and stack element types.

### 2.4 Function and Method Validation

The analyzer validates:
- Whether functions and methods exist before they are called.
- Whether the correct number of arguments is supplied.
- Whether argument types match parameter types.
- Whether return values match declared return types.
- Whether duplicate functions and methods exist.

### 2.5 Class Validation

Class validation includes:
- Detecting duplicate class declarations.
- Checking whether parent classes exist.
- Detecting self-inheritance and circular inheritance.
- Validating class field types.
- Checking whether called methods exist.

### 2.6 Error Handling

Semantic errors are reported using the existing error handler in `src/common/error_handler.py`.

Errors are categorized under the `SEMANTIC` error phase, making it possible to identify and report semantic problems separately from other compiler errors.

## 3. Testing

We implemented semantic analyzer tests in `tests/test_semantic.py`.

The tests cover:
- Valid and invalid variable declarations.
- Type compatibility and assignment checking.
- Scope management.
- Array and stack type consistency.
- Function argument and return validation.
- Method validation.
- Duplicate declarations.
- Class inheritance validation.
- Undefined variables, functions, methods, and types.

The tests were executed using:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

**Test Results:**

All 21 tests passed successfully.

```text
Ran 21 tests in 0.001s

OK
```

## 4. Conclusion

Week 5 successfully implemented semantic analysis for the Zara Compiler. The implementation provides type checking, scope management, function and method validation, class validation, and array and stack type consistency.

All 21 tests passed, demonstrating that the implemented semantic analysis features work correctly for the tested cases.
