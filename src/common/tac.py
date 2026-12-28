from dataclasses import dataclass
from enum import Enum

class TACOp(Enum):
    ADD = "+"
    SUB = "-"
    MUL = "*"
    DIV = "/"
    NEG = "NEG"
    LT = "<"
    GT = ">"
    EQ = "=="

    ASSIGN = "="
    LABEL = "LABEL"
    GOTO = "GOTO"
    IF_FALSE = "IF_FALSE"

    PARAM = "PARAM"
    FUNC_PARAM = "FUNC_PARAM"
    CALL = "CALL"
    RETURN = "RETURN"
    PRINT = "PRINT"

    ARRAY_NEW = "ARRAY_NEW"
    ARRAY_GET = "ARRAY_GET"
    ARRAY_SET = "ARRAY_SET"
    STACK_PUSH = "STACK_PUSH"
    STACK_POP = "STACK_POP"

    NEW_OBJ = "NEW_OBJ"
    GET_FIELD = "GET_FIELD"
    SET_FIELD = "SET_FIELD"
    METHOD_CALL = "METHOD_CALL" # arg1="obj.method", arg2=arg_count

@dataclass
class TACInstruction:
    op: TACOp
    arg1: str | None = None
    arg2: str | None = None
    result: str | None = None

    def __str__(self) -> str:
        match self.op:
            case TACOp.ADD | TACOp.SUB | TACOp.MUL | TACOp.DIV | TACOp.LT | TACOp.GT | TACOp.EQ:
                return f"{self.result} = {self.arg1} {self.op.value} {self.arg2}"
            case TACOp.NEG:
                return f"{self.result} = -{self.arg1}"
            case TACOp.ASSIGN:
                return f"{self.result} = {self.arg1}"
            case TACOp.LABEL:
                return f"{self.result}:"
            case TACOp.GOTO:
                return f"goto {self.result}"
            case TACOp.IF_FALSE:
                return f"ifFalse {self.arg1} goto {self.result}"
            case TACOp.PARAM:
                return f"param {self.arg1}"
            case TACOp.FUNC_PARAM:
                return f"param_def {self.arg1}, {self.arg2}"
            case TACOp.RETURN:
                return f"return {self.arg1}" if self.arg1 else "return"
            case TACOp.PRINT:
                return f"print {self.arg1}"
            case TACOp.ARRAY_NEW:
                return f"{self.result} = new_array {self.arg1}"
            case TACOp.ARRAY_GET:
                return f"{self.result} = {self.arg1}[{self.arg2}]"
            case TACOp.ARRAY_SET:
                return f"{self.result}[{self.arg1}] = {self.arg2}"
            case TACOp.STACK_PUSH:
                return f"push {self.arg1}, {self.arg2}"
            case TACOp.STACK_POP:
                return f"{self.result} = pop {self.arg1}"
            case TACOp.NEW_OBJ:
                suffix = f", {self.arg2}" if self.arg2 is not None else ""
                return f"{self.result} = new {self.arg1}{suffix}"
            case TACOp.GET_FIELD:
                return f"{self.result} = {self.arg1}.{self.arg2}"
            case TACOp.SET_FIELD:
                return f"{self.result}.{self.arg1} = {self.arg2}"
            case TACOp.CALL | TACOp.METHOD_CALL:
                prefix = f"{self.result} = " if self.result else ""
                suffix = f", {self.arg2}" if self.arg2 is not None else ""
                return f"{prefix}call {self.arg1}{suffix}"