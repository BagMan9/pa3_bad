from helpers.errors import CompilerContext, CompilerErrInfo, ParseError
from lang_types import (
    LPARENNODE,
    RPARENNODE,
    AssignNode,
    AssignToken,
    BinaryOp,
    BinaryOpNode,
    LitNode,
    LitToken,
    Lparen,
    OpDesc,
    OpNode,
    ParenNode,
    ParseNode,
    PrintNode,
    PrintToken,
    RealToken,
    RefNode,
    Rparen,
    TokenStream,
    TypeNode,
    TypeToken,
    ValNode,
    VarToken,
)

tree = list[ParseNode]


# For weird matching stuff, might be useful for stuff like functions
METASEQ = []


TONODE: dict[type[RealToken], type[ParseNode]] = {
    TypeToken: TypeNode,
    LitToken: LitNode,
    VarToken: RefNode,
    PrintToken: PrintNode,
    AssignToken: AssignNode,
    BinaryOp: BinaryOpNode,
    Lparen: LPARENNODE,
    Rparen: RPARENNODE,
}


# def match(l: list[RealToken]) -> bool | Callable[[list[RealToken], list[RealToken]]]:
#     ret = False
#     if len(l) > len(MATCHERS):
#         return ret
#     for i, t in enumerate(l):
#         for m in MATCHERS:
#             if isinstance(t, m[i]):
#                 ret = True
#         if not ret:
#             break
#     if ret
#     return ret


class AST:
    def __init__(self, lut) -> None:  # pyright: ignore[reportUnknownParameterType, reportMissingParameterType]
        self.lut = lut
        self.parencounter: list[ParenNode] = []

    def _toNode(self, tok: RealToken) -> ParseNode:
        if isinstance(tok, BinaryOp):
            odesc: OpDesc = self.lut[tok.string]["type"]  # pyright: ignore[reportUnknownVariableType]
            return BinaryOpNode(tok, odesc)  # pyright: ignore[reportUnknownArgumentType]
        return TONODE[type(tok)](tok)

    def parse(self, tokens: list[RealToken]) -> tree:  # pyright: ignore[reportReturnType]
        tr: tree = []
        with CompilerContext():
            stream = TokenStream(tokens)
            cache: ValNode | None = None
            while not stream.empty:
                tok = stream.next()
                node = self._toNode(tok)
                if (
                    isinstance(node, OpNode)
                    or isinstance(node, AssignNode)
                    or isinstance(node, ParenNode)
                ):  # Assigning is a binop in structure! Also unary ops can probably be handled here
                    node = self.handleBin(node, cache, stream)
                    if self.parencounter != []:
                        p = self.parencounter.pop()
                        e = CompilerErrInfo(
                            f"{p.token.string} does not have matching )", p.token.loc
                        )
                        raise ParseError([e])
                    tr.append(node)
                else:
                    if isinstance(node, TypeNode):
                        node.isdecl = True
                    while not node.complete:
                        peek = self._toNode(stream.peek())
                        if node.canadd(peek):
                            r = node.consume(peek)
                            if not r:
                                e = CompilerErrInfo(
                                    f"{peek.token.string} cannot follow {node.token.string}",
                                    peek.token.loc,
                                )
                                raise ParseError([e])
                            _ = stream.next()
                        else:
                            e = CompilerErrInfo(
                                f"{peek.token.string} cannot follow {node.token.string}",
                                peek.token.loc,
                            )
                            raise ParseError([e])
                    if isinstance(node, TypeNode) or isinstance(node, PrintNode):
                        tr.append(node)
                    else:
                        cache = node  # pyright: ignore[reportAssignmentType]
            return tr

    def handleBin(
        self,
        node: ParseNode,
        cache: ValNode | None,
        stream: TokenStream,
    ) -> ParseNode:
        def handleParen(node: LPARENNODE, stream: TokenStream):
            self.parencounter.append(node)
            cache = self._toNode(stream.next())
            if not isinstance(cache, ValNode):
                e = CompilerErrInfo(
                    f"{cache.token.string} cannot follow (", cache.token.loc
                )
                raise ParseError([e])
            n = self._toNode(stream.next())
            ret = self.handleBin(n, cache, stream)
            return ret

        output_stack: list[ParseNode] = []
        op_stack: list[OpNode] = []
        toAssign: RefNode | None = None
        toReturn: AssignNode | None = None
        if cache is not None:
            output_stack.append(cache)
        if isinstance(node, AssignNode):
            assert isinstance(output_stack[0], RefNode)
            toAssign = output_stack.pop()  # pyright: ignore[reportAssignmentType]
            toReturn = node
            peek = self._toNode(stream.next())
            if isinstance(peek, LPARENNODE):
                peek = handleParen(peek, stream)
            else:
                assert isinstance(peek, ValNode)
            output_stack.append(peek)
            peek = self._toNode(stream.peek())
            if not isinstance(peek, OpNode):
                _ = toReturn.consume(toAssign)  # pyright: ignore[reportUnusedCallResult, reportArgumentType]
                _ = toReturn.consume(output_stack[0])
                return toReturn
            node = peek
            _ = stream.next()
        if isinstance(node, ParenNode):
            if isinstance(node, LPARENNODE):
                if cache is not None:  # Should never be the case
                    e = CompilerErrInfo(
                        f"Invalid Sequence: {node.token.string}{cache.token.string}",
                        cache.token.loc,
                    )
                    raise ParseError([e])
                node = handleParen(node, stream)
                peek = self._toNode(stream.peek())
                if not isinstance(peek, OpNode):
                    return node
                op_stack.append(peek)
                _ = stream.next()
        else:
            if not isinstance(node, OpNode):
                e = CompilerErrInfo(
                    f"Invalid Sequence: {node.token.string}",
                    node.token.loc,
                )
                raise ParseError([e])
            op_stack.append(node)
        while op_stack != []:
            next = self._toNode(stream.next())
            if not isinstance(next, ValNode | LPARENNODE):
                e = CompilerErrInfo(
                    f"Invalid Sequence: {node.token.string}{next.token.string}",
                    next.token.loc,
                )
                raise ParseError([e])
            if isinstance(next, LPARENNODE):
                output_stack.append(handleParen(next, stream))
            else:
                output_stack.append(next)
            peek = self._toNode(stream.peek())
            if not isinstance(peek, OpNode):
                if isinstance(peek, RPARENNODE):
                    try:
                        _ = self.parencounter.pop()
                    except IndexError:
                        e = CompilerErrInfo(
                            f"{peek.token.string} does not have matching (",
                            peek.token.loc,
                        )
                        raise ParseError([e])
                    _ = stream.next()
                while op_stack != []:
                    op = op_stack.pop()
                    _ = op.consume(output_stack.pop(-2))
                    _ = op.consume(output_stack.pop(-1))
                    output_stack.append(op)
                break
            else:
                s_rank = op_stack[-1].operation.rank
                p_rank = peek.operation.rank
                if s_rank > p_rank or (
                    s_rank == p_rank and op_stack[-1].operation.associative == "LEFT"
                ):
                    op = op_stack.pop()
                    _ = op.consume(output_stack.pop(-2))
                    _ = op.consume(output_stack.pop(-1))
                    output_stack.append(op)
                    op_stack.append(peek)
                else:
                    op_stack.append(peek)
                _ = stream.next()
        assert len(output_stack) == 1
        if toAssign is not None:
            assert toReturn is not None
            _ = toReturn.consume(toAssign)
            _ = toReturn.consume(output_stack[0])
            return toReturn
        return output_stack[0]
