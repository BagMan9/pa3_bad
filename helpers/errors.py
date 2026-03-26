from __future__ import annotations

from abc import ABC
from dataclasses import dataclass
from types import TracebackType

from helpers.files import LexLoc


@dataclass
class CompilerErrInfo:
    err: str
    loc: LexLoc
    code: int = 1


def handleCompilerError(e: CompilerException):
    # TODO: Fancy same-line detection stuff eventually, plain context printing for now using lex.show
    finalString = ""
    for err in e.errs:
        finalString += err.loc.show(err.err)
    print(e.headline + ":")
    print(finalString)
    exit(e.code)


class CompilerException(Exception, ABC):
    def __init__(
        self, headline: str, errs: list[CompilerErrInfo], exit_code: int = 1
    ) -> None:
        self.headline = headline
        self.errs = errs
        self.code = exit_code
        super().__init__(headline)


class TokenizerError(CompilerException):
    def __init__(self, headline: str, err: CompilerErrInfo) -> None:
        self._err = err
        super().__init__(headline, [err])


class ParseError(CompilerException):
    def __init__(self, err: CompilerErrInfo, exit_code: int = 1) -> None:
        self._err = err
        super().__init__("Parsing Error", [err], exit_code)


class CompilerContext:
    def __enter__(self):
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        exc_traceback: TracebackType | None,
    ):
        if exc_type is None:
            return True
        elif isinstance(exc_value, CompilerException):
            assert isinstance(exc_value, CompilerException)
            handleCompilerError(exc_value)
            return True
        else:
            raise
