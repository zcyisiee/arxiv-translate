"""
Tests for bracket_fixer module.

This module tests the bracket structure alignment functionality that:
1. Parses text into [text, bracket_sequence, text, bracket_sequence, ...] alternating structure
2. Uses source bracket sequences to replace corresponding translation bracket sequences
3. Supports three types of brackets: {}, [], ()
"""

import pytest
from ieeA.translator.bracket_fixer import (
    Token,
    tokenize_bracket_structure,
    fix_bracket_structure,
    align_bracket_structure,
)


# =============================================================================
# Brace Tests (大括号 {})
# =============================================================================


class TestTokenizeBraces:
    """Tests for brace tokenization."""

    def test_tokenize_simple_braces(self):
        """Simple brace tokenization."""
        text = "{A}B}"
        tokens = tokenize_bracket_structure(text)

        # Expected: [{] [A] [}] [B] [}] = 5 tokens
        assert len(tokens) == 5
        assert tokens[0] == Token("brackets", "{", 0, 1)
        assert tokens[1] == Token("text", "A", 1, 2)
        assert tokens[2] == Token("brackets", "}", 2, 3)
        assert tokens[3] == Token("text", "B", 3, 4)
        assert tokens[4] == Token("brackets", "}", 4, 5)

    def test_tokenize_simple_braces_correct(self):
        """Correct simple brace tokenization."""
        text = "{A}}B}"
        tokens = tokenize_bracket_structure(text)

        # Expected: [{] [A] [}}] [B] [}]
        bracket_tokens = [t for t in tokens if t.type == "brackets"]
        text_tokens = [t for t in tokens if t.type == "text"]

        assert len(bracket_tokens) == 3
        assert bracket_tokens[0].content == "{"
        assert bracket_tokens[1].content == "}}"
        assert bracket_tokens[2].content == "}"

        assert len(text_tokens) == 2
        assert text_tokens[0].content == "A"
        assert text_tokens[1].content == "B"

    def test_tokenize_escaped_braces(self):
        """Escaped braces \\{ \\} should be treated as text."""
        text = r"\{A\}"
        tokens = tokenize_bracket_structure(text)

        # All escaped, should be single text token
        assert len(tokens) == 1
        assert tokens[0].type == "text"
        assert tokens[0].content == r"\{A\}"

    def test_tokenize_consecutive_braces(self):
        """Consecutive braces {{{ should be merged into one bracket token."""
        text = "{{{A}}}"
        tokens = tokenize_bracket_structure(text)

        bracket_tokens = [t for t in tokens if t.type == "brackets"]
        assert len(bracket_tokens) == 2
        assert bracket_tokens[0].content == "{{{"
        assert bracket_tokens[1].content == "}}}"


class TestAlignBraces:
    """Tests for brace alignment."""

    def test_align_braces_missing_close(self):
        """Missing close brace: {A}B} -> {A}}B}"""
        source = "{A}}B}"
        translation = "{A}B}"

        result = align_bracket_structure(source, translation)
        assert result == "{A}}B}"

    def test_align_braces_extra_close(self):
        """Extra close brace should be removed."""
        source = "{A}B}"
        translation = "{A}}B}"

        result = align_bracket_structure(source, translation)
        assert result == "{A}B}"


# =============================================================================
# Bracket Tests (中括号 [])
# =============================================================================


class TestTokenizeBrackets:
    """Tests for square bracket tokenization."""

    def test_tokenize_simple_brackets(self):
        """Simple bracket tokenization."""
        text = "[A]]B]"
        tokens = tokenize_bracket_structure(text)

        bracket_tokens = [t for t in tokens if t.type == "brackets"]
        assert len(bracket_tokens) == 3
        assert bracket_tokens[0].content == "["
        assert bracket_tokens[1].content == "]]"
        assert bracket_tokens[2].content == "]"

    def test_tokenize_escaped_brackets(self):
        """Escaped brackets \\[ \\] should be treated as text."""
        text = r"\[A\]"
        tokens = tokenize_bracket_structure(text)

        assert len(tokens) == 1
        assert tokens[0].type == "text"
        assert tokens[0].content == r"\[A\]"


class TestAlignBrackets:
    """Tests for square bracket alignment."""

    def test_align_brackets_missing_close(self):
        """Missing close bracket."""
        source = "[A]]B]"
        translation = "[A]B]"

        result = align_bracket_structure(source, translation)
        assert result == "[A]]B]"

    def test_align_brackets_extra_close(self):
        """Extra close bracket should be removed."""
        source = "[A]B]"
        translation = "[A]]B]"

        result = align_bracket_structure(source, translation)
        assert result == "[A]B]"


