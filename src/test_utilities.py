import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from CONSTANTS import BlockType, TextType
from textnode import TextNode
from utilities import (
    block_to_block_type,
    extract_markdown_images,
    extract_markdown_links,
    extract_title,
    markdown_to_blocks,
    markdown_to_html_node,
    split_nodes_delimiter,
    split_nodes_image,
    split_nodes_link,
    text_node_to_html_node,
    text_to_text_nodes,
)


class TestSplitter(unittest.TestCase):
    def test_single_node(self):
        old_nodes = [TextNode("This is a **bold** test.", TextType.TEXT)]
        new_nodes = split_nodes_delimiter(old_nodes, "**", TextType.BOLD)
        result = [
            TextNode("This is a ", TextType.TEXT),
            TextNode("bold", TextType.BOLD),
            TextNode(" test.", TextType.TEXT),
        ]
        self.assertEqual(new_nodes, result)

    def test_multiple_node(self):
        old_nodes = [
            TextNode("This is a **bold** test.", TextType.TEXT),
            TextNode("This is another **bold** test.", TextType.TEXT),
            TextNode("Final **bold** test.", TextType.TEXT),
        ]
        new_nodes = split_nodes_delimiter(old_nodes, "**", TextType.BOLD)
        result = [
            TextNode("This is a ", TextType.TEXT),
            TextNode("bold", TextType.BOLD),
            TextNode(" test.", TextType.TEXT),
            TextNode("This is another ", TextType.TEXT),
            TextNode("bold", TextType.BOLD),
            TextNode(" test.", TextType.TEXT),
            TextNode("Final ", TextType.TEXT),
            TextNode("bold", TextType.BOLD),
            TextNode(" test.", TextType.TEXT),
        ]
        self.assertEqual(new_nodes, result)

    def test_split_nodes_delimiter_bold_then_italic_then_code(self):
        nodes = [
            TextNode(
                "Start with **bold**, then *italic*, then `code`.",
                TextType.TEXT,
            )
        ]

        nodes = split_nodes_delimiter(nodes, "**", TextType.BOLD)
        nodes = split_nodes_delimiter(nodes, "*", TextType.ITALIC)
        nodes = split_nodes_delimiter(nodes, "`", TextType.CODE)

        self.assertEqual(
            nodes,
            [
                TextNode("Start with ", TextType.TEXT),
                TextNode("bold", TextType.BOLD),
                TextNode(", then ", TextType.TEXT),
                TextNode("italic", TextType.ITALIC),
                TextNode(", then ", TextType.TEXT),
                TextNode("code", TextType.CODE),
                TextNode(".", TextType.TEXT),
            ],
        )

    def test_multiple_bold_spans_in_one_node(self):
        nodes = [TextNode("A **one** and **two**.", TextType.TEXT)]

        result = split_nodes_delimiter(nodes, "**", TextType.BOLD)

        self.assertEqual(
            result,
            [
                TextNode("A ", TextType.TEXT),
                TextNode("one", TextType.BOLD),
                TextNode(" and ", TextType.TEXT),
                TextNode("two", TextType.BOLD),
                TextNode(".", TextType.TEXT),
            ],
        )

    def test_identical_text_can_have_different_types(self):
        nodes = [TextNode("same**same**", TextType.TEXT)]

        result = split_nodes_delimiter(nodes, "**", TextType.BOLD)

        self.assertEqual(
            result,
            [
                TextNode("same", TextType.TEXT),
                TextNode("same", TextType.BOLD),
            ],
        )

    def test_preserves_space_between_bold_spans(self):
        nodes = [TextNode("**one** **two**", TextType.TEXT)]

        result = split_nodes_delimiter(nodes, "**", TextType.BOLD)

        self.assertEqual(
            result,
            [
                TextNode("one", TextType.BOLD),
                TextNode(" ", TextType.TEXT),
                TextNode("two", TextType.BOLD),
            ],
        )

    def test_unmatched_delimiter_after_valid_bold_span(self):
        nodes = [TextNode("**valid** and **unfinished", TextType.TEXT)]

        with self.assertRaisesRegex(Exception, "does not have a closing delimiter"):
            split_nodes_delimiter(nodes, "**", TextType.BOLD)

    def test_preserves_code_node_containing_bold_delimiter(self):
        original = TextNode("literal ** marker", TextType.CODE)

        result = split_nodes_delimiter([original], "**", TextType.BOLD)

        self.assertEqual(len(result), 1)
        self.assertIs(result[0], original)


