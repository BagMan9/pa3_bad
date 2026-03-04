from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum, auto
from typing import Callable, Literal

from helpers.files import LexLoc
from helpers.printing_trees import NodeString


class METATYPES(Enum):
    LPAREN = auto()
    RPAREN = auto()
    ASSIGN = auto()
    PRINT = auto()


class OPTYPE(Enum):
    UNARY = auto()
    BINARY = auto()
    XARY = auto()


class DTYPE(Enum):
    SIMPLE = auto()
    COMPOUND = auto()


@dataclass
class OpDesc:
    associative: Literal["LEFT", "RIGHT"]
    symbol: str
    rank: int
    clss: OPTYPE
    word: str


# I hate this
def intLit(x: str, p: str | None) -> MS:
    if x == "00":
        return MS.FAIL
    if x == "0" and p == "0":
        # raise ValueError("Invalid variable character: i")  # Just for you professor
        return MS.FAIL
    if x.isdigit():
        if p is not None and p.isdigit():
            return MS.PASS
        else:
            return MS.PASSSTOP
    else:
        return MS.FAIL


LANGUAGE = {
    "keywords": {
        "+": {
            "type": OpDesc("LEFT", "+", 1, OPTYPE.BINARY, "PLUS"),
            "opt": {"name": "PLUS"},
        },
        "-": {
            "type": OpDesc("LEFT", "-", 0, OPTYPE.BINARY, "MINUS"),
            "opt": {"name": "MINUS"},
        },
        "/": {
            "type": OpDesc("LEFT", "/", 2, OPTYPE.BINARY, "DIVIDE"),
            "opt": {"name": "DIVIDE"},
        },
        "*": {
            "type": OpDesc("LEFT", "*", 3, OPTYPE.BINARY, "TIMES"),
            "opt": {"name": "TIMES"},
        },
        "^": {
            "type": OpDesc("RIGHT", "^", 4, OPTYPE.BINARY, "EXPONENT"),
            "opt": {"name": "EXPONENT"},
        },
        "p": {"type": METATYPES.PRINT, "opt": {"name": "PRINT"}},
        "(": {"type": METATYPES.LPAREN, "opt": {"name": "LPAREN"}},
        ")": {"type": METATYPES.RPAREN, "opt": {"name": "RPAREN"}},
        "=": {"type": METATYPES.ASSIGN, "opt": {"name": "ASSIGN"}},
    },
}
L_TYPES = {"integer": {"decl": "i", "match": intLit}}


def print_template(
    type: str, lexeme: str, name: str | None = None, intval: str | None = None
):
    return f"[Token type: TokenType.{type}; lexeme: {lexeme}{'' if intval is None else f'; intval: {intval}'}{'' if name is None else f'intval: {name}'}]"


class RealToken(ABC):
    def __init__(self, string: str, loc: LexLoc) -> None:
        self.string = string
        self.loc = loc


class BinaryOp(RealToken):
    def __init__(self, string: str, loc: LexLoc) -> None:
        super().__init__(string, loc)

    def __str__(self) -> str:
        lut = {"+": "PLUS", "-": "MINUS", "/": "DIVIDE", "*": "TIMES", "^": "EXPONENT"}
        return print_template(lut[self.string], self.string)


class AssignToken(RealToken):
    def __init__(self, string: str, loc: LexLoc) -> None:
        super().__init__(string, loc)

    def __str__(self) -> str:
        return print_template("ASSIGN", self.string)


class Lparen(RealToken):
    def __init__(self, string: str, loc: LexLoc) -> None:
        super().__init__(string, loc)

    def __str__(self) -> str:
        return print_template("LPAREN", self.string)


class Rparen(RealToken):
    def __init__(self, string: str, loc: LexLoc) -> None:
        super().__init__(string, loc)

    def __str__(self) -> str:
        return print_template("RPAREN", self.string)


class PrintToken(RealToken):
    def __init__(self, string: str, loc: LexLoc) -> None:
        super().__init__(string, loc)

    def __str__(self) -> str:
        return print_template("PRINT", self.string)


class LitToken(RealToken):
    def __init__(self, string: str, loc: LexLoc) -> None:
        super().__init__(string, loc)

    def __str__(self) -> str:
        return print_template("INTLIT", self.string, intval=self.string)


class TypeToken(RealToken):
    def __init__(self, string: str, loc: LexLoc) -> None:
        super().__init__(string, loc)

    def __str__(self) -> str:
        return print_template("TYPE", self.string)


