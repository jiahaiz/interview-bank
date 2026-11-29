import ast
import inspect
import os
from abc import ABC
from abc import abstractmethod
from dataclasses import dataclass
from typing import Self
from typing import override


def _extract_var_name(frame: inspect.FrameInfo) -> str | None:
    source = (frame.code_context or [""])[0].strip()
    try:
        tree: ast.AST = ast.parse(source, mode="eval")
    except SyntaxError:
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return None

    # 取 `x = SomeClient(...)` 或 `x: T = SomeClient(...)` 里的变量名，用于打印
    if isinstance(tree, ast.Module) and tree.body:
        stmt = tree.body[0]
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            target = stmt.targets[0]
            if isinstance(target, ast.Name):
                return target.id
        if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            return stmt.target.id

    return None


@dataclass
class SourceMeta:
    file: str
    line: int
    name: str | None

    @override
    def __repr__(self) -> str:
        if self.name:
            return self.name

        return f"{self.file}:{self.line}"


class Client(ABC):
    source_meta: SourceMeta

    def __new__(cls, *args: object, **kwargs: object) -> Self:
        instance = super().__new__(cls)
        frame = inspect.stack()[1]
        file_name: str = os.path.relpath(frame.filename)
        name: str | None = _extract_var_name(frame)
        instance.source_meta = SourceMeta(file=file_name, line=frame.lineno, name=name)

        return instance

    @override
    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self.source_meta}>"

    @abstractmethod
    def act(self) -> list[tuple[str, object]]:
        pass

    @abstractmethod
    def notify(self, message: str, data: object) -> None:
        pass
