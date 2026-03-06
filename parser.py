from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from functools import reduce
from typing import Any, cast, override

from ac_tokenizer import Token
from helpers.errors import CompilerContext, CompilerErrInfo, ParseError
from helpers.files import LexLoc
from intermediate import (
    Base_GIR_Types,
    Closure,
    CMeta,
    GIRValueType,
    Meta_GIR_Types,
    Statement,
    Value,
    branch,
    load,
    store,
)
from lang_types import (
    IF,
    LBRACKET,
    RBRACKET,
    SCANF,
    SCANI,
    BaseType,
    Boolean,
    ComponentType,
    LTypes,
    Meta,
    Op,
    TypeDef,
    TypeList,
    ValueType,
)
from meta_language import Ref


def isLit(t: Token[Any]) -> bool:
    return issubclass(t.kind, BaseType) and not t.value == t.comps[0].symbol


@dataclass
class VarMeta:
    type: TypeDef
    init: bool = False


@dataclass
class ValueNode:
    token: Token[BaseType | Ref]
    value_type: ValueType
    type: TypeDef
    value: str
    complete = True
    comp_type: ComponentType

    def loc(self) -> LexLoc:
        return self.token.loc

    @classmethod
    def fromtoken(cls, token: Token[BaseType | Ref], refstore: Varstore):
        v_tp = ValueType.LITERAL if isLit(token) else ValueType.REFERENCE
        tp = None
        if v_tp == ValueType.LITERAL:
            tp = TypeDef.simple(cast(Token[BaseType], token).kind)
        else:
            val = refstore.get(token.value)
            if val is None:
                raise ParseError(CompilerErrInfo("Undefined Variable", token.loc))
            if not val.init:
                raise ParseError(CompilerErrInfo("Uninitialized Variable", token.loc))
            tp = val.type
        if tp is None:
            raise NotImplementedError
        c_tp = ComponentType.ID if tp.thunk == False else ComponentType.XNARY
        return cls(token, v_tp, tp, token.value, c_tp)

    def __repr__(self) -> str:
        return (
            "Kind:"
            + str(self.value_type)
            + " Type:"
            + str(self.type)
            + " Value:"
            + str(self.value)
        )


@dataclass(init=False)
class TreeNode:
    operation: type[Op]
    token: Token[Op]
    complete: bool
    children: list[TreeNode | ValueNode]
    type: TypeDef

    class IngestState(Enum):
        SUCCESS = auto()
        FORKED = auto()
        FAILED = auto()

    def __init__(self, token: Token[Op]) -> None:
        self.children = []
        self.complete = False
        self.token = token
        self._options: TypeList
        lang_part = token.comps
        self._options = TypeList([x.type for x in lang_part])
        if len(lang_part) == 1:
            self.operation = lang_part[0]
            self.type = self.operation.type
        else:
            self.operation = lang_part[0]
            self.type = self.operation.type

    def loc(self) -> LexLoc:
        return reduce(
            lambda x, y: x + y,
            [self.token.loc] + [x.loc() for x in self.children],
            self.token.loc,
        )

    def try_fork(self) -> TreeNode.IngestState:
        if not self.fork:
            return TreeNode.IngestState.FAILED
        new_operation = [
            x for x in self.token.comps if x.comp_type != self.operation.comp_type
        ][0]
        self.operation = new_operation
        self.type = self.operation.type
        return TreeNode.IngestState.FORKED

    @property
    def fork(self) -> bool:
        if len(self.token.comps) == 1:
            return False
        elif len(self.token.comps) == 2:
            return self.token.comps[0].comp_type != self.token.comps[1].comp_type
        return not all(
            [x.comp_type == self.token.comps[0].comp_type for x in self.token.comps[1:]]
        )

    def _typededuce(self) -> bool:
        # Children guarunteed to have types set at this point

        # This *should* work but is very weird right now, need to get better way
        self._options = cast(TypeList, self._options)
        types = self._options.byInput(tuple([x.type.output for x in self.children]))
        if types is None:
            return False
        if (
            len(types) > 1
        ):  # This should really only happen if same input corresponds to different outputs, which is rare I think
            raise NotImplementedError("Haven't setup properly buddy")
        t = types.copy().pop()
        if self.operation.type != t:
            for i in self.token.comps:
                if i.type == t:
                    t = i.type
                    break
        self.type = t
        return True

    def addChild(self, child: TreeNode | ValueNode) -> bool:
        if self.complete:
            raise ParseError(CompilerErrInfo("Too many arguments", self.loc()))
        if not child.complete:
            raise ParseError(
                CompilerErrInfo(
                    "Passed Expr not complete (this shouldn't happen)?", child.loc()
                )
            )
        self.children.append(child)
        if len(self.children) == self.operation.num_inputs:
            self.complete = True
            return self._typededuce()
        return True