class VarToken(RealToken):
    def __init__(self, string: str, loc: LexLoc) -> None:
        super().__init__(string, loc)

    def __str__(self) -> str:
        return print_template("VARREF", self.string)


class EOFToken(RealToken):
    def __init__(self, string: str, loc: LexLoc) -> None:
        super().__init__(string, loc)

    def __str__(self) -> str:
        return print_template("EOF", "")


class TokenStream:
    def __init__(self, lst: list[RealToken]) -> None:
        if not isinstance(lst[-1], EOFToken):
            raise Exception("No EOF token at end of stream!")
        self._lst: list[RealToken] = lst

    def next(self) -> RealToken:
        return self._lst.pop(0)

    def peek(self) -> RealToken:
        return self._lst[0]

    @property
    def empty(self) -> bool:
        return len(self._lst) == 0 or isinstance(self._lst[0], EOFToken)


class ParseNode(ABC):
    def __init__(self, token: RealToken) -> None:
        self.token: RealToken = token
        self.children: list[ParseNode] = []

    @property
    def terminal(self) -> bool:
        return len(self.children) == 0

    @property
    @abstractmethod
    def complete(self) -> bool:
        pass

    @abstractmethod
    def canadd(self, candidate: ParseNode) -> bool:
        pass

    @abstractmethod
    def filter(self, node: ParseNode) -> bool:
        pass

    def consume(self, node: ParseNode) -> bool:
        if self.filter(node):
            if not self.complete:
                self.children.append(node)
                return True
            return False  # Should probably never be called
        return False  # See  above

    def __recstr(self) -> NodeString:
        return NodeString(self.token.string, [x.__recstr() for x in self.children])

    def __str__(self) -> str:
        return self.__recstr().__str__()


# TODO: Will need something like "check" as parsing will not necessarily have knowledge of parameter counts
class TypeNode(ParseNode):
    def __init__(self, token: RealToken) -> None:
        self.isdecl = False
        super().__init__(token)

    def canadd(self, candidate: ParseNode) -> bool:
        return isinstance(candidate, RefNode | VarToken)

    @property
    def complete(self) -> bool:
        return (self.isdecl and len(self.children) == 1) or (
            not self.isdecl and len(self.children) == 0
        )

    def filter(self, node: ParseNode) -> bool:
        if isinstance(node, RefNode) and len(self.children) == 0:
            self.isdecl = True
            return True
        return False


# This entirely exists because I'm incredibly lazy and python has bad type checking
class ParenNode(ParseNode):
    def __init__(self, token: RealToken) -> None:
        super().__init__(token)

    def canadd(self, candidate: ParseNode) -> bool:
        return super().canadd(candidate)

    def filter(self, node: ParseNode) -> bool:
        return super().filter(node)

    @property
    def complete(self) -> bool:
        return True


class LPARENNODE(ParenNode):
    def __init__(self, token: RealToken) -> None:
        self.paren = "LEFT"
        super().__init__(token)


class RPARENNODE(ParenNode):
    def __init__(self, token: RealToken) -> None:
        self.paren = "RIGHT"
        super().__init__(token)


class EOFNode(ParseNode):
    def __init__(self, token: RealToken) -> None:
        super().__init__(token)

    def canadd(self, candidate: ParseNode) -> bool:
        return super().canadd(candidate)

    def filter(self, node: ParseNode) -> bool:
        return super().filter(node)

    @property
    def complete(self) -> bool:
        return super().complete


class OpNode(ParseNode):
    def __init__(self, token: RealToken, operation: OpDesc) -> None:
        self.operation: OpDesc = operation
        super().__init__(token)


class BinaryOpNode(OpNode):
    def __init__(
        self,
        token: RealToken,
        operation: OpDesc,
    ) -> None:
        super().__init__(token, operation)

    @property
    def complete(self) -> bool:
        return len(self.children) == 2

    def canadd(self, candidate: ParseNode) -> bool:
        return False  # Should probably not be used here

    # TODO: Make ParseError
    def filter(self, node: ParseNode) -> bool:
        if isinstance(node, ValNode):
            return True
        if isinstance(node, OpNode):
            if not node.complete:
                raise NotImplementedError
            return True
        raise NotImplementedError


# NOTE: Will need generic "func" node, one-offing print for now
class PrintNode(ParseNode):
    def __init__(self, token: RealToken):
        super().__init__(token)

    @property
    def complete(self) -> bool:
        return len(self.children) == 1

    def canadd(self, candidate: ParseNode) -> bool:
        return isinstance(candidate, RefNode)

    def filter(self, node: ParseNode) -> bool:
        if isinstance(node, RefNode):
            return True
        raise NotImplementedError


