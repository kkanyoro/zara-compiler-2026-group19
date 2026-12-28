from common.ast_nodes import (
    ASTNode,
    ArrayLiteral,
    AssignStmt,
    ClassDecl,
    DoWhileStmt,
    Expr,
    ForStmt,
    FuncCall,
    FuncDecl,
    Identifier,
    IfStmt,
    IndexAccess,
    MemberAccess,
    MethodCall,
    NewExpr,
    Program,
    Stmt,
    ThisExpr,
    VarDecl,
)
from common.error_handler import ErrorHandler, ErrorPhase
from common.tac import TACInstruction, TACOp
from sdt_ir.sdt import SDTResult, SyntaxDirectedTranslator


class TACGenerator(SyntaxDirectedTranslator):
    def __init__(
        self,
        error_handler: ErrorHandler | None = None,
        trace: bool = False,
    ) -> None:
        super().__init__(error_handler=error_handler, trace=trace)
        self._type_scopes: list[dict[str, str]] = [{}]
        self._func_returns: dict[str, str] = {}
        self._class_parents: dict[str, str | None] = {}
        self._class_fields: dict[str, dict[str, str]] = {}
        self._method_returns: dict[str, dict[str, str]] = {}
        self._current_class: str | None = None

    def reset(self) -> None:
        super().reset()
        self._type_scopes = [{}]
        self._func_returns.clear()
        self._class_parents.clear()
        self._class_fields.clear()
        self._method_returns.clear()
        self._current_class = None

    def _method_label(self, class_name: str, method_name: str) -> str:
        return f"method_{class_name}.{method_name}"

    def _push_scope(self) -> None:
        self._type_scopes.append({})

    def _pop_scope(self) -> None:
        if len(self._type_scopes) > 1:
            self._type_scopes.pop()

    def _bind_var_type(self, name: str, type_name: str) -> None:
        self._type_scopes[-1][name] = type_name

    def _lookup_var_type(self, name: str) -> str | None:
        for scope in reversed(self._type_scopes):
            if name in scope:
                return scope[name]
        return None

    def _register_class(self, node: ClassDecl) -> None:
        self._class_parents[node.name] = node.parent
        self._class_fields[node.name] = {
            field_decl.name: field_decl.var_type.name for field_decl in node.fields
        }
        self._method_returns[node.name] = {
            method.name: method.return_type.name for method in node.methods
        }

    def _register_signatures(self, node: ASTNode) -> None:
        if isinstance(node, Program):
            for decl in node.declarations:
                if isinstance(decl, FuncDecl):
                    self._func_returns[decl.name] = decl.return_type.name
                elif isinstance(decl, ClassDecl):
                    self._register_class(decl)
        elif isinstance(node, FuncDecl):
            self._func_returns[node.name] = node.return_type.name
        elif isinstance(node, ClassDecl):
            self._register_class(node)

    def _lookup_field_type(self, class_name: str, field_name: str) -> str | None:
        current: str | None = class_name
        visited: set[str] = set()
        while current is not None and current not in visited:
            visited.add(current)
            fields_map = self._class_fields.get(current)
            if fields_map and field_name in fields_map:
                return fields_map[field_name]
            current = self._class_parents.get(current)
        return None

    def _lookup_method_return(self, class_name: str, method_name: str) -> str | None:
        current: str | None = class_name
        visited: set[str] = set()
        while current is not None and current not in visited:
            visited.add(current)
            methods_map = self._method_returns.get(current)
            if methods_map and method_name in methods_map:
                return methods_map[method_name]
            current = self._class_parents.get(current)
        return None

    def _resolve_expr_type(self, expr: Expr) -> str | None:
        if isinstance(expr, Identifier):
            local_type = self._lookup_var_type(expr.name)
            if local_type is not None:
                return local_type
            if self._current_class is not None:
                return self._lookup_field_type(self._current_class, expr.name)
            return None
        if isinstance(expr, ThisExpr):
            return self._current_class
        if isinstance(expr, NewExpr):
            return expr.class_name
        if isinstance(expr, MemberAccess):
            obj_type = self._resolve_expr_type(expr.obj)
            if obj_type is not None:
                return self._lookup_field_type(obj_type, expr.member)
        return None

    def translate(self, node: ASTNode) -> SDTResult:
        if self._depth == 0:
            self._register_signatures(node)
        return super().translate(node)

    def _translate_scoped_block(self, statements: list[Stmt]) -> list[TACInstruction]:
        self._push_scope()
        try:
            return self.translate_block(statements)
        finally:
            self._pop_scope()

    def _lower_args(
        self, args: list[Expr]
    ) -> tuple[list[TACInstruction], list[TACInstruction]]:
        code: list[TACInstruction] = []
        param_instrs: list[TACInstruction] = []

        for idx, arg in enumerate(args):
            arg_res = self.translate(arg)
            code.extend(arg_res.code)
            place = arg_res.place

            has_later_call = any(self._contains_call(later) for later in args[idx + 1 :])
            if isinstance(arg, Identifier) and place is not None and has_later_call:
                snapshot = self.new_temp()
                code.append(TACInstruction(TACOp.ASSIGN, arg1=place, result=snapshot))
                place = snapshot

            param_instrs.append(TACInstruction(TACOp.PARAM, arg1=place))

        return code, param_instrs

    def visit_VarDecl(self, node: VarDecl) -> SDTResult:
        if node.initializer is None:
            self._bind_var_type(node.name, node.var_type.name)
            return SDTResult(place=node.name, data_type=node.var_type.name)

        init_res = self.translate(node.initializer)
        self._bind_var_type(node.name, node.var_type.name)
        code = [
            *init_res.code,
            TACInstruction(TACOp.ASSIGN, arg1=init_res.place, result=node.name),
        ]
        return SDTResult(place=node.name, code=code, data_type=node.var_type.name)

    def visit_AssignStmt(self, node: AssignStmt) -> SDTResult:
        if isinstance(node.target, Identifier):
            val_res = self.translate(node.value)
            code = [
                *val_res.code,
                TACInstruction(TACOp.ASSIGN, arg1=val_res.place, result=node.target.name),
            ]
            return SDTResult(place=node.target.name, code=code)

        if isinstance(node.target, IndexAccess):
            target_res = self.translate(node.target.target)
            idx_res = self.translate(node.target.index)
            val_res = self.translate(node.value)
            code = [
                *target_res.code,
                *idx_res.code,
                *val_res.code,
                TACInstruction(
                    TACOp.ARRAY_SET,
                    arg1=idx_res.place,
                    arg2=val_res.place,
                    result=target_res.place,
                ),
            ]
            return SDTResult(code=code)

        if isinstance(node.target, MemberAccess):
            obj_res = self.translate(node.target.obj)
            val_res = self.translate(node.value)
            code = [
                *obj_res.code,
                *val_res.code,
                TACInstruction(
                    TACOp.SET_FIELD,
                    arg1=node.target.member,
                    arg2=val_res.place,
                    result=obj_res.place,
                ),
            ]
            return SDTResult(code=code)

        self.error_handler.report(
            ErrorPhase.CODEGEN,
            f"Unsupported assignment target: {type(node.target).__name__}",
            line=node.line,
            column=node.column,
        )
        return SDTResult()

    def visit_IfStmt(self, node: IfStmt) -> SDTResult:
        cond_res = self.translate(node.condition)
        if not node.else_branch:
            end_label = self.new_label()
            code = [
                *cond_res.code,
                TACInstruction(TACOp.IF_FALSE, arg1=cond_res.place, result=end_label),
                *self._translate_scoped_block(node.then_branch),
                TACInstruction(TACOp.LABEL, result=end_label),
            ]
            return SDTResult(code=code)

        else_label = self.new_label()
        end_label = self.new_label()
        code = [
            *cond_res.code,
            TACInstruction(TACOp.IF_FALSE, arg1=cond_res.place, result=else_label),
            *self._translate_scoped_block(node.then_branch),
            TACInstruction(TACOp.GOTO, result=end_label),
            TACInstruction(TACOp.LABEL, result=else_label),
            *self._translate_scoped_block(node.else_branch),
            TACInstruction(TACOp.LABEL, result=end_label),
        ]
        return SDTResult(code=code)

    def visit_ArrayLiteral(self, node: ArrayLiteral) -> SDTResult:
        arr_temp = self.new_temp()
        code: list[TACInstruction] = [
            TACInstruction(TACOp.ARRAY_NEW, arg1=str(len(node.elements)), result=arr_temp)
        ]

        for idx, elem in enumerate(node.elements):
            elem_res = self.translate(elem)
            code.extend(elem_res.code)
            code.append(
                TACInstruction(
                    TACOp.ARRAY_SET,
                    arg1=str(idx),
                    arg2=elem_res.place,
                    result=arr_temp,
                )
            )
        return SDTResult(place=arr_temp, code=code, data_type="array")

    def visit_IndexAccess(self, node: IndexAccess) -> SDTResult:
        target_res = self.translate(node.target)
        idx_res = self.translate(node.index)
        temp = self.new_temp()
        code = [
            *target_res.code,
            *idx_res.code,
            TACInstruction(
                TACOp.ARRAY_GET,
                arg1=target_res.place,
                arg2=idx_res.place,
                result=temp,
            ),
        ]
        return SDTResult(place=temp, code=code)

    def visit_FuncCall(self, node: FuncCall) -> SDTResult:
        if node.callee == "print":
            if len(node.args) != 1:
                self.error_handler.report(
                    ErrorPhase.CODEGEN,
                    f"print() expects exactly 1 argument, got {len(node.args)}",
                    line=node.line,
                    column=node.column,
                )
                return SDTResult()
            arg_res = self.translate(node.args[0])
            code = [
                *arg_res.code,
                TACInstruction(TACOp.PRINT, arg1=arg_res.place),
            ]
            return SDTResult(code=code, data_type="void")

        arg_code, param_instrs = self._lower_args(node.args)
        ret_type = self._func_returns.get(node.callee)
        result_place = None if ret_type == "void" else self.new_temp()
        code = [
            *arg_code,
            *param_instrs,
            TACInstruction(
                TACOp.CALL,
                arg1=self._func_label(node.callee),
                arg2=str(len(node.args)),
                result=result_place,
            ),
        ]
        return SDTResult(place=result_place, code=code, data_type=ret_type)

    def visit_MethodCall(self, node: MethodCall) -> SDTResult:
        obj_res = self.translate(node.obj)
        obj_type = obj_res.data_type or self._resolve_expr_type(node.obj)

        if obj_type == "stack" and node.method == "push":
            if len(node.args) != 1:
                self.error_handler.report(
                    ErrorPhase.CODEGEN,
                    f"stack.push() expects exactly 1 argument, got {len(node.args)}",
                    line=node.line,
                    column=node.column,
                )
                return SDTResult(code=obj_res.code)
            arg_res = self.translate(node.args[0])
            code = [
                *obj_res.code,
                *arg_res.code,
                TACInstruction(TACOp.STACK_PUSH, arg1=obj_res.place, arg2=arg_res.place),
            ]
            return SDTResult(code=code, data_type="void")

        if obj_type == "stack" and node.method == "pop":
            if node.args:
                self.error_handler.report(
                    ErrorPhase.CODEGEN,
                    f"stack.pop() expects 0 arguments, got {len(node.args)}",
                    line=node.line,
                    column=node.column,
                )
                return SDTResult(code=obj_res.code)
            temp = self.new_temp()
            code = [
                *obj_res.code,
                TACInstruction(TACOp.STACK_POP, arg1=obj_res.place, result=temp),
            ]
            return SDTResult(place=temp, code=code)

        arg_code, param_instrs = self._lower_args(node.args)
        ret_type = (
            self._lookup_method_return(obj_type, node.method)
            if obj_type is not None
            else None
        )
        result_place = None if ret_type == "void" else self.new_temp()
        code = [
            *obj_res.code,
            *arg_code,
            *param_instrs,
            TACInstruction(
                TACOp.METHOD_CALL,
                arg1=f"{obj_res.place}.{node.method}",
                arg2=str(len(node.args)),
                result=result_place,
            ),
        ]
        return SDTResult(place=result_place, code=code, data_type=ret_type)

    def visit_ForStmt(self, node: ForStmt) -> SDTResult:
        self._push_scope()
        try:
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

            code.extend(self._translate_scoped_block(node.body))

            if node.update is not None:
                code.extend(self.translate(node.update).code)

            code.append(TACInstruction(TACOp.GOTO, result=start_label))
            code.append(TACInstruction(TACOp.LABEL, result=end_label))
            return SDTResult(code=code)
        finally:
            self._pop_scope()

    def visit_DoWhileStmt(self, node: DoWhileStmt) -> SDTResult:
        start_label = self.new_label()
        end_label = self.new_label()

        code: list[TACInstruction] = [TACInstruction(TACOp.LABEL, result=start_label)]
        code.extend(self._translate_scoped_block(node.body))

        cond_res = self.translate(node.condition)
        code.extend(cond_res.code)
        code.append(TACInstruction(TACOp.IF_FALSE, arg1=cond_res.place, result=end_label))
        code.append(TACInstruction(TACOp.GOTO, result=start_label))
        code.append(TACInstruction(TACOp.LABEL, result=end_label))
        return SDTResult(code=code)

    def _lower_callable(
        self,
        label: str,
        node: FuncDecl,
        owner_class: str | None = None,
    ) -> list[TACInstruction]:
        self._push_scope()
        try:
            code: list[TACInstruction] = [TACInstruction(TACOp.LABEL, result=label)]
            param_offset = 0

            if owner_class is not None:
                code.append(TACInstruction(TACOp.FUNC_PARAM, arg1="this", arg2="0"))
                self._bind_var_type("this", owner_class)
                param_offset = 1

            for idx, param in enumerate(node.params, start=param_offset):
                code.append(TACInstruction(TACOp.FUNC_PARAM, arg1=param.name, arg2=str(idx)))
                self._bind_var_type(param.name, param.param_type.name)

            code.extend(self.translate_block(node.body))

            if not code or code[-1].op != TACOp.RETURN:
                code.append(TACInstruction(TACOp.RETURN))

            return code
        finally:
            self._pop_scope()

    def visit_FuncDecl(self, node: FuncDecl) -> SDTResult:
        entry_label = self._func_label(node.name)
        code = self._lower_callable(entry_label, node)
        return SDTResult(place=entry_label, code=code, data_type=node.return_type.name)

    def visit_ClassDecl(self, node: ClassDecl) -> SDTResult:
        prev_class = self._current_class
        self._current_class = node.name
        code: list[TACInstruction] = []
        try:
            for method in node.methods:
                method_label = self._method_label(node.name, method.name)
                code.extend(self._lower_callable(method_label, method, owner_class=node.name))
            return SDTResult(place=node.name, code=code)
        finally:
            self._current_class = prev_class

    def visit_NewExpr(self, node: NewExpr) -> SDTResult:
        arg_code, param_instrs = self._lower_args(node.args)
        temp = self.new_temp()
        arg_count = str(len(node.args)) if node.args else None
        code = [
            *arg_code,
            *param_instrs,
            TACInstruction(
                TACOp.NEW_OBJ,
                arg1=node.class_name,
                arg2=arg_count,
                result=temp,
            ),
        ]
        return SDTResult(place=temp, code=code, data_type=node.class_name)

    def visit_MemberAccess(self, node: MemberAccess) -> SDTResult:
        obj_res = self.translate(node.obj)
        temp = self.new_temp()
        obj_type = obj_res.data_type or self._resolve_expr_type(node.obj)
        field_type = (
            self._lookup_field_type(obj_type, node.member)
            if obj_type is not None
            else None
        )
        code = [
            *obj_res.code,
            TACInstruction(
                TACOp.GET_FIELD,
                arg1=obj_res.place,
                arg2=node.member,
                result=temp,
            ),
        ]
        return SDTResult(place=temp, code=code, data_type=field_type)

    def visit_Program(self, node: Program) -> SDTResult:
        top_level: list[Stmt] = []
        definitions: list[Stmt] = []
        has_main = False

        for decl in node.declarations:
            if isinstance(decl, (FuncDecl, ClassDecl)):
                definitions.append(decl)
                if isinstance(decl, FuncDecl) and decl.name == "main":
                    has_main = True
            else:
                top_level.append(decl)

        code = self.translate_block(top_level)
        if not definitions:
            return SDTResult(code=code)

        if has_main:
            code.append(
                TACInstruction(
                    TACOp.CALL,
                    arg1=self._func_label("main"),
                    arg2="0",
                )
            )

        end_label = self.new_label()
        code.append(TACInstruction(TACOp.GOTO, result=end_label))
        code.extend(self.translate_block(definitions))
        code.append(TACInstruction(TACOp.LABEL, result=end_label))
        return SDTResult(code=code)

def generate_tac(
    ast: ASTNode,
    error_handler: ErrorHandler | None = None,
) -> list[TACInstruction]:
    generator = TACGenerator(error_handler=error_handler)
    return generator.translate(ast).code