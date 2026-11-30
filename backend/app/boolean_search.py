"""
Boolean search parser for Facebook post search.

Supports:
- AND (implicit or explicit): "keyword1 keyword2" or "keyword1 AND keyword2"
- OR: "keyword1 OR keyword2"
- NOT: "keyword1 NOT keyword2" or "keyword1 -keyword2"
- Quoted phrases: "exact phrase"
- Parentheses: "(keyword1 OR keyword2) AND keyword3"

Returns a SQLAlchemy filter expression.
"""

import re
from typing import List, Tuple, Optional
from sqlalchemy import or_, and_, not_
from . import models


class BooleanQueryNode:
    """AST node for boolean query."""

    def __init__(self, node_type: str, value: Optional[str] = None,
                 left: Optional["BooleanQueryNode"] = None,
                 right: Optional["BooleanQueryNode"] = None):
        self.node_type = node_type  # 'and', 'or', 'not', 'term', 'phrase'
        self.value = value
        self.left = left
        self.right = right


def tokenize(query: str) -> List[str]:
    """Tokenize a boolean query string."""
    # Match quoted phrases, parentheses, operators, and words
    token_pattern = r'"[^"]*"|\(|\)|\bAND\b|\bOR\b|\bNOT\b|-|\S+'
    tokens = re.findall(token_pattern, query, flags=re.IGNORECASE)
    return tokens


def parse(tokens: List[str], pos: int = 0) -> Tuple[Optional[BooleanQueryNode], int]:
    """Parse tokens into an AST (recursive descent)."""
    return parse_or(tokens, pos)


def parse_or(tokens: List[str], pos: int) -> Tuple[Optional[BooleanQueryNode], int]:
    """Parse OR expressions."""
    node, pos = parse_and(tokens, pos)
    while pos < len(tokens) and tokens[pos].upper() == "OR":
        pos += 1
        right, pos = parse_and(tokens, pos)
        node = BooleanQueryNode("or", left=node, right=right)
    return node, pos


def parse_and(tokens: List[str], pos: int) -> Tuple[Optional[BooleanQueryNode], int]:
    """Parse AND expressions (implicit or explicit)."""
    node, pos = parse_not(tokens, pos)
    while pos < len(tokens):
        tok = tokens[pos]
        if tok.upper() == "AND":
            pos += 1
            right, pos = parse_not(tokens, pos)
            node = BooleanQueryNode("and", left=node, right=right)
        elif tok.upper() in ("OR", ")") or tok == "":
            break
        else:
            # Implicit AND
            right, pos = parse_not(tokens, pos)
            node = BooleanQueryNode("and", left=node, right=right)
    return node, pos


def parse_not(tokens: List[str], pos: int) -> Tuple[Optional[BooleanQueryNode], int]:
    """Parse NOT expressions."""
    if pos < len(tokens) and tokens[pos].upper() == "NOT":
        pos += 1
        node, pos = parse_primary(tokens, pos)
        return BooleanQueryNode("not", left=node), pos
    if pos < len(tokens) and tokens[pos] == "-":
        pos += 1
        node, pos = parse_primary(tokens, pos)
        return BooleanQueryNode("not", left=node), pos
    return parse_primary(tokens, pos)


def parse_primary(tokens: List[str], pos: int) -> Tuple[Optional[BooleanQueryNode], int]:
    """Parse primary expressions (terms, phrases, parentheses)."""
    if pos >= len(tokens):
        return None, pos

    tok = tokens[pos]

    if tok == "(":
        pos += 1
        node, pos = parse_or(tokens, pos)
        if pos < len(tokens) and tokens[pos] == ")":
            pos += 1
        return node, pos

    if tok.startswith('"') and tok.endswith('"'):
        # Quoted phrase
        phrase = tok[1:-1]
        pos += 1
        return BooleanQueryNode("phrase", value=phrase), pos

    if tok.upper() in ("AND", "OR", "NOT", ")"):
        return None, pos

    # Regular term
    pos += 1
    return BooleanQueryNode("term", value=tok.lower()), pos


def parse_boolean_query(query: str) -> Optional[BooleanQueryNode]:
    """Parse a boolean query string into an AST."""
    if not query or not query.strip():
        return None
    tokens = tokenize(query)
    if not tokens:
        return None
    node, _ = parse(tokens, 0)
    return node


def node_to_sqlalchemy(node: Optional[BooleanQueryNode]):
    """Convert AST node to SQLAlchemy filter expression."""
    if node is None:
        return None

    if node.node_type == "term":
        term = f"%{node.value}%"
        return models.FBPost.message.ilike(term)

    if node.node_type == "phrase":
        phrase = f"%{node.value}%"
        return models.FBPost.message.ilike(phrase)

    if node.node_type == "and":
        left = node_to_sqlalchemy(node.left)
        right = node_to_sqlalchemy(node.right)
        if left is None:
            return right
        if right is None:
            return left
        return and_(left, right)

    if node.node_type == "or":
        left = node_to_sqlalchemy(node.left)
        right = node_to_sqlalchemy(node.right)
        if left is None:
            return right
        if right is None:
            return left
        return or_(left, right)

    if node.node_type == "not":
        child = node_to_sqlalchemy(node.left)
        if child is None:
            return None
        return not_(child)

    return None


def explain_query(node: Optional[BooleanQueryNode], indent: int = 0) -> str:
    """Return a human-readable explanation of the query."""
    if node is None:
        return "empty"
    pad = "  " * indent
    if node.node_type == "term":
        return f'{pad}TERM: "{node.value}"'
    if node.node_type == "phrase":
        return f'{pad}PHRASE: "{node.value}"'
    if node.node_type == "and":
        return f"{pad}AND:\n{explain_query(node.left, indent + 1)}\n{explain_query(node.right, indent + 1)}"
    if node.node_type == "or":
        return f"{pad}OR:\n{explain_query(node.left, indent + 1)}\n{explain_query(node.right, indent + 1)}"
    if node.node_type == "not":
        return f"{pad}NOT:\n{explain_query(node.left, indent + 1)}"
    return f"{pad}{node.node_type}: {node.value}"