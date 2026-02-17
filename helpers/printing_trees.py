from __future__ import annotations

from math import ceil, copysign, floor
from statistics import mean

# SubBlockString =


# Assumes center justification
class BlockString:
    def __init__(self, rows: int, cols: int) -> None:
        self.data: list[list[str]] = []
        self.rows: int = 0
        self.cols: int = 0
        self._refs: dict[int, tuple[int, int]] = {}
        self.resetSize(rows, cols)

    def __setitem__(self, key: tuple[int, int], value: list[str] | str):
        if key[0] > self.rows or key[1] > self.cols:
            raise IndexError("Index out of range!")
        if isinstance(value, str):
            value = list(value)
        if len(value) > 1:  # Positive get justified to left, negative to right
            if len(value) > self.cols:
                raise IndexError("String to large!")
            for i in range(len(value)):
                adj_idx = int(copysign(i + abs(key[1]), key[-1]))
                self.data[key[0]][adj_idx] = value[adj_idx]
        else:
            self.data[key[0]][key[1]] = value[0]

    # Default center justification, opens up below
    def expand(
        self,
        addrowsabove: int = 0,
        addrowsbelow: int = 0,
        addcolsl: int = 0,
        addcolsr: int = 0,
    ):
        sidingl = addcolsl
        sidingr = addcolsr
        if addcolsl + addcolsr > 0:
            for i, line in enumerate(self.data):
                self.data[i] = list(" " * sidingl) + line + list(" " * sidingr)
            self.cols += addcolsl + addcolsr
        if addrowsabove + addrowsbelow > 0:
            for i in range(addrowsabove):
                self.data.insert(0, list(" " * self.cols))
            for i in range(addrowsbelow):
                self.data.append(list(" " * self.cols))
            self.rows += addrowsbelow

        for k, v in self._refs.items():
            updated = v[0] + addrowsabove, v[1] + addcolsl
            self._refs[k] = updated

    def setRef(self, coord: tuple[int, int]) -> int:
        newkey = len(self._refs)
        row, col = coord
        if coord[0] < 0:
            row = self.rows + coord[0]
        if coord[1] < 0:
            col = self.cols + coord[1]
        self._refs[newkey] = row, col
        return newkey

    def getRef(self, key: int) -> tuple[int, int]:
        coords = self._refs.get(key)
        if coords is None:
            raise RuntimeError("Invalid Reference!")
        return coords

    def _setList(self, data: list[list[str]]):
        rows, cols = len(data), len(data[0])
        for i in data:
            assert len(i) == cols
        self.data = data
        self.resetSize(rows, cols)

    def resetSize(self, rows: int, cols: int):
        self.data.extend([[" " for _ in range(cols)] for _ in range(rows)])
        self.rows = rows
        self.cols = cols

    def __str__(self) -> str:
        output = ""
        for line in self.data:
            output += "".join(line) + "\n"
        return output

    def __add__(self, other: BlockString) -> BlockString:
        new: list[list[str]] = []
        for i, line in enumerate(self.data):
            new.append(line + other.data[i])
        ret = BlockString(1, 1)
        ret._setList(new)
        return ret

    def merge(
        self,
        other: BlockString,
        src_match: tuple[int, int],
        other_match: tuple[int, int],
    ):
        self_row, self_col = src_match
        other_row, other_col = other_match
        nil_row, nil_col = self_row - other_row, self_col - other_col
        add_u, add_d, add_l, add_r = (
            abs(min(0, nil_row)),
            max(0, nil_row + other.rows - self.rows),
            abs(min(0, nil_col)),
            max(0, nil_col + other.cols - self.cols),
        )
        self.expand(add_u, add_d, add_l, add_r)
        nil_row = nil_row if nil_row > 0 else 0
        nil_col = nil_col if nil_col > 0 else 0
        for r, line in enumerate(other.data):
            for c, s in enumerate(line):
                if (
                    self.data[r + nil_row][c + nil_col] != " "
                    and other.data[r][c] == " "
                ):
                    continue
                self.data[r + nil_row][c + nil_col] = other.data[r][c]