class TestExtractImages(unittest.TestCase):
    def test_extract_markdown_images(self):
        matches = extract_markdown_images(
            "This is text with an ![image](https://i.imgur.com/zjjcJKZ.png)"
        )
        self.assertListEqual([("image", "https://i.imgur.com/zjjcJKZ.png")], matches)

    def test_extract_no_images(self):
        matches = extract_markdown_images(
            "[This is a link and should not appear](https://www.google.com)"
        )
        self.assertEqual([], matches)

    def test_http_image(self):
        matches = extract_markdown_images(
            "This is text with an ![image](http://i.imgur.com/)"
        )
        self.assertListEqual([("image", "http://i.imgur.com/")], matches)


class TestExtractLink(unittest.TestCase):
    def test_extract_no_link(self):
        matches = extract_markdown_links(
            "This is text with an ![image](https://i.imgur.com/zjjcJKZ.png)"
        )
        self.assertListEqual([], matches)

    def test_extract_markdown_link(self):
        matches = extract_markdown_links(
            "[This is a link and should appear](https://www.google.com)"
        )
        self.assertEqual(
            [("This is a link and should appear", "https://www.google.com")], matches
        )


class TestSplitNodesLink(unittest.TestCase):
    def test_preserves_text_before_and_after_link(self):
        text = "Visit [Home](https://example.com) today."

        result = split_nodes_link([TextNode(text, TextType.TEXT)])

        self.assertEqual(
            result,
            [
                TextNode("Visit ", TextType.TEXT),
                TextNode("Home", TextType.LINK, "https://example.com"),
                TextNode(" today.", TextType.TEXT),
            ],
        )

    def test_splits_adjacent_links_without_empty_text_nodes(self):
        text = "[Home](https://example.com)[Docs](https://example.com/docs)"

        result = split_nodes_link([TextNode(text, TextType.TEXT)])

        self.assertEqual(
            result,
            [
                TextNode("Home", TextType.LINK, "https://example.com"),
                TextNode("Docs", TextType.LINK, "https://example.com/docs"),
            ],
        )

    def test_preserves_plain_text_without_links(self):
        nodes = [TextNode("Plain text.", TextType.TEXT)]

        self.assertEqual(split_nodes_link(nodes), nodes)

    def test_preserves_raw_image_syntax(self):
        nodes = [TextNode("![Logo](https://example.com/logo.png)", TextType.TEXT)]

        self.assertEqual(split_nodes_link(nodes), nodes)

    def test_preserves_code_node_containing_link_syntax(self):
        code = TextNode("[Home](https://example.com)", TextType.CODE)

        result = split_nodes_link([code])

        self.assertEqual(len(result), 1)
        self.assertIs(result[0], code)

    def test_preserves_image_node_from_previous_pass(self):
        text = (
            "See ![Logo](https://example.com/logo.png) and [Home](https://example.com)."
        )
        after_images = split_nodes_image([TextNode(text, TextType.TEXT)])

        result = split_nodes_link(after_images)

        self.assertEqual(
            result,
            [
                TextNode("See ", TextType.TEXT),
                TextNode("Logo", TextType.IMAGE, "https://example.com/logo.png"),
                TextNode(" and ", TextType.TEXT),
                TextNode("Home", TextType.LINK, "https://example.com"),
                TextNode(".", TextType.TEXT),
            ],
        )
        self.assertIs(result[1], after_images[1])


