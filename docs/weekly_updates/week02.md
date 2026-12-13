# Week 2: Lexical Analysis

## 1. Introduction

During Week 2, we worked on developing the lexical analyzer for the Zara programming language. The purpose of the lexical analyzer is to read source code and break it into smaller units called tokens.

The lexer was implemented in Python using regular expressions. It identifies keywords, data types, operators, identifiers, literals, and delimiters in Zara source code.

## 2. Implementation

The lexical analyzer was implemented in:

`src/lexer/lexer.py`

The implementation uses regular expressions to recognize different token patterns.

The lexer supports the following token categories:

- **Keywords:** `if`, `else`, `while`, `for`, `return`, `class`, `func`, and other reserved words.
- **Data types:** `int`, `float`, `string`, `array`, `stack`, and `void`.
- **Identifiers:** Variable names and other user-defined names.
- **Integer literals:** Whole numbers such as `20`.
- **Float literals:** Decimal numbers such as `25.50`.
- **String literals:** Text enclosed in double quotation marks.
- **Operators:** Assignment, arithmetic, and comparison operators.
- **Delimiters:** Parentheses, braces, brackets, commas, semicolons, dots, and colons.

The lexer also ignores whitespace and single-line comments beginning with `//`.

## 3. Error Handling

The lexer detects unexpected characters that do not match any recognized token pattern.

When an invalid character is encountered, the lexer reports a lexical error containing the line and column where the error occurred.

For example, the following Zara statement contains an invalid character:

```zara
int age = 20 @;
```

The lexer reports an error similar to:

```text
[Lexical Error] (line 1, col 14): Unexpected character '@'
```

The lexer continues processing the remaining source code after reporting the error.

## 4. Testing

Automated tests were implemented in:

`tests/test_lexer.py`

The Python `unittest` framework was used to verify the lexer.

The following tests were performed:

1. Keyword and identifier recognition.
2. Float literal recognition.
3. String literal recognition.
4. Ignoring comments.
5. Lexical error detection.

All five automated tests passed successfully.

Command used to run the tests:

```bash
python3 -m unittest discover -s tests -v
```

## 5. Integration Testing

The lexer was also tested through the main compiler pipeline using the sample Zara program:

```bash
python3 src/main.py examples/valid/demo.zara --stop-after tokens
```

The compiler successfully processed the sample program and displayed the recognized tokens, including identifiers, keywords, operators, literals, and delimiters.

## 6. Files Created

The following files were created during Week 2:

| File | Purpose |
|---|---|
| `src/lexer/lexer.py` | Implements lexical analysis |
| `tests/test_lexer.py` | Contains automated lexer tests |
| `docs/weekly_updates/week02.md` | Documents Week 2 progress |

## 7. Challenges and Solutions

**Challenge 1: Recognizing different token types**

Different token patterns can overlap. For example, `==` and `=` share a character.

**Solution:** The regular expressions were ordered so that longer operators are recognized before shorter ones.

**Challenge 2: Detecting invalid characters**

Some characters may not belong to any valid token.

**Solution:** The lexer reports unexpected characters with their line and column positions and continues scanning the source code.

**Challenge 3: Tracking token positions**

Accurate token locations are important when reporting errors.

**Solution:** The lexer maintains line and column counters while processing the source code.

## 8. Conclusion

Week 2 focused on implementing and testing the Zara lexical analyzer. The lexer successfully recognizes the tested token categories, ignores comments, and reports lexical errors.

The implementation was integrated with the main compiler pipeline, and all five automated tests passed.

The Week 2 implementation and tests were committed to the `week2_lexical_analysis` Git branch.
