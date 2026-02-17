from __future__ import annotations

from helpers.errors import (
    CompilerContext,
    CompilerErrInfo,
    TokenizerError,
)
from helpers.files import LexLoc, RichFile
from lang_types import KEYWORDS, MS, TYPES, VARS, EOFToken, RealToken, VarToken


class CharStream:
    def __init__(self, file: RichFile) -> None:
        self.base: list[str] = file.readlines()
        self.lineIndex: int = 0
        self.curPos: int = 0
        self._eof = False
        self.file = file

    @property
    def eof(self) -> bool:
        return self._eof

    def _handleAccess(self, destructive: bool) -> str:
        if self.eof:
            return ""
        ret: str = self.base[self.lineIndex][self.curPos]
        if destructive:
            self._safeAdvance()
        return ret

    def advance(self) -> bool:
        self._safeAdvance()
        return not self.eof

    def _safeAdvance(self):
        if len(self.base[self.lineIndex]) <= self.curPos + 1:
            if self._checkLineAdvance():
                self.lineIndex += 1
                self.curPos = 0
            else:
                self._eof = True
        else:
            self.curPos += 1

    def _checkLineAdvance(self) -> bool:
        if self.lineIndex + 1 < len(self.base):
            return True
        return False

    @property
    def curCoords(self):
        return self.lineIndex + 1, self.curPos - 1

    def read(self) -> str:
        return self._handleAccess(True)

    def peek(self) -> str:
        return self._handleAccess(False)


ORDER = KEYWORDS.union(TYPES)


class Tokenizer:
    def __init__(self, s: CharStream) -> None:
        self.s: CharStream = s

    def tokenize(self) -> list[RealToken]:
        stream: list[RealToken] = []
        with CompilerContext():
            while not self.s.eof:
                c = self.s.read()
                p: str = self.s.peek()
                if c == "" or c == " " or c.isspace():
                    continue
                tok: RealToken | None = None
                state = [
                    x.tokenMatch(c, p)
                    for x in ORDER
                    if x.tokenMatch(c, p)[0] != MS.FAIL
                ]
                while state != []:
                    isFinal = [x for x in state if x[0] == MS.PASSSTOP]
                    if isFinal != []:
                        loc = self.s.curCoords
                        tok = isFinal[0][1](
                            c,
                            LexLoc(loc[0], (loc[1], loc[1] + len(c)), self.s.file),
                        )
                        break
                    else:
                        c += self.s.read()
                        p = self.s.peek()
                        state = [
                            x.tokenMatch(c, p)
                            for x in ORDER
                            if x.tokenMatch(c, p)[0] != MS.FAIL
                        ]

                if tok is None:
                    if VARS(c, p):
                        loc = self.s.curCoords
                        tok = VarToken(
                            c,
                            LexLoc(loc[0], (loc[1], loc[1] + len(c)), self.s.file),
                        )
                        stream.append(tok)
                    else:
                        lc = self.s.curCoords
                        p = "" if p == " " else p
                        raise TokenizerError(
                            "Tokenizing Error",
                            CompilerErrInfo(
                                f"{c + p if p != '' or ' ' else ''} is not a recognized token",
                                LexLoc.fromstartlen(
                                    lc[0], lc[1], len(c + p), self.s.file
                                ),
                            ),
                        )
                else:
                    stream.append(tok)
        stream.append(EOFToken("", LexLoc(0, (0, 0), self.s.file)))
        return stream
