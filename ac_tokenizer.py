from __future__ import annotations

from helpers.errors import CompilerContext
from helpers.files import RichFile
from lang_types import BaseType, LTypes, Meta, Op
from meta_language import Ref, Token, TokenSet


def ac_tokenize(file: RichFile) -> list[Token[LTypes | Ref]]:
    ret: list[Token[LTypes | Ref]] = []
    tz = TokenSet((Op, Meta, BaseType), "all")
    with CompilerContext():
        ret = tz.tokenize(file)
    return ret