class TestSplitNodesImage(unittest.TestCase):
    def test_preserves_text_before_and_after_image(self):
        text = "See ![Logo](https://example.com/logo.png) here."

        result = split_nodes_image([TextNode(text, TextType.TEXT)])

        self.assertEqual(
            result,
            [
                TextNode("See ", TextType.TEXT),
                TextNode("Logo", TextType.IMAGE, "https://example.com/logo.png"),
                TextNode(" here.", TextType.TEXT),
            ],
        )

    def test_preserves_space_between_images(self):
        text = "![Cat](https://example.com/cat.png) ![Dog](https://example.com/dog.png)"

        result = split_nodes_image([TextNode(text, TextType.TEXT)])

        self.assertEqual(
            result,
            [
                TextNode("Cat", TextType.IMAGE, "https://example.com/cat.png"),
                TextNode(" ", TextType.TEXT),
                TextNode("Dog", TextType.IMAGE, "https://example.com/dog.png"),
            ],
        )

    def test_splits_image_with_empty_alt_text(self):
        nodes = [TextNode("![](https://example.com/logo.png)", TextType.TEXT)]

        self.assertEqual(
            split_nodes_image(nodes),
            [TextNode("", TextType.IMAGE, "https://example.com/logo.png")],
        )

    def test_preserves_plain_text_without_images(self):
        nodes = [TextNode("Plain text.", TextType.TEXT)]

        self.assertEqual(split_nodes_image(nodes), nodes)

    def test_preserves_code_node_containing_image_syntax(self):
        code = TextNode("![Logo](https://example.com/logo.png)", TextType.CODE)

        result = split_nodes_image([code])

        self.assertEqual(len(result), 1)
        self.assertIs(result[0], code)

    def test_resets_cursor_for_each_input_node(self):
        nodes = [
            TextNode("First: ![Cat](https://example.com/cat.png)", TextType.TEXT),
            TextNode("Next: ![Dog](https://example.com/dog.png)", TextType.TEXT),
        ]

        result = split_nodes_image(nodes)

        self.assertEqual(
            result,
            [
                TextNode("First: ", TextType.TEXT),
                TextNode("Cat", TextType.IMAGE, "https://example.com/cat.png"),
                TextNode("Next: ", TextType.TEXT),
                TextNode("Dog", TextType.IMAGE, "https://example.com/dog.png"),
            ],
        )


class TestTextToTextNode(unittest.TestCase):
    def test_basic_test(self):
        text = "This is **text** with an _italic_ word and a `code block` and an ![obi wan image](https://i.imgur.com/fJRm4Vk.jpeg) and a [link](https://boot.dev)"

        output = text_to_text_nodes(text)
        intended_result = [
            TextNode("This is ", TextType.TEXT),
            TextNode("text", TextType.BOLD),
            TextNode(" with an ", TextType.TEXT),
            TextNode("italic", TextType.ITALIC),
            TextNode(" word and a ", TextType.TEXT),
            TextNode("code block", TextType.CODE),
            TextNode(" and an ", TextType.TEXT),
            TextNode(
                "obi wan image", TextType.IMAGE, "https://i.imgur.com/fJRm4Vk.jpeg"
            ),
            TextNode(" and a ", TextType.TEXT),
            TextNode("link", TextType.LINK, "https://boot.dev"),
        ]

        self.assertEqual(output, intended_result)

    def test_plain_text_returns_one_node(self):
        text = "Just a sentence with no Markdown."

        self.assertEqual(
            text_to_text_nodes(text),
            [TextNode(text, TextType.TEXT)],
        )

    def test_multiple_bold_spans_with_repeated_text(self):
        text = "same**same** and **again**."

        self.assertEqual(
            text_to_text_nodes(text),
            [
                TextNode("same", TextType.TEXT),
                TextNode("same", TextType.BOLD),
                TextNode(" and ", TextType.TEXT),
                TextNode("again", TextType.BOLD),
                TextNode(".", TextType.TEXT),
            ],
        )

    def test_adjacent_formatted_spans_have_no_empty_text_nodes(self):
        text = "**bold**_italic_`code`"

        self.assertEqual(
            text_to_text_nodes(text),
            [
                TextNode("bold", TextType.BOLD),
                TextNode("italic", TextType.ITALIC),
                TextNode("code", TextType.CODE),
            ],
        )

    def test_interleaved_links_and_images_stay_in_source_order(self):
        text = (
            "[Home](https://example.com) "
            "![Cat](https://example.com/cat.png) "
            "[Docs](https://example.com/docs) "
            "![Dog](https://example.com/dog.png)."
        )

        self.assertEqual(
            text_to_text_nodes(text),
            [
                TextNode("Home", TextType.LINK, "https://example.com"),
                TextNode(" ", TextType.TEXT),
                TextNode("Cat", TextType.IMAGE, "https://example.com/cat.png"),
                TextNode(" ", TextType.TEXT),
                TextNode("Docs", TextType.LINK, "https://example.com/docs"),
                TextNode(" ", TextType.TEXT),
                TextNode("Dog", TextType.IMAGE, "https://example.com/dog.png"),
                TextNode(".", TextType.TEXT),
            ],
        )

    def test_empty_image_alt_text_survives_conversion(self):
        text = "![](https://example.com/logo.png)"

        self.assertEqual(
            text_to_text_nodes(text),
            [TextNode("", TextType.IMAGE, "https://example.com/logo.png")],
        )

    def test_underscore_in_link_url_survives_italic_pass(self):
        text = "Read [the guide](https://example.com/setup_guide) _first_."

        self.assertEqual(
            text_to_text_nodes(text),
            [
                TextNode("Read ", TextType.TEXT),
                TextNode("the guide", TextType.LINK, "https://example.com/setup_guide"),
                TextNode(" ", TextType.TEXT),
                TextNode("first", TextType.ITALIC),
                TextNode(".", TextType.TEXT),
            ],
        )


