# Week 2: Lexical Analysis

## 1. Introduction

During Week 2, we implemented and hardened the lexical analyzer for the Zara programming language. The lexical analyzer scans raw `.zara` source text using compiled regular expressions and produces a stream of `Token` objects with line and column coordinates for downstream parsing and error reporting.

- **Repository:** `zara-compiler-2026-group19`
- **Assigned Member:** Grace Ngina (`C026-01-2420/2024`)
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
- **String literals:** Single-line double-quoted text supporting escaped characters such as `\"` without consuming `\r` or `\n` line breaks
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
```

## 4. Testing

Automated tests are implemented in `tests/test_lexer.py` using Python's `unittest` framework. The lexer test file contains 14 test methods:

1. `test_keywords_and_identifiers`: Keyword detection and verifying prefixes such as `integer`, `format`, `returning`, and `className` remain identifiers.
2. `test_all_zara_keywords_and_types`: Exact mapping for all 17 reserved words in `KEYWORDS`.
3. `test_operators_and_maximal_munch`: All 8 operators, including `==` matching as `TokenType.EQUAL` without spaces.
4. `test_delimiters_and_eof`: All 10 delimiters and trailing `TokenType.EOF`.
5. `test_float_and_int_literals`: Float and integer literal recognition and ordering.
6. `test_string_literals_and_escapes`: Normal, empty, and escaped-quote string literals.
7. `test_comments_and_crlf_line_column_tracking`: Line comments, multi-line block comments, and `\r\n` line/column positions.
8. `test_block_comment_inline_column_tracking`: Column tracking immediately after an inline block comment.
9. `test_unexpected_character_and_recovery`: Error coordinates for `@` and clean tokenization on line 2.
10. `test_unterminated_string_and_recovery`: Single-error reporting for unclosed quotes at newline and trailing backslash at EOF, with clean recovery on the intervening line.
11. `test_unclosed_block_comment_error`: Error detection at comment start and accurate EOF coordinates.
12. `test_demo_zara_tokenizes_without_errors`: End-to-end tokenization of `examples/valid/demo.zara` with zero errors.
13. `test_invalid_sample_file_reports_lexical_errors`: End-to-end lexical error reporting and line-5 recovery on `examples/invalid/week2_lexer_invalid.zara`.
14. `test_cr_only_and_crlf_backslash_before_newline`: Verifies a trailing backslash before `\r` or `\r\n` terminates the string error cleanly without merging lines or corrupting token coordinates.

Verification commands:

```bash
python -m unittest tests/test_lexer.py -v
python -m unittest discover -s tests -v
```

Note: `tests/test_lexer.py` covers the 14 lexer tests above. Running `unittest discover -s tests` runs the lexer tests together with the rest of the repository's test suite.

## 5. Integration Testing

The lexer was wired into `src/main.py` and executed via the CLI on both valid and invalid Zara source files:

```bash
python src/main.py examples/valid/demo.zara --stop-after tokens
python src/main.py examples/invalid/week2_lexer_invalid.zara --stop-after tokens
```

### Note for Parser Integration (Weeks 3 and 4)

`examples/valid/demo.zara` tokenizes cleanly with no lexical errors. Note that it defines functions and methods without the `func` keyword (for example, `void init(...)` and `int computeScore(...)`) and calls `print(...)`, which lexes as an `IDENTIFIER`. Weeks 3 and 4 grammar rules should confirm whether `func` is optional and how `print` is handled.

## 6. Files Created or Updated

| File | Purpose |
| --- | --- |
| `src/lexer/lexer.py` | Compiled-regex lexical analyzer with CRLF/CR, comment, string, and error-recovery support |
| `examples/invalid/week2_lexer_invalid.zara` | Invalid sample Zara program demonstrating lexical errors and recovery |
| `tests/test_lexer.py` | 14 automated unit and integration tests for the lexer |
| `docs/weekly_updates/week02.md` | Week 2 progress report |

## 7. Challenges and Solutions

**Challenge 1: Overlapping patterns and maximal munch**
Operators such as `==` and `=` share a leading character, and comments share `/` with division. Ordering longer and more specific rules (`BLOCK_COMMENT`, `UNCLOSED_BLOCK_COMMENT`, `LINE_COMMENT`, `FLOAT_LITERAL`, `EQUAL`) ahead of shorter prefixes (`DIVIDE`, `INT_LITERAL`, `ASSIGN`) inside `MASTER_REGEX` ensures the correct match.

**Challenge 2: Windows line endings and multi-line strings**
Matching only `\n` fails on `\r\n` and `\r` files, and allowing raw newlines or `\\.` escapes inside string regexes corrupts line and column numbers when a quote is left open or ends with a backslash before a CR line break. Normalizing `\r\n|\r|\n` in `NEWLINE`, using `\\[^\r\n]` and excluding `\r`/`\n` in `STRING_LITERAL`, and adding `UNTERMINATED_STRING` resolved both issues.

**Challenge 3: Accurate position tracking and recovery**
Maintaining explicit `line` and `column` counters across single-line comments, multi-line block comments, and lexical errors allows later phases to report accurate source coordinates while catching multiple errors per run.

## 8. Conclusion

Week 2 completed a compiled-regex lexical analyzer aligned with `src/common/tokens.py`, `src/common/error_handler.py`, and `src/main.py`, backed by valid and invalid `.zara` samples and 14 automated tests on branch `week2-lexer`.