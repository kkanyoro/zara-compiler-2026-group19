from dataclasses import dataclass, field

@dataclass(kw_only=True)
class ASTNode:
    line: int = 0
    column: int = 0

@dataclass(kw_only=True)
class TypeAnnotation(ASTNode):
    # eg TypeAnnotation(name="int") or TypeAnnotation(name="array", element_type="int")
    name: str
    element_type: str | None = None

class Stmt(ASTNode):
    pass

class Expr(ASTNode):
    pass

@dataclass(kw_only=True)
class Program(ASTNode):
    declarations: list[Stmt] = field(default_factory=list)

@dataclass(kw_only=True)
class VarDecl(Stmt):
    var_type: TypeAnnotation
    name: str
    initializer: Expr | None = None

@dataclass(kw_only=True)
class Param(ASTNode):
    param_type: TypeAnnotation
    name: str

@dataclass(kw_only=True)
class FuncDecl(Stmt):
    return_type: TypeAnnotation
    name: str
    params: list[Param] = field(default_factory=list)
    body: list[Stmt] = field(default_factory=list)

@dataclass(kw_only=True)
class ClassDecl(Stmt):
    name: str
    parent: str | None = None
    fields: list[VarDecl] = field(default_factory=list)
    methods: list[FuncDecl] = field(default_factory=list)

@dataclass(kw_only=True)
class AssignStmt(Stmt):
    target: Expr
    value: Expr

@dataclass(kw_only=True)
class IfStmt(Stmt):
    condition: Expr
    then_branch: list[Stmt] = field(default_factory=list)
    else_branch: list[Stmt] | None = None

@dataclass(kw_only=True)
class ForStmt(Stmt):
    init: Stmt | None = None
    condition: Expr | None = None
    update: Stmt | None = None
    body: list[Stmt] = field(default_factory=list)

@dataclass(kw_only=True)
class DoWhileStmt(Stmt):
    body: list[Stmt] = field(default_factory=list)
    condition: Expr

@dataclass(kw_only=True)
class ReturnStmt(Stmt):
    value: Expr | None = None

@dataclass(kw_only=True)
class ExprStmt(Stmt):
    expr: Expr

@dataclass(kw_only=True)
class Literal(Expr):
    value: int | float | str
    literal_type: str

@dataclass(kw_only=True)
class Identifier(Expr):
    name: str

@dataclass(kw_only=True)
class ThisExpr(Expr):
    pass

@dataclass(kw_only=True)
class UnaryOp(Expr):
    operator: str  # "-"
    operand: Expr

@dataclass(kw_only=True)
class BinaryOp(Expr):
    left: Expr
    operator: str
    right: Expr

@dataclass(kw_only=True)
class ArrayLiteral(Expr):
    elements: list[Expr] = field(default_factory=list)

@dataclass(kw_only=True)
class IndexAccess(Expr):
    target: Expr
    index: Expr

@dataclass(kw_only=True)
class FuncCall(Expr):
    callee: str
    args: list[Expr] = field(default_factory=list)

@dataclass(kw_only=True)
class NewExpr(Expr):
    class_name: str
    args: list[Expr] = field(default_factory=list)

@dataclass(kw_only=True)
class MemberAccess(Expr):
    obj: Expr
    member: str

@dataclass(kw_only=True)
class MethodCall(Expr):
    obj: Expr
    method: str
    args: list[Expr] = field(default_factory=list)