class AssignNode(ParseNode):
    def __init__(self, token: RealToken) -> None:
        super().__init__(token)

    @property
    def complete(self) -> bool:
        return len(self.children) == 2

    def canadd(self, candidate: ParseNode) -> bool:
        if len(self.children) == 0:
            if isinstance(candidate, RefNode | VarToken):
                return True
        if len(self.children) == 1:
            if isinstance(candidate, OpNode) or isinstance(candidate, ValNode):
                return True
        return False

    def filter(self, node: ParseNode) -> bool:
        if len(self.children) == 0:
            if isinstance(node, RefNode):
                return True
        if len(self.children) == 1:
            if isinstance(node, OpNode) or isinstance(node, ValNode):
                return True
        raise NotImplementedError


class ValNode(ParseNode):
    def __init__(self, token: RealToken) -> None:
        super().__init__(token)

    @property
    def complete(self) -> bool:  # Will need to change when I can name functions
        return True

    def filter(self, node: ParseNode) -> bool:
        return False  # Should never be called


class LitNode(ValNode):
    def __init__(self, token: RealToken) -> None:
        super().__init__(token)

    def canadd(self, candidate: ParseNode | RealToken) -> bool:
        return False


class RefNode(ValNode):
    def __init__(self, token: RealToken) -> None:
        super().__init__(token)

    def canadd(self, candidate: ParseNode | RealToken) -> bool:
        return False  # Will need to move to when I can name functions


"""
TODO: Figure out how to handle conditionals:
    - edge class?
    - own parse node <-- Leaning towards this, statement becomes top level parse node, linked to next ones
"""


@dataclass
class Statement:
    previous: None | ParseNode
    next: None | ParseNode


# This is unfortunately temporary
class MS(Enum):
    FAIL = auto()
    PASS = auto()
    PASSSTOP = auto()


@dataclass
class LangFeat(ABC):
    symbol: str
    token: type[RealToken]

    def __hash__(self) -> int:
        return hash(self.symbol)

    @abstractmethod
    def tokenMatch(
        self, candidate: str, peek: str | None = None
    ) -> tuple[MS, type[RealToken]]:
        pass


class Generic(LangFeat):
    def __init__(self, symbol: str, token: type[RealToken]) -> None:
        super().__init__(symbol, token)

    def tokenMatch(
        self, candidate: str, peek: str | None = None
    ) -> tuple[MS, type[RealToken]]:
        if candidate == self.symbol:
            return MS.PASSSTOP, self.token
        return MS.FAIL, self.token


class BinaryOperator(LangFeat):
    def __init__(self, symbol: str) -> None:
        super().__init__(symbol, BinaryOp)

    def tokenMatch(
        self, candidate: str, peek: str | None = None
    ) -> tuple[MS, type[RealToken]]:
        # NOTE:  Won't work for 2 char+ ops (like ++)
        if candidate == self.symbol:
            return MS.PASSSTOP, self.token
        return MS.FAIL, self.token


@dataclass
class LangType:
    decl: str
    name: str
    litMatch: Callable[[str, str | None], MS]

    def __hash__(self) -> int:
        return hash(self.decl)

    def tokenMatch(
        self, candidate: str, peek: str | None = None
    ) -> tuple[MS, type[RealToken]]:
        if len(candidate) < len(self.decl):
            if candidate == self.decl[: len(candidate)]:
                return MS.PASS, TypeToken
        if candidate == self.decl:
            # The following for Real Language checking, purposefully dead code for now
            return MS.PASSSTOP, TypeToken
            if peek is not None:  # pyright: ignore[reportUnreachable, reportUnreachable]
                if peek == " ":
                    return MS.PASSSTOP, TypeToken
                else:
                    return MS.FAIL, TypeToken
            else:
                return MS.PASS, TypeToken

        imm = self.litMatch(candidate, peek)
        return imm, LitToken


KEYWORDS: set[LangFeat] = {
    BinaryOperator("+"),
    BinaryOperator("-"),
    BinaryOperator("/"),
    BinaryOperator("*"),
    BinaryOperator("^"),
    Generic("=", AssignToken),
    Generic("(", Lparen),
    Generic(")", Rparen),
    Generic("p", PrintToken),
}

TYPES: set[LangType] = {LangType("i", "integer", intLit)}


def VARS(x: str, p: str):
    return x.isalpha()  # and not p.isalpha()
