from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum, auto
from typing import Iterable

from intermediate import (
    Base_GIR_Types,
    Instruction,
    cmp_eqb,
    cmp_eqi,
    cmp_gei,
    cmp_gti,
    cmp_lei,
    cmp_lti,
    cmp_neqb,
    cmp_neqi,
    cmp_not,
    getfloat,
    getint,
    intadd,
    intdiv,
    intexp,
    intmul,
    intprint,
    intsub,
)


class ComponentType(Enum):
    ID = auto()
    XNARY = auto()
    UNARY = auto()
    BINARY = auto()


class ValueType(Enum):
    LITERAL = auto()
    REFERENCE = auto()


class BaseType(ABC):
    req_attr = ("literal", "symbol", "ir_type")
    literal = ""
    symbol = ""
    ir_type = Base_GIR_Types.VOID

    all: dict[str, type[BaseType]] = {}
    token_meta = set(["literal"])

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        # for method in cls.required_methods:
        #     if method not in cls.__dict__:
        #         raise TypeError(
        #             f"{cls.__name__} must implement @staticmethod {method}()"
        #         )
        for attr in cls.req_attr:
            if attr not in cls.__dict__:
                raise TypeError(f"{cls.__name__} must define {attr}")

        if BaseType.all.get(cls.symbol) is not None:
            raise TypeError(f"{cls.__name__} does not have unique decl")

        BaseType.all[cls.symbol] = cls


@dataclass(frozen=True)
class TypeDef:
    input: None | tuple[type[BaseType], ...]
    output: type[BaseType]

    def __hash__(self) -> int:
        iputstr = (
            "".join([x.__name__ for x in self.input])
            if self.input is not None
            else "NONE"
        )
        oputstr = self.output.__name__
        return hash(iputstr + oputstr)

    def __repr__(self) -> str:
        if self.thunk:
            return f"({', '.join([x.__name__ for x in self.input])}) -> {self.output.__name__}"  # pyright: ignore[reportOptionalIterable]
        return self.output.__name__

    @property
    def thunk(self) -> bool:
        return self.input is not None

    @classmethod
    def simple(cls, tp: type[BaseType]):
        return cls(None, tp)


class TypeList:
    def __init__(self, typeset: Iterable[TypeDef], binarymode: bool = False) -> None:
        self._binarymode = binarymode
        self._inputdata: dict[tuple[type[BaseType], ...] | None, set[TypeDef]] = {}
        self._outputdata: dict[type[BaseType], set[TypeDef]] = {}
        self._alldefs = set(typeset)
        for t in typeset:
            if self._outputdata.get(t.output) is None:
                self._outputdata[t.output] = set([t])
            else:
                self._outputdata[t.output].add(t)
            if self._inputdata.get(t.input) is None:
                self._inputdata[t.input] = set([t])
            else:
                self._inputdata[t.input].add(t)

    def add(self, tdef: TypeDef):
        self._alldefs.add(tdef)
        for t in self._alldefs:
            if self._outputdata.get(t.output) is None:
                self._outputdata[t.output] = set([t])
            else:
                self._outputdata[t.output].add(t)
            if self._inputdata.get(t.input) is None:
                self._inputdata[t.input] = set([t])
            else:
                self._inputdata[t.input].add(t)

    def has(self, tdef: TypeDef) -> bool:
        if tdef in self._alldefs:
            return True
        return False

    def byInput(self, query: None | tuple[type[BaseType], ...]) -> None | set[TypeDef]:
        res = self._inputdata.get(query)
        if res is None and self._binarymode:
            assert isinstance(query, tuple) and len(query) == 2
            redo = (query[1], query[0])
            return self._inputdata.get(redo)
        return res

    def byOutput(self, query: type[BaseType]) -> None | set[TypeDef]:
        return self._outputdata.get(query)


