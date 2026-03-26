from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(init=False)
class LexLoc:
    line: int
    span: tuple[int, int]
    length: int

    def __init__(self, line: int, span: tuple[int, int], src: RichFile) -> None:
        self.line = line
        self.span = span
        self.length = span[1] - span[0]
        self.src = src

    def show(self, headline: str | None = None, **kwargs):
        return self.src._showLocation((self.line, self.span), headline, **kwargs)

    def __add__(self, value: LexLoc) -> LexLoc:
        if self.line != value.line:
            raise TypeError("Lines do not match silly!")
        return LexLoc(
            self.line,
            (min(self.span[0], value.span[0]), max(self.span[1], value.span[1])),
            self.src,
        )

    @classmethod
    def fromstartlen(cls, line: int, start: int, length: int, src: RichFile):
        return cls(line, (start, start + length), src)


class RichFile:
    def __init__(self, filepath: str) -> None:
        self.path = Path(filepath)
        self.content: str = ""
        with self.__access() as f:
            self.content = f.read()

        self.content = self._preprocess(self.content)

    def __access(self, **kwargs):
        return open(self.path, **kwargs)

    def _preprocess(self, text: str) -> str:
        # TODO: Make real
        return text

    def read(self) -> str:
        return self.content

    def readlines(self) -> list[str]:
        lines = [x + " " for x in self.content.split("\n")]
        return lines

    def _showLocation(
        self,
        loc: tuple[int, tuple[int, int]],
        highlight: str | None = None,
        surround: int = 1,
        arrow_len: int = 5,
    ) -> str:
        context: list[str] = []
        line = loc[0]
        span = loc[1]
        length = span[1] - span[0]

        def create_highlight(hl: str):
            char_lim = 20
            total_start = span[0] + length + arrow_len
            lines: list[str] = []
            message = hl.split(" ")
            if len(hl) + total_start > char_lim:
                linesneeded = len(hl) // char_lim + 1
                for i in range(linesneeded):
                    thisln = "||"
                    preamble = ""
                    if i == 0:
                        preamble = " " * span[0] + "^" * length + "-" * arrow_len
                    else:
                        preamble = " " * total_start
                    for i, m in enumerate(message, 1):
                        thisln += " " + m
                        if len(thisln) > char_lim:
                            message = message[i:]
                            break
                    string = preamble + thisln + "\n"
                    lines.append(string)
            else:
                string = " " * span[0] + "^" * length + "-" * arrow_len + hl + "\n"
                lines.append(string)
            return lines

        highlight_insert = surround + 1 if surround < line else line
        with self.__access() as f:
            context = [
                x
                for i, x in enumerate(f.readlines(), 1)
                if line - surround <= i and line + surround >= i
            ]
        if highlight is not None:
            string = create_highlight(highlight)
            context = context[:highlight_insert] + string + context[highlight_insert:]

        return "".join(context)
