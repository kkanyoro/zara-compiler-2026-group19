"""Zara grammar rules for the LR parser, each paired with its AST-building action.

Terminals are TokenType values, so no translation step is needed.
"""

from common.ast_nodes import (
    ArrayLiteral, AssignStmt, BinaryOp, ClassDecl, DoWhileStmt, ExprStmt, ForStmt,
    FuncCall, FuncDecl, Identifier, IfStmt, IndexAccess, Literal, MemberAccess,
    MethodCall, NewExpr, Param, Program, ReturnStmt, ThisExpr, TypeAnnotation,
    UnaryOp, VarDecl,
)


class SemanticActionError(Exception):
    def __init__(self, message, token):
        super().__init__(message)
        self.token = token


def at(source) -> dict:
    """Copy the position of a token or node."""
    return {"line": source.line, "column": source.column}


# ---------- generic actions ----------
def first(value):
    return value

def empty():
    return []

def nothing():
    return None

def append(items, item):
    return items + [item]

def one(item):
    return [item]

def append_after_comma(items, _comma, item):
    return items + [item]


# ---------- node builders ----------
def program(items):
    return Program(declarations=items, line=1, column=1)

def class_decl(start, name, parent, members):
    return ClassDecl(
        name=name.value, parent=parent,
        fields=[m for m in members if isinstance(m, VarDecl)],
        methods=[m for m in members if isinstance(m, FuncDecl)],
        **at(start),
    )

def func_decl(return_type, name, _open, params, _close, body):
    return FuncDecl(return_type=return_type, name=name.value, params=params,
                    body=body, **at(return_type))

def param(param_type, name):
    return Param(param_type=param_type, name=name.value, **at(param_type))

def type_name(token):
    return TypeAnnotation(name=token.value, **at(token))

def declare(var_type, name, _assign=None, initializer=None):
    return VarDecl(var_type=var_type, name=name.value, initializer=initializer,
                   **at(var_type))

def expr_stmt(expr):
    return ExprStmt(expr=expr, **at(expr))

def assign(target, equals, value):
    if not isinstance(target, (Identifier, MemberAccess, IndexAccess)):
        raise SemanticActionError("Invalid assignment target", equals)
    return AssignStmt(target=target, value=value, **at(target))

def if_stmt(start, _open, condition, _close, then_branch, _else=None, else_branch=None):
    return IfStmt(condition=condition, then_branch=then_branch,
                  else_branch=else_branch, **at(start))

def for_stmt(start, _open, init, _semi1, condition, _semi2, update, _close, body):
    return ForStmt(init=init, condition=condition, update=update, body=body,
                   **at(start))

def do_while(start, body, _while, _open, condition, _close, _semi):
    return DoWhileStmt(body=body, condition=condition, **at(start))

def binary(left, op, right):
    return BinaryOp(left=left, operator=op.value, right=right, **at(op))

def negate(op, operand):
    return UnaryOp(operator=op.value, operand=operand, **at(op))

def literal(convert, kind):
    return lambda t: Literal(value=convert(t.value), literal_type=kind, **at(t))