def drawvector(block: BlockString, p1: tuple[int, int], p2: tuple[int, int]):
    inv_slope = (p1[1] - p2[1]) / (p1[0] - p2[0])
    inter = -(p1[0] * inv_slope - p1[1])

    def getCol(x: int) -> int:
        return ceil(x * inv_slope + inter)

    lower = p1 if p1[0] < p2[0] else p2
    higher = p2 if lower == p1 else p1
    for i in range(lower[0] + 1, higher[0]):
        idx = getCol(i)
        block[i, idx] = "."


HSEP = 2
VSEP = 5


class NodeString:
    def __init__(self, src: str, children: list[str | NodeString]) -> None:
        self.src = src
        self.children = children

    def __getMaxChildren(self, level: int = 0) -> dict[int, int]:
        mychildren = len(self.children)
        if mychildren == 0:
            return {level: 0}
        highest_levels = [
            x.__getMaxChildren(level + 1)
            for x in self.children
            if isinstance(x, NodeString)
        ]
        dit: dict[int, int] = {level: mychildren}
        for subd in highest_levels:
            for k, v in subd.items():
                if dit.get(k) is not None:
                    dit[k] += v
                else:
                    dit[k] = v

        return dit

    def __render(
        self,
        level: int = 0,
        basehsep: int = -1,
        noSelf: bool = False,
        l_dict: dict[int, int] = {},
    ) -> BlockString | None:
        d = self.__getMaxChildren() if l_dict == {} else l_dict
        if len(self.children) == 0:
            return None
        if basehsep == -1:
            m_level = d[max(d, key=d.get)]  # pyright: ignore[reportCallIssue, reportArgumentType]
            basehsep = HSEP * m_level

        thishsep = ceil(basehsep / d[level])
        thishsep = thishsep if thishsep % 2 == 0 else thishsep + 1
        thisvsep = VSEP if not noSelf else VSEP - 1
        thiscols = (
            1
            if len(self.children) == 1
            else thishsep * ((len(self.children) // 2) + (len(self.children) % 2))
            + len(self.children)
            + ((len(self.children) + 1) % 2)
        )
        this = BlockString(
            thisvsep,
            thiscols,
        )

        if not noSelf:
            this[0, thiscols // 2] = self.src

        refs: list[int] = []
        for i, c in enumerate(self.children):
            specialcaseingihatethisimsodumbe = (
                1
                if len(self.children) % 2 == 0 and i / len(self.children) >= 0.5
                else 0
            )
            coord = -1, i * thishsep + i + specialcaseingihatethisimsodumbe
            this[coord] = c if isinstance(c, str) else c.src
            ref = this.setRef(coord)
            refs.append(ref)
            t_coord = this.rows - 1, coord[1]
            # drawvector(this, (0, thiscols // 2), t_coord)

        if all([isinstance(s, str) for s in self.children]):
            return None
        child_strs = [
            s.__render(level + 1, basehsep, True, d)
            if isinstance(s, NodeString)
            else None
            for s in self.children
        ]
        for i, r, s in zip(range(len(self.children)), refs, child_strs):
            if s is not None:
                specialcaseingihatethisimsodumbe = (
                    1
                    if len(self.children) % 2 == 0 and i / len(self.children) >= 0.5
                    else 0
                )
                center = s.cols // 2
                for row in s.data:
                    if not all(x == " " for x in row):
                        idxs = [row.index(x) for x in row if x != " "]
                        center = floor(mean(idxs))
                        break
                srccoord = this.getRef(r)
                srccoord = srccoord[0] + 1, srccoord[1]
                this.merge(
                    s,
                    srccoord,
                    (0, center),
                )

        return this

    def __str__(self) -> str:
        return self.__render().__str__()


if __name__ == "__main__":
    test = BlockString(3, 3)
    test[0, 0] = "t"
    test[1, 1] = "t"
    test[-1, -1] = "t"
    print(test)
