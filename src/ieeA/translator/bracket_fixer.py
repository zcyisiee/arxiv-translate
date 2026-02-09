"""
Bracket structure alignment fixer.

Aligns translation bracket structure with source by:
1. Tokenizing into [text, brackets, text, brackets, ...] alternating structure
2. Replacing translation bracket sequences with corresponding source sequences
"""

from dataclasses import dataclass

BRACKET_CHARS = set("{}[]()")


@dataclass
class Token:
    type: str  # "text" or "brackets"
    content: str
    start: int
    end: int


def tokenize_bracket_structure(text: str) -> list[Token]:
    """
    Parse text into alternating [text, bracket_sequence, ...] structure.

    - Escaped brackets \\{ \\} \\[ \\] \\( \\) are treated as text
    - Consecutive brackets like {{{ are merged into one bracket token
    - Each token includes start and end positions
    """
    tokens = []
    current_text = []
    current_brackets = []
    text_start = 0
    bracket_start = -1

    i = 0
    while i < len(text):
        # Check for escaped brackets
        if text[i] == "\\" and i + 1 < len(text) and text[i + 1] in BRACKET_CHARS:
            # Escaped bracket treated as text
            if current_brackets:
                tokens.append(
                    Token("brackets", "".join(current_brackets), bracket_start, i)
                )
                current_brackets = []
            if not current_text:
                text_start = i
            current_text.append(text[i : i + 2])
            i += 2
            continue

        if text[i] in BRACKET_CHARS:
            # Non-escaped bracket
            if current_text:
                tokens.append(Token("text", "".join(current_text), text_start, i))
                current_text = []
            if not current_brackets:
                bracket_start = i
            current_brackets.append(text[i])
            i += 1
        else:
            # Regular text
            if current_brackets:
                tokens.append(
                    Token("brackets", "".join(current_brackets), bracket_start, i)
                )
                current_brackets = []
            if not current_text:
                text_start = i
            current_text.append(text[i])
            i += 1

    # Handle remaining content
    if current_text:
        tokens.append(Token("text", "".join(current_text), text_start, len(text)))
    if current_brackets:
        tokens.append(
            Token("brackets", "".join(current_brackets), bracket_start, len(text))
        )

    return tokens


def fix_bracket_structure(source: str, translation: str) -> tuple[str, list[dict]]:
    """
    Fix translation bracket structure to match source.

    Returns:
        (fixed_text, fix_logs)
    """
    src_tokens = tokenize_bracket_structure(source)
    tgt_tokens = tokenize_bracket_structure(translation)

    src_brackets = [t for t in src_tokens if t.type == "brackets"]
    tgt_brackets = [t for t in tgt_tokens if t.type == "brackets"]

    fixes = []

    if len(src_brackets) != len(tgt_brackets):
        fixes.append(
            {
                "type": "warning",
                "message": f"Bracket sequence count mismatch: source={len(src_brackets)}, translation={len(tgt_brackets)}",
            }
        )

    fixed_tokens = []
    src_idx = 0

    for tgt_token in tgt_tokens:
        if tgt_token.type == "text":
            fixed_tokens.append(tgt_token)
        else:
            if src_idx < len(src_brackets):
                src_bracket = src_brackets[src_idx]
                if tgt_token.content != src_bracket.content:
                    fixes.append(
                        {
                            "type": "fix",
                            "index": src_idx,
                            "original": tgt_token.content,
                            "fixed": src_bracket.content,
                        }
                    )
                fixed_tokens.append(
                    Token(
                        "brackets", src_bracket.content, tgt_token.start, tgt_token.end
                    )
                )
                src_idx += 1
            else:
                fixes.append({"type": "delete", "content": tgt_token.content})

    while src_idx < len(src_brackets):
        fixes.append({"type": "missing", "content": src_brackets[src_idx].content})
        src_idx += 1

    fixed_text = "".join(t.content for t in fixed_tokens)

    return fixed_text, fixes


def align_bracket_structure(source: str, translation: str) -> str:
    """
    Align translation bracket structure with source.

    This is the production API - returns only the fixed text.
    """
    fixed_text, _ = fix_bracket_structure(source, translation)
    return fixed_text