# (head, body, action). The action receives one value per body symbol.
RULES = [
    ("start", "program", first),
    ("program", "items", program),
    ("items", "items item", append),
    ("items", "", empty),
    ("item", "classDecl", first),
    ("item", "funcDecl", first),
    ("item", "statement", first),

    ("classDecl", "class IDENTIFIER { members }",
     lambda c, n, _o, m, _e: class_decl(c, n, None, m)),
    ("classDecl", "class IDENTIFIER extends IDENTIFIER { members }",
     lambda c, n, _x, p, _o, m, _e: class_decl(c, n, p.value, m)),
    ("members", "members member", append),
    ("members", "", empty),
    ("member", "funcDecl", first),
    ("member", "varDecl", first),

    ("funcDecl", "type IDENTIFIER ( params ) block", func_decl),
    ("params", "paramList", first),
    ("params", "", empty),
    ("paramList", "paramList , param", append_after_comma),
    ("paramList", "param", one),
    ("param", "type IDENTIFIER", param),
    *[("type", word, type_name)
      for word in ("int", "float", "string", "array", "stack", "void", "IDENTIFIER")],

    ("block", "{ statements }", lambda _o, s, _c: s),
    ("statements", "statements statement", append),
    ("statements", "", empty),
    ("statement", "varDecl", first),
    ("statement", "ifStmt", first),
    ("statement", "forStmt", first),
    ("statement", "doWhile", first),
    ("statement", "returnStmt", first),
    ("statement", "simple ;", lambda s, _: s),

    ("varDecl", "declare ;", lambda d, _: d),
    ("declare", "type IDENTIFIER", declare),
    ("declare", "type IDENTIFIER = expr", declare),
    ("simple", "expr", expr_stmt),
    ("simple", "expr = expr", assign),

    ("ifStmt", "if ( expr ) block", if_stmt),
    ("ifStmt", "if ( expr ) block else block", if_stmt),
    ("ifStmt", "if ( expr ) block else ifStmt",
     lambda i, o, c, e, t, el, nested: if_stmt(i, o, c, e, t, el, [nested])),
    ("forStmt", "for ( forInit ; forCond ; forStep ) block", for_stmt),
    ("forInit", "declare", first),
    ("forInit", "simple", first),
    ("forInit", "", nothing),
    ("forCond", "expr", first),
    ("forCond", "", nothing),
    ("forStep", "simple", first),
    ("forStep", "", nothing),
    ("doWhile", "do block while ( expr ) ;", do_while),
    ("returnStmt", "return expr ;",
     lambda r, value, _: ReturnStmt(value=value, **at(r))),
    ("returnStmt", "return ;", lambda r, _: ReturnStmt(value=None, **at(r))),

    ("expr", "expr == comparison", binary),
    ("expr", "comparison", first),
    ("comparison", "comparison < additive", binary),
    ("comparison", "comparison > additive", binary),
    ("comparison", "additive", first),
    ("additive", "additive + term", binary),
    ("additive", "additive - term", binary),
    ("additive", "term", first),
    ("term", "term * unary", binary),
    ("term", "term / unary", binary),
    ("term", "unary", first),
    ("unary", "- unary", negate),
    ("unary", "postfix", first),

    ("postfix", "primary", first),
    ("postfix", "postfix [ expr ]",
     lambda target, o, index, _: IndexAccess(target=target, index=index, **at(o))),
    ("postfix", "postfix . IDENTIFIER",
     lambda obj, dot, name: MemberAccess(obj=obj, member=name.value, **at(dot))),
    ("postfix", "postfix . IDENTIFIER ( args )",
     lambda obj, dot, name, _o, args, _c: MethodCall(
         obj=obj, method=name.value, args=args, **at(dot))),

    ("primary", "INT_LITERAL", literal(int, "int")),
    ("primary", "FLOAT_LITERAL", literal(float, "float")),
    ("primary", "STRING_LITERAL", literal(lambda s: s[1:-1], "string")),
    ("primary", "IDENTIFIER", lambda t: Identifier(name=t.value, **at(t))),
    ("primary", "IDENTIFIER ( args )",
     lambda t, _o, args, _c: FuncCall(callee=t.value, args=args, **at(t))),
    ("primary", "this", lambda t: ThisExpr(**at(t))),
    ("primary", "new IDENTIFIER ( args )",
     lambda t, name, _o, args, _c: NewExpr(class_name=name.value, args=args, **at(t))),
    ("primary", "[ args ]",
     lambda o, args, _: ArrayLiteral(elements=args, **at(o))),
    ("primary", "( expr )", lambda _o, e, _c: e),

    ("args", "argList", first),
    ("args", "", empty),
    ("argList", "argList , expr", append_after_comma),
    ("argList", "expr", one),
]