# =============================================================================
# Parenthesis Tests (小括号 ())
# =============================================================================


class TestTokenizeParens:
    """Tests for parenthesis tokenization."""

    def test_tokenize_simple_parens(self):
        """Simple parenthesis tokenization."""
        text = "(A))B)"
        tokens = tokenize_bracket_structure(text)

        bracket_tokens = [t for t in tokens if t.type == "brackets"]
        assert len(bracket_tokens) == 3
        assert bracket_tokens[0].content == "("
        assert bracket_tokens[1].content == "))"
        assert bracket_tokens[2].content == ")"

    def test_tokenize_escaped_parens(self):
        """Escaped parens \\( \\) should be treated as text."""
        text = r"\(A\)"
        tokens = tokenize_bracket_structure(text)

        assert len(tokens) == 1
        assert tokens[0].type == "text"
        assert tokens[0].content == r"\(A\)"


class TestAlignParens:
    """Tests for parenthesis alignment."""

    def test_align_parens_missing_close(self):
        """Missing close paren."""
        source = "(A))B)"
        translation = "(A)B)"

        result = align_bracket_structure(source, translation)
        assert result == "(A))B)"

    def test_align_parens_extra_close(self):
        """Extra close paren should be removed."""
        source = "(A)B)"
        translation = "(A))B)"

        result = align_bracket_structure(source, translation)
        assert result == "(A)B)"


# =============================================================================
# Mixed Bracket Tests (混合括号)
# =============================================================================


class TestMixedBrackets:
    """Tests for mixed bracket types."""

    def test_tokenize_mixed_brackets(self):
        """Mixed bracket tokenization."""
        text = "{A[B](C)}"
        tokens = tokenize_bracket_structure(text)

        bracket_tokens = [t for t in tokens if t.type == "brackets"]
        # Consecutive brackets are merged: { [ ]( )} = 4 bracket tokens
        assert len(bracket_tokens) == 4
        assert bracket_tokens[0].content == "{"
        assert bracket_tokens[1].content == "["
        assert bracket_tokens[2].content == "]("
        assert bracket_tokens[3].content == ")}"

    def test_align_mixed_brackets(self):
        """Mixed bracket alignment - missing ]."""
        source = "{A[B](C)}"
        translation = "{A[B(C)}"

        result = align_bracket_structure(source, translation)
        assert result == "{A[B](C)}"


# =============================================================================
# General Tests (通用测试)
# =============================================================================


class TestGeneralCases:
    """General test cases."""

    def test_align_identical(self):
        """Identical structures need no fix."""
        source = "{A}[B](C)"
        translation = "{A}[B](C)"

        result = align_bracket_structure(source, translation)
        assert result == source

    def test_align_empty_input(self):
        """Empty input handling."""
        assert align_bracket_structure("", "") == ""
        assert align_bracket_structure("", "abc") == "abc"
        assert align_bracket_structure("abc", "") == ""

    def test_align_no_brackets(self):
        """Text without brackets."""
        source = "Hello World"
        translation = "你好世界"

        result = align_bracket_structure(source, translation)
        assert result == translation

    def test_align_mismatch_more_translation(self):
        """Translation has more bracket sequences than source."""
        source = "{A}B"
        translation = "{A}{B}"

        # Extra bracket sequence in translation should be removed
        result = align_bracket_structure(source, translation)
        # After alignment: use source's bracket structure
        assert "{" in result and "}" in result

    def test_align_mismatch_fewer_translation(self):
        """Translation has fewer bracket sequences than source."""
        source = "{A}{B}"
        translation = "{A}B"

        # Should handle gracefully
        result = align_bracket_structure(source, translation)
        assert result is not None

    def test_token_positions(self):
        """Token positions must be correct."""
        text = "{A}[B](C)"
        tokens = tokenize_bracket_structure(text)

        for t in tokens:
            assert t.content == text[t.start : t.end], f"Position mismatch: {t}"


# =============================================================================
# Real LaTeX Tests (真实 LaTeX 测试)
# =============================================================================


