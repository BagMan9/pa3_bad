from dataclasses import dataclass
from enum import Enum, auto
from typing import Any, Callable, Generic, TypeVar, cast

from intermediate import (
    Base_GIR_Types,
    Closure,
    GIRValueType,
    Instruction,
    Meta_GIR_Types,
    Statement,
    Value,
    branch,
    cmp_eqi,
    cmp_gei,
    cmp_gti,
    cmp_lei,
    cmp_lti,
    cmp_neqi,
    getfloat,
    getint,
    intadd,
    intdiv,
    intexp,
    intmul,
    intprint,
    intsub,
    load,
    store,
)

EXTENDED_MODE: bool = False


class BackendTypes(Enum):
    int = auto()
    float = auto()
    string = auto()
    reg = auto()
    any = auto()

    def __eq__(self, value: object, /) -> bool:
        if isinstance(value, BackendTypes):
            if self.name == "any" or value.name == "any":
                return True
        return super().__eq__(value)


@dataclass
class Register:
    name: str


@dataclass
class Label:
    name: str


type BackendMeta = Register | Label

BT = TypeVar("BT")


@dataclass
class Binary(Generic[BT]):
    data: str | Callable[[Any], str]
    need: BT | None = None

    @property
    def complete(self) -> bool:
        return isinstance(self.data, str)

    def apply(self, res: Any):
        self.data = self.data(res)


STATIC_INS: dict[type[Instruction], Binary[None]] = {
    intprint: Binary("p"),
    intadd: Binary("+"),
    intsub: Binary("-"),
    intdiv: Binary("/"),
    intmul: Binary("*"),
    intexp: Binary("^"),
    cmp_eqi: Binary("G"),
    cmp_gei: Binary("}"),
    cmp_gti: Binary(")"),
    cmp_lei: Binary("{"),
    cmp_lti: Binary("("),
    cmp_neqi: Binary("G N"),
    getint: Binary("?"),
    getfloat: Binary("?"),
}
DYN_INS: dict[type[Instruction], tuple[Binary, type[BackendMeta]]] = {
    load: (Binary(lambda x: f"l{x}"), Register),
    store: (Binary(lambda x: f"s{x}"), Register),
    branch: (Binary(lambda x: f"1 ={x}"), Label),
}


class Registers:
    def __init__(self, extended: bool) -> None:
        self.extended = extended
        self._availableregisters = list("abcdefghijklmnopqrstuvwxyz")
        self._registry: dict[str, str] = {}

    def mmap(self, id: str) -> str:
        if self._registry.get(id) is not None:
            return self._registry[id]
        else:
            return self._newmapping(id)

    def _newmapping(self, id: str) -> str:
        self._registry[id] = self._availableregisters.pop()
        return self._registry[id]

    def free(self, id: str):
        self._availableregisters.append(self.mmap(id))
        _ = self._registry.pop(id)