ExprComponent = TreeNode | ValueNode


@dataclass(init=False)
class AssignNode:
    name: str
    meta: VarMeta
    expr: ExprComponent

    def __init__(self, name: str, meta: VarMeta, expr: ExprComponent) -> None:
        self.name = name
        self.meta = meta
        self.expr = expr
        assert expr.type is not None
        if meta.type.output != expr.type.output:
            raise ParseError(
                CompilerErrInfo(
                    f"Expression Type {expr.type.output.__name__} does not match variable type {meta.type.output.__name__}",
                    expr.loc(),
                )
            )


@dataclass(init=False)
class BranchNode:
    cmp: TreeNode | ValueNode
    branch: ACParseTree

    def __init__(self, cmp: TreeNode | ValueNode, branch: ACParseTree) -> None:
        if cmp.type.output != Boolean:
            raise ParseError(CompilerErrInfo("Not Boolean Expression", cmp.loc()))
        self.cmp = cmp
        self.branch = branch


class Varstore(dict[str, VarMeta]):
    def init(self, var: str):
        self[var].init = True

    def declared(self, var: str) -> bool:
        return self.get(var) is not None

    def is_init(self, var: str) -> bool:
        return self.declared(var) and self.get(var).init  # pyright: ignore[reportOptionalMemberAccess]


# Eventually have stuff like conditionals & loops & functions
class PState(Enum):
    DECL = auto()
    ASSIGN = auto()
    CALL = auto()


RANK = {"+": 2, "-": 1, "*": 4, "/": 3, "^": 5}


class TokenList(list[Token]):
    def __eq__(self, value: object, /) -> bool:
        if isinstance(value, list) or isinstance(value, tuple):
            return self._myeq(value)
        return super().__eq__(value)

    def _myeq(self, value: tuple | list) -> bool:
        return len(value) == len(self) and all(
            [issubclass(x.kind, y) for x, y in zip(self, value)]
        )


