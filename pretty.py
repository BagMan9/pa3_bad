from parser import AssignNode, TreeNode, ValueNode


def _label(node: AssignNode | TreeNode | ValueNode) -> str:
    """Return a one-line label for a node."""
    # Statement nodes
    if isinstance(node, AssignNode):
        varname = node.name
        return f"Assign(varname={varname!r})"
    if isinstance(node, ValueNode):
        varname = node.value
        return f"ValueNode(varname={varname!r})"
    if isinstance(node, TreeNode):
        varname = node.operation.symbol
        return f"Operation({varname!r})"


def _children(
    node: AssignNode | TreeNode | ValueNode,
) -> list[AssignNode | TreeNode | ValueNode]:
    """Return child nodes in display order."""
    if isinstance(node, AssignNode):
        # Skip the varname child (index 0), show the expression (index 1)
        return [node.expr]
    if isinstance(node, ValueNode):
        return []
    if isinstance(node, TreeNode):
        return node.children  # pyright: ignore[reportReturnType]

    # Leaves / no children
    return []


def _pretty_lines(
    node: AssignNode | TreeNode | ValueNode, prefix: str = "", is_last: bool = True
) -> list[str]:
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
        child_is_last = i == len(kids) - 1
        lines.extend(_pretty_lines(child, child_prefix, child_is_last))

    return lines


def pretty_str(node: AssignNode | TreeNode | ValueNode) -> str:
    """Return a human-friendly, tree-shaped view of the AST."""
    if node is None:
        return "<None>"
    return "\n".join(_pretty_lines(node))


def pretty_print(node: AssignNode | TreeNode | ValueNode) -> None:
    """Print a human-friendly, tree-shaped view of the AST."""
    print(pretty_str(node))
