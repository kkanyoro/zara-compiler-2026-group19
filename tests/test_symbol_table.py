import sys
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common.error_handler import ErrorHandler, ErrorPhase
from symbol_table.symbol_table import SymbolKind, SymbolTable, SymbolTableError


class TestSymbolTable(unittest.TestCase):
    def setUp(self) -> None:
        self.errors = ErrorHandler()
        self.st = SymbolTable(error_handler=self.errors)

    def test_add_and_retrieve_all_five_zara_types(self) -> None:
        self.st.add("maxCapacity", "int", value=100, line=2, column=5)
        self.st.add("passThreshold", "float", value=60.5, line=3, column=7)
        self.st.add("unitCode", "string", value="CCS 3207", line=4, column=8)
        self.st.add("marks", "array", element_type="int", value=[0] * 5, line=5, column=7)
        self.st.add("undoHistory", "stack", element_type="string", value=[], line=6, column=7)

        self.assertEqual(self.st.retrieve("maxCapacity").value, 100)
        self.assertEqual(self.st.retrieve("passThreshold").data_type, "float")
        self.assertEqual(self.st.retrieve("unitCode").value, "CCS 3207")
        self.assertEqual(self.st.retrieve("marks").element_type, "int")
        self.assertEqual(self.st.retrieve("undoHistory").data_type, "stack")

    def test_subprogram_scoping_and_shadowing(self) -> None:
        self.st.add("maxCapacity", "int", value=100, line=2)
        self.st.add(
            "processCohort",
            "void",
            kind=SymbolKind.FUNCTION,
            params=[("count", "int")],
            line=18,
        )

        self.st.enter_scope("func:processCohort")
        self.st.add("count", "int", kind=SymbolKind.PARAMETER, value=5, line=18)
        self.st.add("maxCapacity", "int", value=30, line=19)

        local_sym = self.st.retrieve("maxCapacity")
        self.assertEqual(local_sym.value, 30)
        self.assertEqual(local_sym.scope_level, 1)

        self.st.exit_scope()

        global_sym = self.st.retrieve("maxCapacity")
        self.assertEqual(global_sym.value, 100)
        self.assertEqual(global_sym.scope_level, 0)

    def test_update_symbol_value_and_tac_alias(self) -> None:
        self.st.add("marks", "array", element_type="int", value=[0, 0, 0], line=5)
        updated = self.st.update("marks", value=[0, 10, 20], tac_name="t0", line=22)

        self.assertEqual(updated.value, [0, 10, 20])
        self.assertEqual(updated.tac_name, "t0")

    def test_duplicate_and_undeclared_errors_report_to_error_handler(self) -> None:
        self.st.add("passThreshold", "float", value=60.5, line=3)

        with self.assertRaises(SymbolTableError):
            self.st.add("passThreshold", "float", value=70.0, line=10)

        with self.assertRaises(SymbolTableError):
            self.st.retrieve("missingVar", line=12, column=4)

        semantic_errors = self.errors.get_by_phase(ErrorPhase.SEMANTIC)
        self.assertEqual(len(semantic_errors), 2)

    def test_void_rejected_for_non_subprograms_and_parameters(self) -> None:
        # Allowed for functions and methods
        fn = self.st.add("resetAll", "void", kind=SymbolKind.FUNCTION, line=1)
        self.assertEqual(fn.data_type, "void")

        # Rejected for variables, parameters, fields, and function parameter signatures
        with self.assertRaises(SymbolTableError):
            self.st.add("badVar", "void", kind=SymbolKind.VARIABLE, line=2)

        with self.assertRaises(SymbolTableError):
            self.st.add("badParam", "void", kind=SymbolKind.PARAMETER, line=3)

        with self.assertRaises(SymbolTableError):
            self.st.add(
                "badFuncSig",
                "int",
                kind=SymbolKind.FUNCTION,
                params=[("x", "void")],
                line=4,
            )

    def test_element_type_validated_in_add_and_update(self) -> None:
        # Non-container types cannot carry element_type metadata
        with self.assertRaises(SymbolTableError):
            self.st.add("scalarWithElem", "int", element_type="string", line=1)

        # Container types reject 'void' or unknown element types
        with self.assertRaises(SymbolTableError):
            self.st.add("voidArray", "array", element_type="void", line=2)

        self.st.add("scalarNum", "int", value=10, line=3)
        with self.assertRaises(SymbolTableError):
            self.st.update("scalarNum", element_type="int", line=4)

        self.st.add("dynStack", "stack", element_type="int", line=5)
        with self.assertRaises(SymbolTableError):
            self.st.update("dynStack", element_type="void", line=6)

        # Passing None clears an existing element type on a container
        cleared = self.st.update("dynStack", element_type=None, line=7)
        self.assertIsNone(cleared.element_type)


if __name__ == "__main__":
    unittest.main()