class TestTextNodeToHTMLNode(unittest.TestCase):
    def test_text(self):
        node = TextNode("This is a text node", TextType.TEXT)
        html_node = text_node_to_html_node(node)
        self.assertEqual(html_node.tag, None)
        self.assertEqual(html_node.value, "This is a text node")

    def test_bold(self):
        node = TextNode("This is a bold node", TextType.BOLD)
        html_node = text_node_to_html_node(node)
        self.assertEqual(html_node.tag, "b")
        self.assertEqual(html_node.value, "This is a bold node")

    def test_italic(self):
        node = TextNode("This is a italic node", TextType.ITALIC)
        html_node = text_node_to_html_node(node)
        self.assertEqual(html_node.tag, "i")
        self.assertEqual(html_node.value, "This is a italic node")

    def test_code(self):
        node = TextNode("This is a code node", TextType.CODE)
        html_node = text_node_to_html_node(node)
        self.assertEqual(html_node.tag, "code")
        self.assertEqual(html_node.value, "This is a code node")

    def test_link(self):
        node = TextNode("This is a link node", TextType.LINK, "https://www.google.com")
        html_node = text_node_to_html_node(node)
        self.assertEqual(html_node.tag, "a")
        self.assertEqual(html_node.value, "This is a link node")
        self.assertEqual(html_node.props, {"href": "https://www.google.com"})

    def test_image(self):
        node = TextNode("This is a image node", TextType.IMAGE, "https://image.com")
        html_node = text_node_to_html_node(node)
        self.assertEqual(html_node.tag, "img")
        self.assertEqual(html_node.value, "")
        self.assertEqual(
            html_node.props, {"src": "https://image.com", "alt": node.text}
        )


class TestMarkdownToBlocks(unittest.TestCase):
    def test_markdown_to_blocks(self):
        md = """
This is **bolded** paragraph

This is another paragraph with _italic_ text and `code` here
This is the same paragraph on a new line

- This is a list
- with items
"""
        blocks = markdown_to_blocks(md)
        self.assertEqual(
            blocks,
            [
                "This is **bolded** paragraph",
                "This is another paragraph with _italic_ text and `code` here\nThis is the same paragraph on a new line",
                "- This is a list\n- with items",
            ],
        )

    def test_markdown_to_blocks_no_double_line_break(self):
        md = """
This is a block of text without
any double line breaks
and should be one string entry
in the list but without any spaces at end
        """

        result = markdown_to_blocks(md)

        goal = [
            "This is a block of text without\nany double line breaks\nand should be one string entry\nin the list but without any spaces at end"
        ]

        self.assertEqual(result, goal)

    def test_markdown_to_blocks_blank_lines_in_raw_md(self):
        md = """
This is **bolded** paragraph


This is another paragraph with _italic_ text and `code` here
This is the same paragraph on a new line


- This is a list
- with items
"""
        blocks = markdown_to_blocks(md)
        self.assertEqual(
            blocks,
            [
                "This is **bolded** paragraph",
                "This is another paragraph with _italic_ text and `code` here\nThis is the same paragraph on a new line",
                "- This is a list\n- with items",
            ],
        )


