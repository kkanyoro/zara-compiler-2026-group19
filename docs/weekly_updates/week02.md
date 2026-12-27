# Week 2: Lexical Analysis

## 1. Introduction

During Week 2, we implemented and hardened the lexical analyzer for the Zara programming language. The lexical analyzer scans raw `.zara` source text using compiled regular expressions and produces a stream of `Token` objects with line and column coordinates for downstream parsing and error reporting.

- **Repository:** `zara-compiler-2026-group19`
- **Assigned Member:** Grace Ngina 
- **Module / Directory:** `src/lexer/`
- **Branch:** `week2-lexer`

## 2. Implementation

The lexical analyzer is implemented in `src/lexer/lexer.py` using Python's `re` module with a single compiled master regex (`MASTER_REGEX`) and `re.finditer()`. It exposes `tokenize(source, errors)` to match the stage entry point invoked by `src/main.py`.

Supported token categories match `src/common/tokens.py`:

- **Keywords and control flow:** `if`, `else`, `do`, `while`, `for`, `func`, `return`, `class`, `extends`, `new`, `this`
- **Data types:** `int`, `float`, `string`, `array`, `stack`, `void`
- **Identifiers:** User-defined names matching `[a-zA-Z_][a-zA-Z0-9_]*` (reserved words resolved via `KEYWORDS`)
- **Integer literals:** Whole numbers such as `20` and `42`
- **Float literals:** Decimal numbers such as `25.50` and `88.5`
- **String literals:** Single-line double-quoted text supporting escaped characters such as `\"`
- **Operators:** `==`, `=`, `+`, `-`, `*`, `/`, `<`, `>`
- **Delimiters and EOF:** `(`, `)`, `{`, `}`, `[`, `]`, `;`, `,`, `.`, `:`, followed by `TokenType.EOF`

The scanner also skips whitespace (including spaces, tabs, form feeds, and vertical tabs), single-line comments (`//...`), and multi-line block comments (`/* ... */`), while handling `\r\n`, `\r`, and `\n` line endings cleanly.

## 3. Error Handling and Recovery

Lexical errors are recorded through the shared `ErrorHandler` under `ErrorPhase.LEXICAL` with line and column positions, and scanning continues past each error so multiple issues can be reported in a single pass:

- **Unexpected characters** (such as `@` outside a string or comment) report `Unexpected character '<char>'`.
- **Unterminated string literals** (ending at a newline or end of file, including a trailing backslash) report `Unterminated string literal: <lexeme>` without misclassifying the rest of the line as identifiers.
- **Unclosed block comments** (`/* ...` with no closing `*/`) report `Unterminated block comment`.

For example, running the compiler on `examples/invalid/week2_lexer_invalid.zara` reports:

```text
[Lexical Error] (line 3, col 20): Unexpected character '@'
[Lexical Error] (line 4, col 17): Unterminated string literal: "unterminated string literal

14. `test_cr_only_and_crlf_backslash_before_newline`: Verifies a trailing backslash before `\r` or `\r\n` terminates the string error cleanly without merging lines or corrupting token coordinates.