class Meta(ABC):
    req_methods = []
    req_attrs = tuple(["symbol"])
    symbol = ""
    all: dict[str, type[Meta]] = {}

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        for method in cls.req_methods:
            if method not in cls.__dict__:
                raise TypeError(
                    f"{cls.__name__} must implement @staticmethod {method}()"
                )
        for attr in cls.req_attrs:
            if attr not in cls.__dict__:
                raise TypeError(f"{cls.__name__} must define {attr}")
        Meta.all[cls.symbol] = cls


class NoneT(BaseType):
    literal = r"[^\s\w\W\S{}\[\]\d\D]"
    symbol = "n"
    ir_type = Base_GIR_Types.VOID


class Integer(BaseType):
    literal = r"\d+"
    symbol = "i"
    ir_type = Base_GIR_Types.SINT32


class Boolean(BaseType):
    literal = "true|false"
    symbol = "b"
    ir_type = Base_GIR_Types.BOOL


class Float(BaseType):
    literal = r"\d+\.\d+"
    symbol = "f"
    ir_type = Base_GIR_Types.F32


class Op(ABC):
    req_attr: tuple = (
        "symbol",
        "comp_type",
        "num_inputs",
        "type",
    )
    symbol = "NO"
    comp_type = ComponentType.ID
    num_inputs = 0
    type = TypeDef(None, NoneT)
    req_methods = tuple(["gen_ir"])
    associative = "NA"

    allComps: dict[str, list[type[Op]]] = {}
    all: dict[str, type[Op]] = {}
    symbolTypes: dict[str, TypeList] = {}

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

        if Op.allComps.get(cls.symbol) is None:
            Op.allComps[cls.symbol] = [cls]
        else:
            Op.allComps[cls.symbol].append(cls)
        Op.all[cls.__name__] = cls
        if Op.symbolTypes.get(cls.symbol) is None:
            Op.symbolTypes[cls.symbol] = TypeList([cls.type], True)
        else:
            Op.symbolTypes[cls.symbol].add(cls.type)

    # @classmethod
    # def typelist(cls):
    #     return Op.

    @staticmethod
    @abstractmethod
    def gen_ir() -> type[Instruction]:
        pass


class FNDEF(Meta):
    symbol = "fn"


class LPAREN(Meta):
    symbol = "("


class RPAREN(Meta):
    symbol = ")"


class COMMA(Meta):
    symbol = ","


class ASSIGN(Meta):
    symbol = "="


class LBRACKET(Meta):
    symbol = "{"


class RBRACKET(Meta):
    symbol = "}"


class IF(Meta):
    symbol = "if"


class WHILE(Meta):
    symbol = "while"


# TODO: Need rank??
class ADD(Op):
    symbol = "+"
    comp_type = ComponentType.BINARY
    num_inputs = 2
    associative = "L"
    type = TypeDef((Integer, Integer), Integer)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return intadd


class SUB(Op):
    symbol = "-"
    comp_type = ComponentType.BINARY
    num_inputs = 2
    associative = "L"
    type = TypeDef((Integer, Integer), Integer)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return intsub


class MUL(Op):
    symbol = "*"
    comp_type = ComponentType.BINARY
    num_inputs = 2
    associative = "L"
    type = TypeDef((Integer, Integer), Integer)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return intmul


class DIV(Op):
    symbol = "/"
    comp_type = ComponentType.BINARY
    associative = "L"
    num_inputs = 2
    type = TypeDef((Integer, Integer), Integer)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return intdiv


class EXP(Op):
    symbol = "^"
    comp_type = ComponentType.BINARY
    associative = "R"
    num_inputs = 2
    type = TypeDef((Integer, Integer), Integer)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return intexp


class ADDF(Op):
    symbol = "+"
    comp_type = ComponentType.BINARY
    num_inputs = 2
    associative = "L"
    type = TypeDef((Float, Float), Float)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return intadd


class SUBF(Op):
    symbol = "-"
    comp_type = ComponentType.BINARY
    num_inputs = 2
    associative = "L"
    type = TypeDef((Float, Float), Float)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return intsub