# Single global parse tree for now, eventually switch to primary / global being main with discrimination using dict
class ACParseTree:
    def __init__(self, varstore: None | Varstore = None) -> None:
        self.seq: list[TreeNode | AssignNode | BranchNode] = []
        self.varstore = Varstore() if varstore is None else varstore
        self.child = varstore is not None

    def create(self, ts: list[Token[LTypes | Ref]]):
        cache_stack: list[Token[LTypes | Ref]] = []
        with CompilerContext():
            while ts != []:
                cache_stack.append(ts.pop(0))

                token_string = TokenList(cache_stack)
                if token_string == [BaseType, Ref]:
                    self.varstore[cache_stack[-1].value] = VarMeta(
                        TypeDef.simple(cast(Token[BaseType], cache_stack[0]).kind)
                    )
                    if ts[0].value == "=":
                        _ = ts.pop(0)
                        if not self.varstore.declared(cache_stack[-1].value):
                            raise ParseError(
                                CompilerErrInfo(
                                    "Variable not declared", cache_stack[-1].loc
                                )
                            )
                        if ts[0].kind == SCANF or ts[0].kind == SCANI:
                            node = TreeNode(ts.pop(0))
                        else:
                            node = self._expr_consume(ts)
                        meta = self.varstore[cache_stack[-1].value]
                        result = AssignNode(cache_stack[-1].value, meta, node)
                        self.varstore.init(result.name)
                        self.seq.append(result)

                    cache_stack.clear()
                elif token_string == [Ref, Meta]:
                    if cache_stack[-1].value == "=":
                        if not self.varstore.declared(cache_stack[0].value):
                            raise ParseError(
                                CompilerErrInfo(
                                    "Variable not declared", cache_stack[0].loc
                                )
                            )
                        if ts[0].kind == SCANF or ts[0].kind == SCANI:
                            node = TreeNode(ts.pop(0))
                        else:
                            node = self._expr_consume(ts)
                        meta = self.varstore[cache_stack[0].value]
                        result = AssignNode(cache_stack[0].value, meta, node)
                        self.varstore.init(result.name)
                        self.seq.append(result)

                    cache_stack.clear()
                elif token_string == [Op, Ref]:
                    # Basically just print for now - get working than change over to extern equivelent
                    if cache_stack[0].value == "p":
                        op = TreeNode(cast(Token[Op], cache_stack[0]))
                        val = ValueNode.fromtoken(
                            cast(Token[BaseType | Ref], cache_stack[-1]),
                            self.varstore,
                        )
                        success = op.addChild(val)
                        if not success:
                            raise ParseError(
                                CompilerErrInfo(
                                    "Type Error: No matching type for expression",
                                    op.loc(),
                                )
                            )
                        self.seq.append(op)
                    else:
                        raise NotImplementedError

                    cache_stack.clear()
                elif token_string == [SCANF] or token_string == [SCANI]:
                    node = TreeNode(cache_stack[0])
                    self.seq.append(node)
                elif token_string == [IF]:
                    node = self._expr_consume(ts)
                    if not issubclass(ts[0].kind, LBRACKET):
                        raise ParseError(
                            CompilerErrInfo("{ does not follow if", node.loc())
                        )
                    _ = ts.pop(0)
                    child = ACParseTree(self.varstore)
                    child.create(ts)
                    self.seq.append(BranchNode(node, child))
                    cache_stack.clear()
                elif token_string == [RBRACKET]:
                    if not self.child:
                        raise ParseError(
                            CompilerErrInfo("Unpaired }", cache_stack[0].loc)
                        )
                    cache_stack.clear()
                    return
                elif len(cache_stack) > 2:
                    raise ParseError(
                        CompilerErrInfo(
                            "Invalid sequence",
                            cache_stack[0].loc + cache_stack[1].loc,
                        )
                    )

    def _expr_consume(self, ts: list[Token[LTypes | Ref]]):
        output_stack: list[ValueNode | TreeNode] = []
        operator_stack: list[TreeNode] = []
        canexit = False
        reduce_to: list[tuple[Token[LTypes | Ref], int]] = []
        forcepush = False
        unary_hint = False

        while not canexit:
            next = ts.pop(0)
            filt = next.kind
            candidate = None
            if isLit(next) or filt == Ref:
                unary_hint = False
                next = cast(Token[Ref | BaseType], next)
                candidate = ValueNode.fromtoken(next, self.varstore)
                output_stack.append(candidate)
                if (not issubclass(ts[0].kind, Op) and ts[0].value != ")") or ts[
                    0
                ].value == "p":
                    canexit = True
                continue
            if issubclass(filt, Op):
                next = cast(Token[Op], next)
                op = TreeNode(next)

                if op.operation.comp_type == ComponentType.BINARY:
                    if operator_stack == [] or forcepush:
                        operator_stack.append(op)
                        forcepush = False
                    else:
                        ssym = operator_stack[-1].operation.symbol
                        nsym = op.operation.symbol
                        if RANK[ssym] > RANK[nsym] or (
                            RANK[ssym] == RANK[nsym] and op.operation.associative == "L"
                        ):
                            r, l = output_stack.pop(), output_stack.pop()
                            stack_op = operator_stack.pop()
                            _ = stack_op.addChild(l)
                            success = stack_op.addChild(r)
                            if not success:
                                raise NotImplementedError
                            output_stack.append(stack_op)
                            operator_stack.append(op)
                        elif RANK[ssym] < RANK[nsym] or (
                            RANK[ssym] == RANK[nsym] and op.operation.associative == "R"
                        ):
                            operator_stack.append(op)

                continue
            if next.value == "(":
                reduce_to.append((next, len(operator_stack)))
                forcepush = True
                continue
            if next.value == ")":
                target = -1
                try:
                    target = reduce_to.pop()[1]
                except IndexError:
                    raise ParseError(CompilerErrInfo("Unpaired right paren", next.loc))
                while len(operator_stack) != target:
                    r, l = output_stack.pop(), output_stack.pop()
                    stack_op = operator_stack.pop()
                    _ = stack_op.addChild(l)
                    success = stack_op.addChild(r)
                    if not success:
                        raise ParseError(
                            CompilerErrInfo(
                                "Type Error: No matching type for expression",
                                stack_op.loc(),
                            )
                        )
                    output_stack.append(stack_op)
                if (not issubclass(ts[0].kind, Op) and ts[0].value != ")") or ts[
                    0
                ].value == "p":
                    canexit = True
                continue
            raise ParseError(CompilerErrInfo("Invalid Sequence", next.loc))
            # I believe only other place that canexit should trigger would be with left associative unary operation at end - could consider just excluding as thats where a stupid amount of forking would occur
            # if op.operation.comp_type == ComponentType.UNARY:
            #     if op.operation.associative == "L":
            #         success = op.addChild(output_stack.pop())
            #         if not success:
            #             raise NotImplementedError
            #         output_stack.append(op)
            #     else:
            #         operator_stack.append(op)
        while operator_stack != []:
            r, l = output_stack.pop(), output_stack.pop()
            stack_op = operator_stack.pop()
            _ = stack_op.addChild(l)
            success = stack_op.addChild(r)
            if not success:
                raise ParseError(
                    CompilerErrInfo(
                        "Type Error: No matching type for expression", stack_op.loc()
                    )
                )
            output_stack.append(stack_op)
        if reduce_to != []:
            raise ParseError(
                CompilerErrInfo("Unpaired left paren", reduce_to.pop()[0].loc)
            )
        assert len(output_stack) == 1
        ret = output_stack[0]
        return ret