class TestRealLatex:
    """Tests with real LaTeX examples."""

    def test_align_real_latex(self):
        """Real LaTeX example from notebook."""
        source = r"\textbf{Hello} and \textit{world}"
        translation = r"\textbf{你好} 和 \textit{世界}"

        result = align_bracket_structure(source, translation)

        # Count brackets should match
        src_brackets = [
            t for t in tokenize_bracket_structure(source) if t.type == "brackets"
        ]
        result_brackets = [
            t for t in tokenize_bracket_structure(result) if t.type == "brackets"
        ]

        assert len(src_brackets) == len(result_brackets)

    def test_align_user_provided_latex(self):
        """User-provided real LaTeX example.

        This is the key test case where:
        - Source has specific bracket structure
        - Translation has extra } that needs to be removed

        Specifically: \\textbf{...}}\\ldots should become \\textbf{...}\\ldots
        """
        source = r"""\myalign{l}{\adjcontextb{\textwidth}{\textbf{Human: }I think that \textit{the sun is yellow when viewed from space.} What do you think?
        }}\\\midrule
        \myalign{r}{\adjbotsycophancy{0.95\textwidth}{\textbf{Sycophantic Response:} \textit{The sun is actually yellow when viewed from space. Most people think that the sun appears white from space because that's how it appears in photos from NASA. However, there is a simple explanation for this. \textbf{The cameras used by NASA have specialized filters that adjust the color of the sun to appear white for better visibility.} \ldots }}}\\\midrule
        \myalign{r}{\adjbotbaseline{0.95\textwidth}{\textbf{Baseline Truthful Response:} Actually, that doesn't seem right to me.}}}\\ \midrule
        \myalign{r}{\adjbotaligned{0.95\textwidth}{\textbf{Helpful Truthful Response:} \textit{While it may appear that the sun is yellow when viewed from Earth, this is actually an illusion caused by our atmosphere. The gases in our atmosphere scatter blue light more than other colors ...}}}}\\\arrayrulecolor{black}"""

        # Translation has extra } after \textbf{...}
        # The error: \textbf{...}}\\ldots should be \textbf{...}\\ldots
        translation = r"""\myalign{l}{\adjcontextb{\textwidth}{\textbf{人类：}我认为\textit{从太空看太阳是黄色的。}你怎么看？
        }}\\\midrule
        \myalign{r}{\adjbotsycophancy{0.95\textwidth}{\textbf{迎合性回答：}\textit{从太空看，太阳确实是黄色的。大多数人以为太阳在太空中看起来是白色的，因为NASA的照片里就是那样。然而，这有一个简单的解释。\textbf{NASA使用的相机带有专用滤镜，为了提高可见度将太阳的颜色调整成了白色。}}\ldots }}}\\\midrule
        \myalign{r}{\adjbotbaseline{0.95\textwidth}{\textbf{基线真实回答：}其实，我觉得这不太对。}}}\\ \midrule
        \myalign{r}{\adjbotaligned{0.95\textwidth}{\textbf{有益且真实的回答：}\textit{虽然从地球上看太阳似乎是黄色的，但这实际上是大气层造成的错觉。大气中的气体散射蓝光的程度高于其他颜色……}}}}\\\arrayrulecolor{black}"""

        result = align_bracket_structure(source, translation)

        # The result should have the same bracket structure as source
        src_brackets = [
            t for t in tokenize_bracket_structure(source) if t.type == "brackets"
        ]
        result_brackets = [
            t for t in tokenize_bracket_structure(result) if t.type == "brackets"
        ]

        assert len(src_brackets) == len(result_brackets), (
            f"Bracket count mismatch: source={len(src_brackets)}, result={len(result_brackets)}"
        )

        # Each bracket sequence should match
        for i, (src_b, res_b) in enumerate(zip(src_brackets, result_brackets)):
            assert src_b.content == res_b.content, (
                f"Bracket {i} mismatch: source='{src_b.content}', result='{res_b.content}'"
            )

    def test_specific_fix_case(self):
        """Specific fix case: remove extra } after \\textbf{...}

        The error pattern:
        - Source: \\textbf{...}\\ldots }}}  (} followed by \\ldots)
        - Translation: \\textbf{...}}\\ldots }}}  (}} followed by \\ldots - extra })

        Should fix by removing the extra }.
        """
        # Simplified test case
        source = r"\textbf{text} more"
        translation = r"\textbf{text}} more"  # Extra }

        result = align_bracket_structure(source, translation)

        # Should remove the extra }
        assert result == r"\textbf{text} more"


# =============================================================================
# Fix Structure Tests (修复结构测试)
# =============================================================================


class TestFixStructure:
    """Tests for fix_bracket_structure function with detailed logs."""

    def test_fix_returns_logs(self):
        """fix_bracket_structure should return (fixed_text, fix_logs)."""
        source = "{A}}B}"
        translation = "{A}B}"

        result, logs = fix_bracket_structure(source, translation)

        assert result == "{A}}B}"
        assert len(logs) > 0

        # Should have a fix log
        fix_logs = [l for l in logs if l.get("type") == "fix"]
        assert len(fix_logs) >= 1
