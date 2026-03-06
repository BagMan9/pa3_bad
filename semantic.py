from helpers.errors import CompilerContext, CompilerErrInfo, CompilerException
from lang_types import (
    AssignNode,
    BinaryOpNode,
    LitNode,
    ParseNode,
    PrintNode,
    RefNode,
    TypeNode,
)

# Next Steps!
# Develop IR -
#     This should be relatively easy:
#   - Every line is a statement in the form of "!<varsymbol> = <declared keyword> (some number of paremeters seperated by comma, can be type literals or variables)"
#   - AST will be very easy to form, each line gets entered as its own node, when another node references that variable, make that previous node a child of that new node
#


class SemanticError(CompilerException):
    pass


def semanticanalysis(program: list[ParseNode]) -> None:

    declared = []
    initialized = []

    for linenumber, statement in enumerate(program, start=1):
        _semantic_check_stmt(statement, declared, initialized)

    return


def _semantic_check_stmt(
    statement: ParseNode, declared: list[str], initialized: list[str]
) -> None:
    with CompilerContext():
        if not statement.complete:
            raise SemanticError(
                "Declaration not complete",
                [CompilerErrInfo("Not valid", statement.token.loc)],
            )

        if isinstance(statement, TypeNode):
            # Can assume integer for now
            if not statement.complete:
                raise SemanticError(
                    "Type Declaration not complete",
                    [CompilerErrInfo("Not valid", statement.token.loc)],
                )
            var = statement.children[0].token.string
            if var in declared:
                raise SemanticError(
                    "Redeclared variable",
                    [
                        CompilerErrInfo(
                            f"Redeclared {var}", statement.children[0].token.loc
                        )
                    ],
                )  # TODO: Get original token location
            declared.append(var)  # TODO: Add type storage here
            return

        if isinstance(statement, PrintNode):
            val = statement.children[0]
            if isinstance(val, LitNode):
                raise SemanticError(
                    "Invalid Print",
                    [CompilerErrInfo("Cannot Print literal", val.token.loc)],
                )
            if val.token.string not in initialized:
                if val.token.string not in declared:
                    raise SemanticError(
                        "Unknown variable",
                        [CompilerErrInfo("Variable not declared", val.token.loc)],
                    )
                raise SemanticError(
                    "Uninitialized variable",
                    [CompilerErrInfo("Not initialized", val.token.loc)],
                )
            return

        if isinstance(statement, AssignNode):
            dest = statement.children[0]
            expr = statement.children[1]
            if dest.token.string not in declared:
                raise SemanticError(
                    "Undeclared Variable",
                    [CompilerErrInfo("Is not declared", dest.token.loc)],
                )
            if isinstance(expr, LitNode):
                initialized.append(dest.token.string)
                return
            if isinstance(expr, RefNode):
                if expr.token.string not in initialized:
                    if expr.token.string not in declared:
                        raise SemanticError(
                            "Unknown variable",
                            [CompilerErrInfo("Variable not declared", expr.token.loc)],
                        )
                    raise SemanticError(
                        "Uninitialized variable",
                        [CompilerErrInfo("Not initialized", expr.token.loc)],
                    )
                initialized.append(dest.token.string)
                return
            if isinstance(expr, BinaryOpNode):
                _semantic_check_expr(expr, declared, initialized)
                initialized.append(dest.token.string)
                return

        raise SemanticError(
            "Unknown statement type at line {linenumber}",
            [CompilerErrInfo("Unknown statement", statement.token.loc)],
        )


def _semantic_check_expr(expr: ParseNode, declared: list[str], initialized: list[str]):
    if isinstance(expr, LitNode):
        return

    if isinstance(expr, RefNode):
        if expr.token.string not in initialized:
            if expr.token.string not in declared:
                raise SemanticError(
                    "Unknown variable",
                    [CompilerErrInfo("Variable not declared", expr.token.loc)],
                )
            raise SemanticError(
                "Uninitialized variable",
                [CompilerErrInfo("Not initialized", expr.token.loc)],
            )
        return

    if isinstance(expr, BinaryOpNode):
        left = expr.children[0]
        right = expr.children[1]
        _semantic_check_expr(left, declared, initialized)
        _semantic_check_expr(right, declared, initialized)
        return

    raise SemanticError(
        "Invalid expression", [CompilerErrInfo("Invalid Expression", expr.token.loc)]
    )
