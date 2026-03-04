from pathlib import Path
from typing import Literal

from helpers.errors import CompilerContext, CompilerErrInfo, CompilerException
from lang_types import (
    AssignNode,
    BinaryOpNode,
    LitNode,
    ParseNode,
    PrintNode,
    RefNode,
    TypeNode,
    ValNode,
)

# TODO: Right now, we are going from AST -> direct code gen. In future, should move to IR, uops / platform instructions should be written in terms of IR operations


class GenerationException(CompilerException):
    def __init__(self, errs: list[CompilerErrInfo], exit_code: int = 1) -> None:
        super().__init__("Generation Exception", errs, exit_code)


def codewrite(instructions: list[str], fp: Path) -> None:
    string = "\n".join(instructions)

    with open(fp, "w") as f:
        _ = f.write(string)


def variablegen(node: RefNode, type: Literal["GET", "SET"]) -> str:
    name = node.token.string
    if type == "GET":
        return "l" + name
    return "s" + name


def codegen(ast: list[ParseNode]) -> list[str]:
    instructions: list[str] = []

    with CompilerContext():
        for node in ast:
            if not isinstance(node, TypeNode):  # Can just ignore declarations for now
                instructions.extend(nodegen(node))

    return instructions


def nodegen(node: ParseNode) -> list[str]:
    node_instructions: list[str] = []

    if isinstance(node, PrintNode):
        child = node.children[0]
        if isinstance(child, LitNode):
            raise GenerationException(
                [
                    CompilerErrInfo(
                        "Print can only accept variable references!", child.token.loc
                    )
                ]
            )
        assert isinstance(child, RefNode)
        node_instructions.extend(nodegen(child))
        node_instructions.append("p")
    elif isinstance(node, ValNode):
        if isinstance(node, LitNode):
            node_instructions.append(node.token.string)
        else:
            node_instructions.append(variablegen(node, "GET"))  # pyright: ignore[reportArgumentType]
    elif isinstance(node, AssignNode):
        expr = node.children[1]
        dest = node.children[0]
        node_instructions.extend(nodegen(expr))
        assert isinstance(dest, RefNode)
        node_instructions.append(variablegen(dest, "SET"))
    elif isinstance(node, BinaryOpNode):
        left = node.children[0]
        right = node.children[1]
        node_instructions.extend(nodegen(left))
        if node.operation.symbol == "^":
            if not isinstance(right, LitNode):
                raise GenerationException(
                    [
                        CompilerErrInfo(
                            "Invalid: ^ does not support runtime values",
                            right.token.loc,
                        )
                    ]
                )
            val = int(right.token.string) - 1
            node_instructions.extend(list("d" * val + "*" * val))
        else:
            node_instructions.extend(nodegen(right))
            node_instructions.append(node.operation.symbol)
    return node_instructions
