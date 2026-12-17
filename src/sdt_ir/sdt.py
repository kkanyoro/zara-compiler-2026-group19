from dataclasses import dataclass, field, fields
from typing import Any
from common.ast_nodes import (
    ASTNode,
    AssignStmt,
    BinaryOp,
    ClassDecl,
    DoWhileStmt,
    ExprStmt,
    ForStmt,
    FuncCall,
    FuncDecl,
    Identifier,
    Literal,
    MethodCall,
    NewExpr,
    Param,
    Program,
    ReturnStmt,
    Stmt,
    ThisExpr,
    UnaryOp,
    VarDecl,
)
from common.error_handler import ErrorHandler, ErrorPhase
from common.tac import TACInstruction, TACOp

BINARY_OPS: dict[str, TACOp] = {
    "+": TACOp.ADD,
    "-": TACOp.SUB,
    "*": TACOp.MUL,
    "/": TACOp.DIV,
    "<": TACOp.LT,
    ">": TACOp.GT,
    "==": TACOp.EQ,
}

@dataclass
class TraceStep:
    node_type: str
    place: str | None
    emitted: list[str]

@dataclass
class SDTResult:
    place: str | None = None
    code: list[TACInstruction] = field(default_factory=list)
    data_type: str | None = None

class SyntaxDirectedTranslator:
    def __init__(
        self,
        error_handler: ErrorHandler | None = None,
        trace: bool = False,
    ) -> None:
        self.error_handler = error_handler or ErrorHandler()
        self.trace = trace
        self.temp_count = 0
        self.label_count = 0
        self.trace_steps: list[TraceStep] = []
        self.used_names: set[str] = set()
        self._depth = 0

    def reset(self) -> None:
        self.temp_count = 0
        self.label_count = 0
        self.trace_steps.clear()
        self.used_names.clear()
        self._depth = 0

    def new_temp(self) -> str:
        while True:
            name = f"t{self.temp_count}"
            self.temp_count += 1
            if name not in self.used_names:
                return name

    def _collect_used_names(self, root: ASTNode) -> set[str]:
        names: set[str] = set()
        stack: list[ASTNode] = [root]
        while stack:
            current = stack.pop()
            if isinstance(current, (Identifier, VarDecl, Param, FuncDecl, ClassDecl)):
                names.add(current.name)
            elif isinstance(current, FuncCall):
                names.add(current.callee)
            for f in fields(current):
                value = getattr(current, f.name)
                if isinstance(value, ASTNode):
                    stack.append(value)
                elif isinstance(value, list):
                    stack.extend(item for item in value if isinstance(item, ASTNode))
        return names

    def _func_label(self, name: str) -> str:
        return f"func_{name}"

    def _contains_call(self, node: ASTNode) -> bool:
        stack: list[ASTNode] = [node]
        while stack:
            current = stack.pop()
            if isinstance(current, (FuncCall, MethodCall, NewExpr)):
                return True
            for f in fields(current):
                value = getattr(current, f.name)
                if isinstance(value, ASTNode):
                    stack.append(value)
                elif isinstance(value, list):
                    stack.extend(item for item in value if isinstance(item, ASTNode))
        return False
    
    def new_label(self) -> str:
        name = f"L{self.label_count}"
        self.label_count += 1
        return name

    def _record_trace(self, node: Any, result: SDTResult) -> None:
        if not self.trace:
            return
        self.trace_steps.append(
            TraceStep(
                node_type=type(node).__name__,
                place=result.place,
                emitted=[str(instr) for instr in result.code],
            )
        )

    def format_trace(self) -> str:
        lines: list[str] = []
        for idx, step in enumerate(self.trace_steps, start=1):
            lines.append(f"[{idx}] {step.node_type} -> place={step.place}")
            for instr in step.emitted:
                lines.append(f"      {instr}")
        return "\n".join(lines)
    
    def translate(self, node: ASTNode) -> SDTResult:
        if self._depth == 0:
            self.used_names.update(self._collect_used_names(node))
        self._depth += 1
        try:
            method_name = f"visit_{type(node).__name__}"
            visitor = getattr(self, method_name, self._unsupported_node)
            result = visitor(node)
            self._record_trace(node, result)
            return result
        finally:
            self._depth -= 1

    def translate_block(self, statements: list[Stmt]) -> list[TACInstruction]:
        code: list[TACInstruction] = []
        for stmt in statements:
            code.extend(self.translate(stmt).code)
        return code

    def _unsupported_node(self, node: ASTNode) -> SDTResult:
        self.error_handler.report(
            ErrorPhase.CODEGEN,
            f"Unsupported AST node in SDT: {type(node).__name__}",
            line=node.line,
            column=node.column,
        )
        return SDTResult()

    def visit_Program(self, node: Program) -> SDTResult:
        top_level = [decl for decl in node.declarations if not isinstance(decl, FuncDecl)]
        functions = [decl for decl in node.declarations if isinstance(decl, FuncDecl)]

        code = self.translate_block(top_level)
        if not functions:
            return SDTResult(code=code)

        end_label = self.new_label()
        code.append(TACInstruction(TACOp.GOTO, result=end_label))
        code.extend(self.translate_block(functions))
        code.append(TACInstruction(TACOp.LABEL, result=end_label))
        return SDTResult(code=code)

    def visit_ExprStmt(self, node: ExprStmt) -> SDTResult:
        expr_res = self.translate(node.expr)
        return SDTResult(place=expr_res.place, code=expr_res.code, data_type=expr_res.data_type)

    def visit_Literal(self, node: Literal) -> SDTResult:
        place = f'"{node.value}"' if node.literal_type == "string" else str(node.value)
        return SDTResult(place=place, data_type=node.literal_type)

    def visit_Identifier(self, node: Identifier) -> SDTResult:
        return SDTResult(place=node.name)

    def visit_ThisExpr(self, node: ThisExpr) -> SDTResult:
        return SDTResult(place="this")

    def visit_UnaryOp(self, node: UnaryOp) -> SDTResult:
        operand_res = self.translate(node.operand)
        if node.operator != "-":
            self.error_handler.report(
                ErrorPhase.CODEGEN,
                f"Unsupported unary operator: {node.operator}",
                line=node.line,
                column=node.column,
            )
            return SDTResult(code=operand_res.code)

        temp = self.new_temp()
        code = [
            *operand_res.code,
            TACInstruction(TACOp.NEG, arg1=operand_res.place, result=temp),
        ]
        return SDTResult(place=temp, code=code, data_type=operand_res.data_type)

    def visit_BinaryOp(self, node: BinaryOp) -> SDTResult:
        left_res = self.translate(node.left)
        right_res = self.translate(node.right)
        tac_op = BINARY_OPS.get(node.operator)

        if tac_op is None:
            self.error_handler.report(
                ErrorPhase.CODEGEN,
                f"Unsupported binary operator: {node.operator}",
                line=node.line,
                column=node.column,
            )
            return SDTResult(code=[*left_res.code, *right_res.code])

        temp = self.new_temp()
        code = [
            *left_res.code,
            *right_res.code,
            TACInstruction(tac_op, arg1=left_res.place, arg2=right_res.place, result=temp),
        ]
        result_type = "bool" if node.operator in ("<", ">", "==") else left_res.data_type
        return SDTResult(place=temp, code=code, data_type=result_type)

    def visit_VarDecl(self, node: VarDecl) -> SDTResult:
        if node.initializer is None:
            return SDTResult(place=node.name, data_type=node.var_type.name)

        init_res = self.translate(node.initializer)
        code = [
            *init_res.code,
            TACInstruction(TACOp.ASSIGN, arg1=init_res.place, result=node.name),
        ]
        return SDTResult(place=node.name, code=code, data_type=node.var_type.name)

    def visit_AssignStmt(self, node: AssignStmt) -> SDTResult:
        val_res = self.translate(node.value)
        if isinstance(node.target, Identifier):
            code = [
                *val_res.code,
                TACInstruction(TACOp.ASSIGN, arg1=val_res.place, result=node.target.name),
            ]
            return SDTResult(place=node.target.name, code=code)

        self.error_handler.report(
            ErrorPhase.CODEGEN,
            f"Unsupported assignment target in Week 6 SDT: {type(node.target).__name__}",
            line=node.line,
            column=node.column,
        )
        return SDTResult(code=val_res.code)
    
    def visit_ForStmt(self, node: ForStmt) -> SDTResult:
        start_label = self.new_label()
        end_label = self.new_label()
        code: list[TACInstruction] = []

        if node.init is not None:
            code.extend(self.translate(node.init).code)

        code.append(TACInstruction(TACOp.LABEL, result=start_label))

        if node.condition is not None:
            cond_res = self.translate(node.condition)
            code.extend(cond_res.code)
            code.append(TACInstruction(TACOp.IF_FALSE, arg1=cond_res.place, result=end_label))

        code.extend(self.translate_block(node.body))

        if node.update is not None:
            code.extend(self.translate(node.update).code)

        code.append(TACInstruction(TACOp.GOTO, result=start_label))
        code.append(TACInstruction(TACOp.LABEL, result=end_label))
        return SDTResult(code=code)

    def visit_DoWhileStmt(self, node: DoWhileStmt) -> SDTResult:
        start_label = self.new_label()
        end_label = self.new_label()

        code: list[TACInstruction] = [TACInstruction(TACOp.LABEL, result=start_label)]
        code.extend(self.translate_block(node.body))

        cond_res = self.translate(node.condition)
        code.extend(cond_res.code)
        code.append(TACInstruction(TACOp.IF_FALSE, arg1=cond_res.place, result=end_label))
        code.append(TACInstruction(TACOp.GOTO, result=start_label))
        code.append(TACInstruction(TACOp.LABEL, result=end_label))
        return SDTResult(code=code)

    def visit_FuncDecl(self, node: FuncDecl) -> SDTResult:
        entry_label = self._func_label(node.name)
        code: list[TACInstruction] = [TACInstruction(TACOp.LABEL, result=entry_label)]
        code.extend(self.translate_block(node.body))

        if not code or code[-1].op != TACOp.RETURN:
            code.append(TACInstruction(TACOp.RETURN))

        return SDTResult(place=entry_label, code=code, data_type=node.return_type.name)

    def visit_FuncCall(self, node: FuncCall) -> SDTResult:
        code: list[TACInstruction] = []
        param_instrs: list[TACInstruction] = []

        for idx, arg in enumerate(node.args):
            arg_res = self.translate(arg)
            code.extend(arg_res.code)
            place = arg_res.place

            has_later_call = any(self._contains_call(later) for later in node.args[idx + 1 :])
            if isinstance(arg, Identifier) and place is not None and has_later_call:
                snapshot = self.new_temp()
                code.append(TACInstruction(TACOp.ASSIGN, arg1=place, result=snapshot))
                place = snapshot

            param_instrs.append(TACInstruction(TACOp.PARAM, arg1=place))

        temp = self.new_temp()
        code.extend(param_instrs)
        code.append(
            TACInstruction(
                TACOp.CALL,
                arg1=self._func_label(node.callee),
                arg2=str(len(node.args)),
                result=temp,
            )
        )
        return SDTResult(place=temp, code=code)

    def visit_ReturnStmt(self, node: ReturnStmt) -> SDTResult:
        if node.value is None:
            return SDTResult(code=[TACInstruction(TACOp.RETURN)])

        val_res = self.translate(node.value)
        code = [
            *val_res.code,
            TACInstruction(TACOp.RETURN, arg1=val_res.place),
        ]
        return SDTResult(place=val_res.place, code=code)