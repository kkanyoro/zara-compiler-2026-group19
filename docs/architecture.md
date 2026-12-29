# Zara Compiler Architecture & TAC Contract

## Pipeline Stages (`src/main.py`)
`lexer.lexer.tokenize` -> `parser_*.parser.parse` -> `semantic.analyzer.analyze` -> `sdt_ir.tac_generator.generate_tac` -> `optimizer.optimizer.optimize` -> `codegen.generator.generate_code`

## TAC Instruction Operand Contract (`src/common/tac.py`)

| `TACOp`                                      | `arg1`                         | `arg2`              | `result`                | Formatted Output                               |
| -------------------------------------------- | ------------------------------ | ------------------- | ----------------------- | ---------------------------------------------- |
| `ADD`, `SUB`, `MUL`, `DIV`, `LT`, `GT`, `EQ` | left operand                   | right operand       | temp                    | `t0 = a + b`                                   |
| `NEG`                                        | operand                        | `None`              | temp                    | `t0 = -a`                                      |
| `ASSIGN`                                     | source                         | `None`              | target var/temp         | `x = t0`                                       |
| `LABEL`                                      | `None`                         | `None`              | label name              | `L0:`                                          |
| `GOTO`                                       | `None`                         | `None`              | target label            | `goto L0`                                      |
| `IF_FALSE`                                   | condition place                | `None`              | target label            | `ifFalse t0 goto L0`                           |
| `PARAM`                                      | argument place                 | `None`              | `None`                  | `param 4`                                      |
| `FUNC_PARAM`                                 | parameter name                 | zero-based index    | `None`                  | `param_def a, 0`                               |
| `CALL`                                       | function label (`func_<name>`) | arg count           | temp or `None` (`void`) | `t0 = call func_add, 2` / `call func_greet, 1` |
| `RETURN`                                     | return place or `None`         | `None`              | `None`                  | `return t0` / `return`                         |
| `PRINT`                                      | value place                    | `None`              | `None`                  | `print t0`                                     |
| `ARRAY_NEW`                                  | element count                  | `None`              | temp                    | `t0 = new_array 3`                             |
| `ARRAY_GET`                                  | array place                    | index place         | temp                    | `t1 = scores[0]`                               |
| `ARRAY_SET`                                  | index place                    | value place         | array place             | `scores[1] = t2`                               |
| `STACK_PUSH`                                 | stack place                    | value place         | `None`                  | `push history, 42`                             |
| `STACK_POP`                                  | stack place                    | `None`              | temp                    | `t0 = pop history`                             |
| `NEW_OBJ`                                    | class name                     | arg count or `None` | temp                    | `t0 = new ElectricCar` / `t0 = new Point, 2`   |
| `GET_FIELD`                                  | object place                   | field name          | temp                    | `t0 = this.speed`                              |
| `SET_FIELD`                                  | field name                     | value place         | object place            | `this.speed = t1`                              |
| `METHOD_CALL`                                | `obj.method`                   | arg count           | temp or `None` (`void`) | `call car.setup, 3`                            |

## Calling Convention & Program Layout
- Top-level statements execute first. When functions or classes exist, `Program` emits `call func_main, 0` (only if a top-level `FuncDecl` named `main` is present), followed by `goto L_end`, all lowered function/class method bodies, and `L_end:`.
- Top-level functions use label `func_<name>`. Class methods use label `method_<ClassName>.<method>` and bind implicit `this` at parameter index `0` (`param_def this, 0`), with explicit parameters starting at index `1`.
- Arguments are evaluated left-to-right. If an `Identifier` argument precedes a later argument containing a call, it is copied into a fresh temporary so argument groups remain contiguous before `CALL`, `METHOD_CALL`, or `NEW_OBJ`.
- `print(expr)` lowers to `TACOp.PRINT` (1 argument required). `.push(expr)` and `.pop()` lower to `STACK_PUSH` and `STACK_POP` only when the receiver's resolved type in scope is `"stack"`.
- Known `void` functions and methods emit `result=None` on `CALL` and `METHOD_CALL`.
- Temporaries (`t0`, `t1`, ...) skip any identifier name already present in the AST.


## Zara Grammar (EBNF)

```ebnf
program    = { declaration } EOF ;
declaration= classDecl | funcDecl | statement ;

classDecl  = "class" IDENT [ "extends" IDENT ] "{" { member } "}" ;
member     = funcDecl | varDecl ;
funcDecl   = [ "func" ] type IDENT "(" [ params ] ")" block ;
params     = type IDENT { "," type IDENT } ;
type       = "int" | "float" | "string" | "array" | "stack" | "void" | IDENT ;

block      = "{" { statement } "}" ;
statement  = varDecl | ifStmt | forStmt | doWhile | returnStmt
           | simple ";" ;
varDecl    = type IDENT [ "=" expr ] ";" ;
simple     = expr [ "=" expr ] ;
ifStmt     = "if" "(" expr ")" block [ "else" ( block | ifStmt ) ] ;
forStmt    = "for" "(" [ forInit ] ";" [ expr ] ";" [ simple ] ")" block ;
forInit    = type IDENT [ "=" expr ] | simple ;
doWhile    = "do" block "while" "(" expr ")" ";" ;
returnStmt = "return" [ expr ] ";" ;

expr       = comparison { "==" comparison } ;
comparison = additive { ( "<" | ">" ) additive } ;
additive   = term { ( "+" | "-" ) term } ;
term       = unary { ( "*" | "/" ) unary } ;
unary      = "-" unary | postfix ;
postfix    = primary { "[" expr "]" | "." IDENT [ "(" [ args ] ")" ] } ;
primary    = INT_LITERAL | FLOAT_LITERAL | STRING_LITERAL
           | IDENT [ "(" [ args ] ")" ] | "this"
           | "new" IDENT "(" [ args ] ")"
           | "[" [ args ] "]" | "(" expr ")" ;
args       = expr { "," expr } ;
```

Rules:
- An assignment target must be an identifier, member access or index access.
- Braces are mandatory for `if`, `for` and `do`, so there is no dangling `else`.