class AClosure(Closure):
    @override
    def consume(  # pyright: ignore[reportIncompatibleMethodOverride]
        self,
        args: ACParseTree,
        var_tmp_pairs_init: dict[str, str] | None = None,
        counter: int = 0,
    ):
        var_tmp_pairs: dict[str, str] = (
            var_tmp_pairs_init.copy() if var_tmp_pairs_init is not None else {}
        )
        need_load: set[str] = set()
        local_touched: set[str] = set()

        def walk_and_add(node: TreeNode | BranchNode, nokillload: bool = False) -> str:
            if isinstance(node, TreeNode):
                ret: list[Value] = []
                for i, n in enumerate(node.children):
                    if isinstance(n, ValueNode):
                        if n.value_type == ValueType.REFERENCE:
                            if n.value in need_load:
                                var_tmp_pairs[n.value] = self.add(
                                    Statement(
                                        load,
                                        (
                                            Value(
                                                args.varstore[
                                                    n.value
                                                ].type.output.ir_type.name,
                                                Meta_GIR_Types.TYPE,
                                                GIRValueType.LIT,
                                            ),
                                            Value(
                                                n.value,
                                                Base_GIR_Types.PTR,
                                                GIRValueType.REF,
                                            ),
                                        ),
                                    )
                                )
                                if not nokillload:
                                    need_load.discard(n.value)
                            ret.append(
                                Value(
                                    var_tmp_pairs[n.value],
                                    n.type.output.ir_type,
                                    GIRValueType.REF,
                                )
                            )
                        else:
                            ret.append(
                                Value(n.value, n.type.output.ir_type, GIRValueType.LIT)
                            )
                    else:
                        child = walk_and_add(n)
                        assert n.type is not None
                        ret.append(
                            Value(child, n.type.output.ir_type, GIRValueType.REF)
                        )
                this = Statement(node.operation.gen_ir(), tuple(ret))
                return self.add(this)
            else:
                subret = AClosure(CMeta(f"cmp{self.atomicCounter}", None), self)
                pairs = subret.consume(node.branch, var_tmp_pairs)
                inter = self.touched & subret.touched
                for v in inter:
                    self.declarations.add((v, args.varstore[v].type.output.ir_type))
                    need_load.add(v)
                    if v in local_touched:
                        _ = self.add(
                            Statement(
                                store,
                                (
                                    Value(
                                        args.varstore[v].type.output.ir_type.name,
                                        Meta_GIR_Types.TYPE,
                                        GIRValueType.LIT,
                                    ),
                                    Value(
                                        var_tmp_pairs[v],
                                        args.varstore[v].type.output.ir_type,
                                        GIRValueType.REF,
                                    ),
                                    Value(v, Base_GIR_Types.PTR, GIRValueType.REF),
                                ),
                            )
                        )
                    _ = subret.add(
                        Statement(
                            store,
                            (
                                Value(
                                    args.varstore[v].type.output.ir_type.name,
                                    Meta_GIR_Types.TYPE,
                                    GIRValueType.LIT,
                                ),
                                Value(
                                    pairs[v],
                                    args.varstore[v].type.output.ir_type,
                                    GIRValueType.REF,
                                ),
                                Value(v, Base_GIR_Types.PTR, GIRValueType.REF),
                            ),
                        )
                    )
                self.declarations |= subret.declarations
                # NOTE: Need to do this because I can't do "=" in this scope due to inheriting from parent function
                var_tmp_pairs.update(
                    {x: y for x, y in pairs.items() if x in var_tmp_pairs.keys()}
                )
                local_touched.clear()
                cmp = ""
                if isinstance(node.cmp, TreeNode):
                    cmp = walk_and_add(node.cmp, True)
                else:
                    raise NotImplementedError("Have not implemented value bools")
                br = Statement(
                    branch,
                    (
                        Value(cmp, node.cmp.type.output.ir_type, GIRValueType.REF),
                        Value(subret.meta.name, Meta_GIR_Types.LABEL, GIRValueType.REF),
                    ),
                )
                _ = self.add(br)
                return self.add(subret)

        for n in args.seq:
            if isinstance(n, AssignNode):
                assign = ""
                self.touched.add(n.name)
                local_touched.add(n.name)
                if isinstance(n.expr, ValueNode):
                    val = (
                        n.expr.value
                        if n.expr.value_type == ValueType.LITERAL
                        else var_tmp_pairs[n.expr.value]
                    )
                    assign = self.add(
                        Value(
                            val,
                            n.expr.type.output.ir_type,
                            GIRValueType.LIT
                            if n.expr.value_type == ValueType.LITERAL
                            else GIRValueType.REF,
                        )
                    )
                else:
                    assign = walk_and_add(n.expr)
                var_tmp_pairs[n.name] = assign
            else:
                _ = walk_and_add(n)

        return var_tmp_pairs
