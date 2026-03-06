# Statement Format: !<var> '=' <instruction> {args seperated by commas}

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum, auto
from typing import Any


class Base_GIR_Types(Enum):
    SINT32 = r"\d+"
    F32 = r"\d+\.\d+"
    VOID = r"NONEV"
    CHAR = r"NONEC"
    ANY = r"NONEA"
    BOOL = r"NONEB"
    PTR = r"NONEP"


class Meta_GIR_Types(Enum):
    LABEL = auto()
    SYMBOL = auto()
    FILL = auto()
    TYPE = auto()


class GIRValueType(Enum):
    LIT = auto()
    REF = auto()


@dataclass
class TypeDef:
    out_t: Base_GIR_Types | Meta_GIR_Types
    in_t: tuple[Base_GIR_Types | Meta_GIR_Types, ...] | None = None

    def __repr__(self) -> str:
        return (
            f"({', '.join([x.name for x in self.in_t])}) -> "
            if self.in_t is not None
            else ""
        ) + f"{self.out_t.name}"


class RefStore:
    def __init__(self, parent: None | RefStore = None) -> None:
        self._refs: dict[str, Base_GIR_Types]
        self._parent = parent
        self._internalgen = 0

    def create_ref(self, tp: Base_GIR_Types) -> str:
        while self._refs.get(str(self._internalgen)) is not None:
            self._internalgen += 1
        ref = str(self._internalgen)
        self._refs[ref] = tp
        return ref

    def exists(self, ref: str) -> bool:
        return self.get(ref) is not None

    def get(self, ref: str) -> Base_GIR_Types | None:
        me = self._refs.get(ref)
        if me is None and self._parent is not None:
            me = self._parent.get(ref)
        return self._refs.get(ref)


@dataclass
class CMeta:
    name: str
    typedef: TypeDef | None

    @property
    def label(self) -> bool:
        return self.typedef is None


class Instruction(ABC):
    req_attr: tuple = ("text", "typedef")
    argcount = -1
    text = "NOSEE"
    req_methods = []
    typedef = TypeDef(Base_GIR_Types.VOID, tuple([Base_GIR_Types.VOID]))

    allMethods: dict[str, list] = {}

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        for method in cls.req_methods:
            if method not in cls.__dict__:
                raise TypeError(
                    f"{cls.__name__} must implement @staticmethod {method}()"
                )
        for attr in cls.req_attr:
            if attr not in cls.__dict__:
                raise TypeError(f"{cls.__name__} must define {attr}")
        cls.argcount = len(cls.typedef.in_t) if cls.typedef.in_t is not None else 0


@dataclass
class Value:
    value: str
    type: Base_GIR_Types | Meta_GIR_Types
    vtype: GIRValueType

    def __repr__(self) -> str:
        return ("!" if self.vtype == GIRValueType.REF else "") + self.value


class Statement:
    def __init__(self, ins: type[Instruction], arguments: tuple[Value, ...]) -> None:
        self.ins = ins
        if len(arguments) != self.ins.argcount:
            raise Exception(
                f"Number of arguments do not match provided instruction:\n{ins.__class__.__name__} argcount: {ins.argcount}\nProvided argument count: {len(arguments)}"
            )
        # assert self.ins.typedef.in_t is not None
        # for i, t in enumerate(arguments):
        #     if (
        #         t.type != self.ins.typedef.in_t[i]
        #         and self.ins.typedef.in_t[i] != Meta_GIR_Types.FILL
        #     ):
        #         raise Exception("Type Mismatch!")
        self.args = arguments

    def __repr__(self) -> str:
        return (
            self.ins.text
            + " "
            + ", ".join([f"{x}" for x in self.args])
            + f" {self.ins.typedef}"
        )


class Closure(ABC):
    def __init__(self, type: CMeta, parent: None | Closure = None) -> None:
        self.meta = type
        self.parent = parent
        self._counter = 0
        self.statements: dict[str, Statement | Closure | Value] = dict()
        self.touched: set[str] = set()
        self.declarations: set[tuple[str, Base_GIR_Types | Meta_GIR_Types]] = set()

    def getref(self, refname: str) -> None | TypeDef:
        for k, s in self.full_dict.items():
            if k == refname:
                return (
                    s.ins.typedef
                    if isinstance(s, Statement)
                    else s.meta.typedef
                    if isinstance(s, Closure)
                    else TypeDef(s.type)
                )  # BAD BAD
        return None

    def add(self, obj: Statement | Closure | Value):
        if not isinstance(obj, Closure):
            key_name = str(self.atomicCounter)
            self.statements[key_name] = obj
            return key_name
        else:
            if not obj.meta.label:
                raise NotImplementedError(
                    "Cannot have functions in non-top level for now"
                )
            self.statements[obj.meta.name] = obj
            return obj.meta.name

    def __str__(self) -> str:
        builder = ""
        for name, tp in self.declarations:
            builder += f"!{name} = create {tp.name}\n"
        for k, v in self.statements.items():
            if isinstance(v, Closure):
                builder += "\n" + f"!{k}:\n" + v.__str__() + "\n"
            else:
                builder += f"!{k} = {v}\n"
        return builder

    @property
    def atomicCounter(self) -> int:
        if self.parent is not None:
            return self.parent.atomicCounter
        self._counter += 1
        return self._counter

    @property
    def full_dict(self) -> dict[str, Statement | Closure | Value]:
        if self.parent is not None:
            return self.parent.full_dict | self.statements
        return self.statements

    @abstractmethod
    def consume(self, *args: *tuple[Any, ...]) -> None:
        pass


