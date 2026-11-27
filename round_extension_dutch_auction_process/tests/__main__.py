import ast
import importlib
import os
import sys
import unittest
from pathlib import Path

from tests.framework import Runner


def _find_test_at_line(filepath: str, lineno: int) -> tuple[str, str] | None:
    with open(filepath) as f:
        tree = ast.parse(f.read())
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name.startswith("test"):
                    end = getattr(item, "end_lineno", item.lineno)
                    if item.lineno <= lineno <= end:
                        return node.name, item.name
    return None


def _parse_target(arg: str) -> tuple[str, str | None, str | None, list[int] | None]:
    if "::" in arg:
        parts = arg.split("::")
        classname = parts[1] if len(parts) > 1 else None
        methodname = parts[2] if len(parts) > 2 else None
        return parts[0], classname, methodname, None
    last_colon = arg.rfind(":")
    if last_colon > 0:
        after = arg[last_colon + 1 :]
        parts = after.split(",")
        if all(p.isdigit() for p in parts):
            return arg[:last_colon], None, None, [int(p) for p in parts]
    return arg, None, None, None


def _path_to_module(filepath: str) -> str:
    parts = Path(filepath).with_suffix("").parts
    return ".".join(p for p in parts if p not in (".", ".."))


def _load_suite(arg: str) -> unittest.TestSuite:
    filepath, classname, methodname, line_numbers = _parse_target(arg)
    module = importlib.import_module(_path_to_module(filepath))
    loader = unittest.TestLoader()

    if line_numbers is not None:
        suite = unittest.TestSuite()
        seen: set[tuple[str, str]] = set()
        for line_number in line_numbers:
            found = _find_test_at_line(filepath, line_number)
            if found is None:
                print(f"No test found at {filepath}:{line_number}", file=sys.stderr)
                sys.exit(1)
            if found not in seen:
                seen.add(found)
                class_name, method_name = found
                suite.addTests(
                    loader.loadTestsFromName(f"{class_name}.{method_name}", module)
                )
        return suite

    if classname and methodname:
        return loader.loadTestsFromName(f"{classname}.{methodname}", module)
    elif classname:
        return loader.loadTestsFromName(classname, module)
    else:
        return loader.loadTestsFromModule(module)


def _usage() -> str:
    prog = os.environ.get("TEST_PROG", str(Path(sys.argv[0]).relative_to(Path.cwd())))
    return f"""\
Usage: {prog} [OPTIONS] [TARGET ...]

Run all tests, or narrow to a specific file, class, or method.

  {prog}                                      run all tests
  {prog} tests/my_tests.py                    run one file
  {prog} tests/my_tests.py:42                 run test containing line 42
  {prog} tests/my_tests.py:42,63,89           run tests at multiple lines
  {prog} tests/my_tests.py::MyTests           run one class
  {prog} tests/my_tests.py::MyTests::test_foo run one method

Options:
  --with-output    show print output from tests

Multiple targets are accepted and run together.
"""


def main() -> None:
    args = sys.argv[1:]

    if args and args[0] in ("--help", "--usage"):
        print(_usage(), end="")
        sys.exit(0)

    show_output = "--with-output" in args
    args = [arg for arg in args if arg != "--with-output"]

    unknown = [arg for arg in args if arg.startswith("-")]
    if unknown:
        print(f"Unknown option(s): {' '.join(unknown)}", file=sys.stderr)
        print(_usage(), end="", file=sys.stderr)
        sys.exit(1)

    if args:
        suite = unittest.TestSuite()
        for arg in args:
            suite.addTests(_load_suite(arg))
    else:
        tests_dir = str(Path(__file__).parent)
        suite = unittest.TestLoader().discover(
            start_dir=tests_dir, pattern="*_tests.py"
        )

    result = Runner(show_output=show_output).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)


main()