class MULF(Op):
    symbol = "*"
    comp_type = ComponentType.BINARY
    num_inputs = 2
    associative = "L"
    type = TypeDef((Float, Float), Float)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return intmul


class DIVF(Op):
    symbol = "/"
    comp_type = ComponentType.BINARY
    associative = "L"
    num_inputs = 2
    type = TypeDef((Float, Float), Float)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return intdiv


class EXPF(Op):
    symbol = "^"
    comp_type = ComponentType.BINARY
    associative = "R"
    num_inputs = 2
    type = TypeDef((Float, Float), Float)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return intexp


class NOT(Op):
    symbol = "!"
    comp_type = ComponentType.UNARY
    associative = "R"
    num_inputs = 1
    type = TypeDef(tuple([Boolean]), Boolean)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return cmp_not


class EQI(Op):
    symbol = "=="
    comp_type = ComponentType.BINARY
    associative = "L"
    num_inputs = 2
    type = TypeDef((Integer, Integer), Boolean)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return cmp_eqi


class NEQI(Op):
    symbol = "!="
    comp_type = ComponentType.BINARY
    associative = "L"
    num_inputs = 2
    type = TypeDef((Integer, Integer), Boolean)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return cmp_neqi


class GTI(Op):
    symbol = ">"
    comp_type = ComponentType.BINARY
    associative = "L"
    num_inputs = 2
    type = TypeDef((Integer, Integer), Boolean)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return cmp_gti


class GEI(Op):
    symbol = ">="
    comp_type = ComponentType.BINARY
    associative = "L"
    num_inputs = 2
    type = TypeDef((Integer, Integer), Boolean)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return cmp_gei


class LTI(Op):
    symbol = "<"
    comp_type = ComponentType.BINARY
    associative = "L"
    num_inputs = 2
    type = TypeDef((Integer, Integer), Boolean)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return cmp_lti


class LEI(Op):
    symbol = "<="
    comp_type = ComponentType.BINARY
    associative = "L"
    num_inputs = 2
    type = TypeDef((Integer, Integer), Boolean)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return cmp_lei


class EQB(Op):
    symbol = "=="
    comp_type = ComponentType.BINARY
    associative = "L"
    num_inputs = 2
    type = TypeDef((Boolean, Boolean), Boolean)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return cmp_eqb


class NEQB(Op):
    symbol = "!="
    comp_type = ComponentType.BINARY
    associative = "L"
    num_inputs = 2
    type = TypeDef((Boolean, Boolean), Boolean)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return cmp_neqb


class PRINT(Op):
    symbol = "p"
    comp_type = ComponentType.UNARY
    associative = "R"
    num_inputs = 1
    type = TypeDef(tuple([Integer]), NoneT)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return intprint


class PRINTF(Op):
    symbol = "p"
    comp_type = ComponentType.UNARY
    associative = "R"
    num_inputs = 1
    type = TypeDef(tuple([Float]), NoneT)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return intprint


class SCANI(Op):
    symbol = "scani"
    comp_type = ComponentType.UNARY
    associative = "R"
    num_inputs = 0
    type = TypeDef(tuple(), Integer)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return getint


class SCANF(Op):
    symbol = "scanf"
    comp_type = ComponentType.UNARY
    associative = "R"
    num_inputs = 0
    type = TypeDef(tuple([Float]), Integer)

    @staticmethod
    def gen_ir() -> type[Instruction]:
        return getfloat


@dataclass(frozen=True)
class OR:
    pos: tuple[Sequence, ...]


class Sequence:
    req_attrs = tuple()
    req_methods = tuple()

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        for method in cls.req_methods:
            if method not in cls.__dict__:
                raise TypeError(
                    f"{cls.__name__} must implement @staticmethod {method}()"
                )
        for attr in cls.req_attrs:
            if attr not in cls.__dict__:
                raise TypeError(f"{cls.__name__} must define {attr}")


LTypes = Op | Meta | BaseType