class intadd(Instruction):
    text = "iadd"
    typedef = TypeDef(
        Base_GIR_Types.SINT32, (Base_GIR_Types.SINT32, Base_GIR_Types.SINT32)
    )


class intsub(Instruction):
    typedef = TypeDef(
        Base_GIR_Types.SINT32, (Base_GIR_Types.SINT32, Base_GIR_Types.SINT32)
    )
    text = "isub"


class intmul(Instruction):
    text = "imul"
    typedef = TypeDef(
        Base_GIR_Types.SINT32, (Base_GIR_Types.SINT32, Base_GIR_Types.SINT32)
    )


class intdiv(Instruction):
    text = "idiv"
    typedef = TypeDef(
        Base_GIR_Types.SINT32, (Base_GIR_Types.SINT32, Base_GIR_Types.SINT32)
    )


class create(Instruction):
    text = "create"
    typedef = TypeDef(Base_GIR_Types.PTR, tuple([Meta_GIR_Types.TYPE]))


class load(Instruction):
    text = "load"
    typedef = TypeDef(Meta_GIR_Types.FILL, (Meta_GIR_Types.TYPE, Base_GIR_Types.PTR))


class store(Instruction):
    text = "store"
    typedef = TypeDef(
        Base_GIR_Types.VOID,
        (Meta_GIR_Types.TYPE, Meta_GIR_Types.FILL, Base_GIR_Types.PTR),
    )


class call(Instruction):
    text = "call"
    typedef = TypeDef(Meta_GIR_Types.FILL, (tuple([Meta_GIR_Types.SYMBOL])))


class branch(Instruction):
    text = "b"
    typedef = TypeDef(Meta_GIR_Types.FILL, (Base_GIR_Types.BOOL, Meta_GIR_Types.LABEL))


class jump(Instruction):
    text = "j"
    typedef = TypeDef(Meta_GIR_Types.FILL, tuple([Meta_GIR_Types.LABEL]))


class cmp_eqi(Instruction):
    text = "cmp_eqi"
    typedef = TypeDef(
        Base_GIR_Types.BOOL, (Base_GIR_Types.SINT32, Base_GIR_Types.SINT32)
    )


class cmp_neqi(Instruction):
    text = "cmp_neqi"
    typedef = TypeDef(
        Base_GIR_Types.BOOL, (Base_GIR_Types.SINT32, Base_GIR_Types.SINT32)
    )


class cmp_gti(Instruction):
    text = "cmp_gti"
    typedef = TypeDef(
        Base_GIR_Types.BOOL, (Base_GIR_Types.SINT32, Base_GIR_Types.SINT32)
    )


class cmp_gei(Instruction):
    text = "cmp_gei"
    typedef = TypeDef(
        Base_GIR_Types.BOOL, (Base_GIR_Types.SINT32, Base_GIR_Types.SINT32)
    )


class cmp_lti(Instruction):
    text = "cmp_lti"
    typedef = TypeDef(
        Base_GIR_Types.BOOL, (Base_GIR_Types.SINT32, Base_GIR_Types.SINT32)
    )


class cmp_lei(Instruction):
    text = "cmp_lei"
    typedef = TypeDef(
        Base_GIR_Types.BOOL, (Base_GIR_Types.SINT32, Base_GIR_Types.SINT32)
    )


class cmp_eqb(Instruction):
    text = "cmp_eqi"
    typedef = TypeDef(
        Base_GIR_Types.BOOL, (Base_GIR_Types.SINT32, Base_GIR_Types.SINT32)
    )


class cmp_neqb(Instruction):
    text = "cmp_neqi"
    typedef = TypeDef(
        Base_GIR_Types.BOOL, (Base_GIR_Types.SINT32, Base_GIR_Types.SINT32)
    )


class cmp_not(Instruction):
    text = "cmp_not"
    typedef = TypeDef(Base_GIR_Types.BOOL, tuple([Base_GIR_Types.BOOL]))


class intexp(Instruction):
    text = "iexp"
    typedef = TypeDef(
        Base_GIR_Types.SINT32, (Base_GIR_Types.SINT32, Base_GIR_Types.SINT32)
    )


class getint(Instruction):
    text = "geti"
    typedef = TypeDef(Base_GIR_Types.SINT32, tuple())


class getfloat(Instruction):
    text = "getf"
    typedef = TypeDef(Base_GIR_Types.F32, tuple())


# class getint(Instruction):
#     text = "geti"
#     typedef = TypeDef(Base_GIR_Types.SINT32, tuple())
# WARN: TEMPORARY
class intprint(Instruction):
    text = "ip"
    typedef = TypeDef(Base_GIR_Types.VOID, tuple([Base_GIR_Types.SINT32]))