def generate_code(close_set: dict[str, Closure]) -> str:

    safe_to_skip: set[str] = set()
    reused_references: set[str] = set()
    code: list[Binary | str] = []
    if close_set.get("__main") is None:
        raise TypeError("Closure set does not have entry location!")
    main = close_set["__main"]
    registers = {x: y for x, y in main.declarations}

    def resolve_statement(
        ref: str,
        s: Statement | Value | Closure,
        statement_dict: dict[str, Statement | Value | Closure],
    ) -> list[Binary | str]:
        ret_code: list[Binary | str] = []
        temp_type_holder: Base_GIR_Types | Meta_GIR_Types | None = None
        ptr_ref = None
        if ref in reused_references:
            ld_temp, ld_meta = (DYN_INS)[load]
            st_temp, st_meta = (DYN_INS)[store]
            # ld = Binary(ld_temp.data, ld_meta(ref))
            st = Binary(st_temp.data, st_meta(ref))
            # ret_code.append(ld)
            ret_code.append(st)
        if isinstance(s, Statement):
            res = (STATIC_INS | DYN_INS)[s.ins]
            if isinstance(res, Binary):
                ret_code.append(res)
            else:
                bin_temp, b_meta = res
                ret_code.append(Binary(bin_temp.data))
                ptr_ref = len(ret_code) - 1
            for arg in reversed(s.args):
                if arg.type == Meta_GIR_Types.TYPE:
                    temp_type_holder = (
                        Base_GIR_Types[arg.value]
                        if arg.value in Base_GIR_Types.__dict__
                        else Meta_GIR_Types[arg.value]
                    )
                    continue
                if arg.type == Meta_GIR_Types.FILL:
                    temp_type_holder = cast(
                        Base_GIR_Types | Meta_GIR_Types, temp_type_holder
                    )
                    arg.type = temp_type_holder
                if arg.vtype == GIRValueType.LIT:
                    ret_code.append(Binary(arg.value))
                else:
                    if (
                        arg.type == Base_GIR_Types.PTR
                        or arg.type == Meta_GIR_Types.LABEL
                    ):
                        assert ptr_ref is not None
                        ret_code[ptr_ref].need = b_meta(arg.value)  # pyright: ignore[reportAttributeAccessIssue, reportIndexIssue]
                        continue
                    if arg.value in reused_references:
                        vs_temp, vs_meta = DYN_INS[load]
                        vbin = Binary(vs_temp.data, vs_meta(arg.value))
                        ret_code.append(vbin)
                        continue
                    sub_s = statement_dict[arg.value]
                    ret_code.extend(resolve_statement(arg.value, sub_s, statement_dict))
        elif isinstance(s, Value):
            if s.vtype == GIRValueType.LIT:
                ret_code.append(Binary(s.value))
            else:
                if s.value in reused_references:
                    vs_temp, vs_meta = DYN_INS[load]
                    vbin = Binary(vs_temp.data, vs_meta(s.value))
                    ret_code.append(vbin)
                else:
                    sub_s = statement_dict[s.value]
                    ret_code.extend(resolve_statement(s.value, sub_s, statement_dict))
        else:
            ret_code.append(ref)
            for sub_ref, sub_s in reversed(s.statements.items()):
                if sub_ref not in safe_to_skip:
                    ret_code.extend(resolve_statement(sub_ref, sub_s, s.full_dict))
            ret_code.append(ref)
        safe_to_skip.add(ref)
        return ret_code

    def reuse_analysis(cl: Closure, init_seen: set[str] | None = None) -> set[str]:
        seen: set[str] = init_seen if init_seen is not None else set()
        ret_set: set[str] = set()
        for _, s in cl.statements.items():
            if isinstance(s, Statement):
                for a in s.args:
                    if (
                        a.type != Base_GIR_Types.PTR
                        and not isinstance(a.type, Meta_GIR_Types)
                        and a.vtype == GIRValueType.REF
                    ):
                        if a.value in seen:
                            ret_set.add(a.value)
                        seen.add(a.value)
            elif isinstance(s, Value):
                if (
                    s.type != Base_GIR_Types.PTR
                    and not isinstance(s.type, Meta_GIR_Types)
                    and s.vtype == GIRValueType.REF
                ):
                    if s.value in seen:
                        ret_set.add(s.value)
                    seen.add(s.value)
            elif isinstance(s, Closure):
                ret_set |= reuse_analysis(s, seen)
        return ret_set

    reused_references = reuse_analysis(main)
    for ref, s in reversed(main.statements.items()):
        if ref not in safe_to_skip or ref in reused_references:
            code.extend(resolve_statement(ref, s, main.statements))

    # Code double pass? Resolve lifetimes then render
    hitlist: dict[str, int] = {}
    for i, bin in enumerate(code, 1):  # Neg later
        if isinstance(bin, str) and bin not in hitlist.keys():
            hitlist[bin] = len(code) - i
        elif isinstance(bin, Binary):
            bin = cast(Binary[BackendMeta], bin)
            if bin.need is not None and bin.need.name not in hitlist.keys():
                hitlist[bin.need.name] = len(code) - i
    hitlist_match: dict[int, str] = {y: x for x, y in hitlist.items()}
    label_insertion: dict[str, tuple[int, str]] = {}
    pre_result: list[str] = []
    og: list[str] = []
    sub_closures: dict[str, list[str]] = {}
    regs = Registers(False)
    for i, bin in enumerate(reversed(code)):
        if isinstance(bin, Binary):
            if bin.need is None:
                pre_result.append(bin.data)  # pyright: ignore[reportArgumentType]
            else:
                bin.apply(regs.mmap(bin.need.name))
                pre_result.append(bin.data)
        elif isinstance(bin, str):
            if sub_closures.get(bin) is None:
                sub_closures[bin] = []
                label_insertion[bin] = len(pre_result) - 1, regs.mmap(bin)
                og = pre_result
                pre_result = sub_closures[bin]
            else:
                pre_result = og
        if hitlist_match.get(i) is not None:
            regs.free(hitlist_match[i])
    for i, (lbl, s) in enumerate(sub_closures.items()):
        pre_result.insert(
            label_insertion[lbl][0] + i,
            "[" + " ".join(s) + "]" + f" s{label_insertion[lbl][1]}",
        )

    return " ".join(pre_result)
