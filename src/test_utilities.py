import unittest

from textnode import TextNode, TextType
from utilities import (
    extract_markdown_images,
    extract_markdown_links,
    split_nodes_delimiter,
    split_nodes_image,
    split_nodes_link,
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
