from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Generic, TypeVar

from helpers.errors import CompilerErrInfo, TokenizerError
from helpers.files import LexLoc, RichFile

CT = TypeVar("CT")
T = TypeVar("T")


@dataclass
class Token(Generic[T]):
    loc: LexLoc
    value: str
    comps: list[type[T]]

    @property
    def kind(self) -> type[T]:
        return self.comps[0]

    def __repr__(self) -> str:
        return f"(Value: {self.value}, Kind: {self.kind.__name__})"


@dataclass
class Ref:
    pass


def regex_safe_str(x: str) -> str:
    if len(x) == 1:
        if x in {
            "+",
            "(",
            ")",
            "*",
            "^",
            "{",
            "}",
            "|",
            ".",
            "^",
            "$",
            "[",
            "]",
            "\\",
            "?",
        }:
            return rf"\{x}"
    return x


class TokenSet(Generic[CT]):
    def __init__(self, parent_classes: tuple[type[CT], ...], default: str) -> None:
        self.t_set: dict[str, list[type[CT | Ref]]] = {}
        for c in parent_classes:
            extra = set()
            if "all" not in c.__dict__:
                raise TypeError(f'{c.__name__} does not have attribute "{default}"')
            assert isinstance(c.__dict__[default], dict)
            if c.__dict__.get("token_meta"):
                extra |= c.__dict__["token_meta"]
            for s, t in c.__dict__[default].items():
                if self.t_set.get(t.symbol) is not None:
                    self.t_set[t.symbol].append(t)
                else:
                    self.t_set[t.symbol] = [t]
                for sx in extra:
                    self.t_set[t.__dict__[sx]] = [t]

        lexemes = list(self.t_set.keys())

        self.sorted = lexemes.copy()

        self.sorted.sort(key=lambda x: len(x), reverse=True)
        self.sorted.append(r"\w+")
        self.t_set[r"\w+"] = [Ref]

    @property
    def regex(self):
        re_string = (
            "|".join([rf"({regex_safe_str(x)})" for x in self.sorted])
            + r"|(\w+)"
            + r"|(\S+)"
        )

        return re.compile(re_string)

    def get_component(self, group_num: int) -> list[type[CT | Ref]]:
        return self.t_set[self.sorted[group_num - 1]]

    def tokenize(self, file: RichFile) -> list[Token[CT | Ref]]:
        ret: list[Token[CT | Ref]] = []
        regex = self.regex
        line_num = 1
        for line in file.readlines():
            for mat in re.finditer(regex, line):
                lookup = mat.lastindex
                span = mat.span()
                value = mat.group()
                if lookup == len(self.sorted) + 2:
                    raise TokenizerError(
                        "Unrecognized token",
                        CompilerErrInfo(
                            "Not recognized token", LexLoc(line_num, span, file)
                        ),
                    )
                assert lookup is not None
                ret.append(
                    Token(
                        LexLoc(line_num, span, file), value, self.get_component(lookup)
                    )
                )
            # tokens.append(
            #     Token(LexLoc(line_num, (len(line) - 1, len(line)), file), "DELIM", "")
            # )
            line_num += 1

        return ret


# D = TypeVar("D")
# Dn = TypeVar("Dn")
# Fn = TypeVar("Fn")
#
#
# class Trie(Generic[D]):
#     @dataclass
#     class TrieLoop(Generic[Dn, Fn]):
#         ref: str
#         next: list[Trie.TrieNode[Dn, Fn] | Trie.TrieRef[Dn, Fn]]
#         result: None | Fn
#         count: tuple[int, int] = (1, 1)
#
#         @property
#         def terminal(self) -> bool:
#             return self.next == []
#
#         @property
#         def hasexit(self) -> bool:
#             return self.result is not None
#
#     @dataclass
#     class TrieRef(Generic[Dn, Fn]):
#         ref: str
#         next: list[Trie.TrieNode[Dn, Fn] | Trie.TrieRef[Dn, Fn]]
#         result: None | Fn
#         count: tuple[int, int] = (1, 1)
#
#         @property
#         def terminal(self) -> bool:
#             return self.next == []
#
#         @property
#         def hasexit(self) -> bool:
#             return self.result is not None
#
#     @dataclass
#     class TrieNode(Generic[Dn, Fn]):
#         next: list[Trie.TrieNode[Dn, Fn] | Trie.TrieRef[Dn, Fn]]
#         data: Dn
#         result: None | Fn
#         count: tuple[int, int] = (1, 1)
#
#         def __hash__(self) -> int:
#             return self.data.__hash__()
#
#         def __eq__(self, value: object, /) -> bool:
#             return value == self.data
#
#         @property
#         def terminal(self) -> bool:
#             return self.next == []
#
#         @property
#         def hasexit(self) -> bool:
#             return self.result is not None
#
#     def __init__(self) -> None:
#         self.base: dict[str, Trie.TrieNode | Trie.TrieRef | Trie.TrieLoop] = {}
#
#     def match(
#         self,
#     ) -> Fn | bool:
#         pass
#
#
# S = TypeVar("S")
#
#
# @dataclass
# class Sequence(Generic[S]):
#     seq: list[S | str | Sequence[S]]
#
#
# class OR(Sequence[S]):
#     pass
#
#
# class Group(Sequence[S]):
#     count: tuple[int, int] = (1, 1)
#
#
# class NamedSequence(Sequence[S]):
#     name: str
#
#
# vardecl = Sequence([BaseType, Ref])
# vardeclinit = Sequence(
#     [
#         "vardecl",
#         ASSIGN,
#     ]
# )
#
#
# class SequenceSet(Generic[S]):
#     def match(self, ts: list[Token[S]]) -> None:
#         pass
