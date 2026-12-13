import argparse
import sys
import importlib
from pathlib import Path
from typing import Any, Callable

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common.error_handler import ErrorHandler

STAGES = ("tokens", "ast", "semantic", "tac", "opt", "asm")

def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="zara",
        description="Zara Compiler (Fantastic Four ➃ )",
    )
    parser.add_argument("source", help="Path to the .zara source file")
    parser.add_argument(
        "--parser",
        choices=("top-down", "bottom-up"),
        default="top-down",
        help="Parser strategy to use (default: top-down)",
    )
    parser.add_argument(
        "--stop-after",
        choices=STAGES,
        default="asm",
        help="Stop compilation after the specified stage (default: asm)",
    )
    parser.add_argument("-o", "--output", help="Write target assembly to a file")

    # Optional flags to inspect intermediate outputs without stopping
    parser.add_argument("--show-tokens", action="store_true", help="Print lexer tokens")
    parser.add_argument("--show-ast", action="store_true", help="Print parsed AST")
    parser.add_argument("--show-tac", action="store_true", help="Print generated TAC")
    parser.add_argument("--show-opt", action="store_true", help="Print optimized TAC")
    parser.add_argument("--show-asm", action="store_true", help="Print target assembly")

    return parser.parse_args(argv)


class StageNotReadyError(Exception):
    """Raised when a compiler stage module or entry function is not yet built"""

def read_source_file(source_path: str) -> str:
    path = Path(source_path)
    if not path.is_file():
        raise FileNotFoundError(f"Source file not found: {source_path}")
    if path.suffix != ".zara":
        raise ValueError(f"Expected a .zara file, got: {path.name}")
    return path.read_text(encoding="utf-8")

def load_stage(module_name: str, func_name: str) -> Callable[..., Any]:
    try:
        module = importlib.import_module(module_name)
        return getattr(module, func_name)
    except ModuleNotFoundError as exc:
        if exc.name in (module_name, module_name.split(".")[0]):
            raise StageNotReadyError(f"{module_name} is not implemented yet") from exc
        raise
    except AttributeError as exc:
        raise StageNotReadyError(f"{module_name}.{func_name} is not implemented yet") from exc
    
def print_stage(title: str, data: Any) -> None:
    print(f"{title}")
    if isinstance(data, (list, tuple)):
        print("\n".join(str(item) for item in data))
    else:
        print(data)


def fail_on_errors(error_handler: ErrorHandler) -> bool:
    if error_handler.has_errors():
        print(error_handler.format_all(), file=sys.stderr)
        return True
    return False


def run_pipeline(source: str, args: argparse.Namespace) -> int:
    errors = ErrorHandler()

    # Lexical analysis(tokens)
    tokenize = load_stage("lexer.lexer", "tokenize")
    tokens = tokenize(source, errors)
    if fail_on_errors(errors):
        return 1
    if args.show_tokens or args.stop_after == "tokens":
        print_stage("Tokens", tokens)
    if args.stop_after == "tokens":
        return 0

    # Syntax analysis(ast)
    parser_mod = (
        "parser_top_down.parser"
        if args.parser == "top-down"
        else "parser_bottom_up.parser"
    )
    parse = load_stage(parser_mod, "parse")
    ast = parse(tokens, errors)
    if fail_on_errors(errors):
        return 1
    if args.show_ast or args.stop_after == "ast":
        print_stage(f"AST ({args.parser})", ast)
    if args.stop_after == "ast":
        return 0

    # Semantic analysis(semantic)
    analyze = load_stage("semantic.analyzer", "analyze")
    analyzed = analyze(ast, errors)
    if analyzed is not None:
        ast = analyzed
    if fail_on_errors(errors):
        return 1
    if args.stop_after == "semantic":
        print("Semantic analysis passed.")
        return 0

    # SDT & TAC generation(tac)
    generate_tac = load_stage("sdt_ir.tac_generator", "generate_tac")
    tac = generate_tac(ast, errors)
    if fail_on_errors(errors):
        return 1
    if args.show_tac or args.stop_after == "tac":
        print_stage("Three-Address Code (TAC)", tac)
    if args.stop_after == "tac":
        return 0

    # Optimization(opt)
    optimize = load_stage("optimizer.optimizer", "optimize")
    opt_tac = optimize(tac)
    if args.show_opt or args.stop_after == "opt":
        print_stage("Optimized TAC", opt_tac)
    if args.stop_after == "opt":
        return 0

    # Target code generation(asm)
    generate_code = load_stage("codegen.generator", "generate_code")
    asm = generate_code(opt_tac)
    asm_text = "\n".join(str(line) for line in asm) if isinstance(asm, (list, tuple)) else str(asm)

    if args.output:
        Path(args.output).write_text(asm_text + "\n", encoding="utf-8")
        print(f"Wrote target assembly to {args.output}")
    if args.show_asm or not args.output:
        print_stage("Target Assembly", asm_text)

    return 0


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        source = read_source_file(args.source)
        return run_pipeline(source, args)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except StageNotReadyError as exc:
        print(f"Stopped: {exc}")
        return 0


if __name__ == "__main__":
    sys.exit(main())