class TestBlockToBlockType(unittest.TestCase):
    def test_type_of_block(self):
        md = [
            "1. List",
            "- Unordered List",
            "> Quote",
            "``` code",
            "# Heading",
            " paragraph",
        ]

        test_results = []

        for block in md:
            test_results.append(block_to_block_type(block))

        correct = [
            BlockType.ORDERED_LIST,
            BlockType.UNORDERED_LIST,
            BlockType.QUOTE,
            BlockType.CODE,
            BlockType.HEADING,
            BlockType.PARAGRAPH,
        ]

        self.assertEqual(test_results, correct)

    def test_multiple_heading_set(self):
        md = [
            "# Heading 1",
            "## Heading 2",
            "### Heading 3",
            "#### Heading 4",
            "##### Heading 5",
            "###### Heading 6",
            "####### Paragraph",
        ]

        test_results = []

        for block in md:
            test_results.append(block_to_block_type(block))

        correct = [
            BlockType.HEADING,
            BlockType.HEADING,
            BlockType.HEADING,
            BlockType.HEADING,
            BlockType.HEADING,
            BlockType.HEADING,
            BlockType.PARAGRAPH,
        ]

        self.assertEqual(test_results, correct)

    def test_multi_digit_list(self):
        md = [
            "1. One",
            "10. Ten",
            "100. One Hundred",
            "3.14 Paragraph",
            ".env Paragraph",
        ]

        test_results = []

        for block in md:
            test_results.append(block_to_block_type(block))

        correct = [
            BlockType.ORDERED_LIST,
            BlockType.ORDERED_LIST,
            BlockType.ORDERED_LIST,
            BlockType.PARAGRAPH,
            BlockType.PARAGRAPH,
        ]

        self.assertEqual(test_results, correct)


class TestMarkdownToHTMLNode(unittest.TestCase):
    def test_paragraphs(self):
        md = """
This is **bolded** paragraph
text in a p
tag here

This is another paragraph with _italic_ text and `code` here

"""

        node = markdown_to_html_node(md)
        html = node.to_html()
        self.assertEqual(
            html,
            "<div><p>This is <b>bolded</b> paragraph text in a p tag here</p><p>This is another paragraph with <i>italic</i> text and <code>code</code> here</p></div>",
        )

    def test_codeblock(self):
        md = """
```
This is text that _should_ remain
the **same** even with inline stuff
```
"""

        node = markdown_to_html_node(md)
        html = node.to_html()
        self.assertEqual(
            html,
            "<div><pre><code>This is text that _should_ remain\nthe **same** even with inline stuff\n</code></pre></div>",
        )


class TestExtractTitle(unittest.TestCase):
    def setUp(self):
        temp_dir = TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.markdown_path = Path(temp_dir.name) / "index.md"

    def test_extracts_title_without_trailing_newline(self):
        self.markdown_path.write_text("# My site", encoding="utf-8")

        self.assertEqual(extract_title(self.markdown_path), "My site")

    def test_extracts_title_after_leading_blank_line(self):
        self.markdown_path.write_text(
            "\n# My site\n\nSome body text.\n", encoding="utf-8"
        )

        self.assertEqual(extract_title(self.markdown_path), "My site")

    def test_returns_first_h1_and_skips_h2(self):
        self.markdown_path.write_text(
            "## Introduction\n\n# First title\n\n# Second title\n",
            encoding="utf-8",
        )

        self.assertEqual(extract_title(self.markdown_path), "First title")

    def test_raises_when_there_is_no_h1(self):
        self.markdown_path.write_text(
            "## A subheading\n\nSome body text.\n", encoding="utf-8"
        )

        with self.assertRaises(ValueError):
            extract_title(self.markdown_path)
