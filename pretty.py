from lang_types import (
    ParseNode,
    AssignNode,
    PrintNode,
    TypeNode,
    BinaryOpNode,
    LitNode,
    RefNode,
)


def _label(node: ParseNode) -> str:
    """Return a one-line label for a node."""
    # Statement nodes
    if isinstance(node, AssignNode):
        varname = node._children[0].token.string if node._children else "?"
        return f"Assign(varname={varname!r})"
    if isinstance(node, PrintNode):
        varname = node._children[0].token.string if node._children else "?"
        return f"Print(varname={varname!r})"
    if isinstance(node, TypeNode):
        varname = node._children[0].token.string if node._children else "?"
        return f"IntDcl(varname={varname!r})"

    # Expression nodes
    if isinstance(node, BinaryOpNode):
        return f"BinOp(op={node.operation.symbol})"
    if isinstance(node, LitNode):
        return f"IntLit(value={node.token.string})"
    if isinstance(node, RefNode):
        return f"VarRef(varname={node.token.string!r})"

    # Fallback for future extensions
    return type(node).__name__


def _children(node: ParseNode) -> list[ParseNode]:
    """Return child nodes in display order."""
    if isinstance(node, AssignNode):
        # Skip the varname child (index 0), show the expression (index 1)
        return node._children[1:] if len(node._children) > 1 else []
    if isinstance(node, BinaryOpNode):
        return list(node._children)

    # Leaves / no children
    return []


def _pretty_lines(node: ParseNode, prefix: str = "", is_last: bool = True) -> list[str]:
    """Build lines for a console tree using unicode box-drawing characters."""
    lines: list[str] = []

    # Root prints without a branch connector.
    if prefix == "" and is_last:
        lines.append(_label(node))
    else:
        connector = "└─ " if is_last else "├─ "
        lines.append(prefix + connector + _label(node))

    kids = _children(node)
    if not kids:
        return lines

    # Extend prefix for children.
    child_prefix = prefix + ("   " if is_last else "│  ")

    for i, child in enumerate(kids):
        child_is_last = (i == len(kids) - 1)
        lines.extend(_pretty_lines(child, child_prefix, child_is_last))

    return lines


def pretty_str(node: ParseNode) -> str:
    """Return a human-friendly, tree-shaped view of the AST."""
    if node is None:
        return "<None>"
    return "\n".join(_pretty_lines(node))


def pretty_print(node: ParseNode) -> None:
    """Print a human-friendly, tree-shaped view of the AST."""
    print(pretty_str(node))
