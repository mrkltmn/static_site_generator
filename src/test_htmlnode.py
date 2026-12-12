import unittest

from htmlnode import HTMLNode, LeafNode, ParentNode


class TestHTMLNode(unittest.TestCase):
    def test_node_one(self):
        node = HTMLNode("<p>", "This is test text", None, None)
        node_text = (
            "tag = <p>\nvalue = This is test text\nchildren = None\nprops = None"
        )
        self.assertEqual(repr(node), node_text)

    def test_node_two(self):
        node = HTMLNode("link", "google", None, {"href": "https://www.google.com"})
        node_text = "tag = link\nvalue = google\nchildren = None\nprops = {'href': 'https://www.google.com'}"
        self.assertEqual(repr(node), node_text)

    def test_node_three(self):
        fake_node_1 = HTMLNode()
        fake_node_2 = HTMLNode()
        node = HTMLNode("<span>", None, [fake_node_1, fake_node_2], None)
        node_text = f"tag = <span>\nvalue = None\nchildren = [{fake_node_1!r}, {fake_node_2!r}]\nprops = None"
        self.assertEqual(repr(node), node_text)


class TestLeafNode(unittest.TestCase):
    def test_leaf_to_html_p(self):
        node = LeafNode("p", "Hello, world!")
        self.assertEqual(node.to_html(), "<p>Hello, world!</p>")

    def test_leaf_to_html_a(self):
        node = LeafNode("a", "Click me!", {"href": "https://www.google.com"})
        self.assertEqual(
            node.to_html(), "<a href='https://www.google.com'>Click me!</a>"
        )


class TestParentNode(unittest.TestCase):
    def test_to_html_with_children(self):
        child_node = LeafNode("span", "child")
        parent_node = ParentNode("div", [child_node])
        self.assertEqual(parent_node.to_html(), "<div><span>child</span></div>")

    def test_to_html_with_grandchildren(self):
        grandchild_node = LeafNode("b", "grandchild")
        child_node = ParentNode("span", [grandchild_node])
        parent_node = ParentNode("div", [child_node])
        self.assertEqual(
            parent_node.to_html(),
            "<div><span><b>grandchild</b></span></div>",
        )

    def test_to_html_with_multiple_children(self):
        node = ParentNode(
            "div",
            [
                LeafNode("b", "first"),
                LeafNode("i", "second"),
            ],
        )

        self.assertEqual(node.to_html(), "<div><b>first</b><i>second</i></div>")

    def test_to_html_with_parent_props(self):
        node = ParentNode(
            "div",
            [
                LeafNode("span", "child"),
            ],
            props={"class": "note"},
        )

        self.assertEqual(node.to_html(), "<div class='note'><span>child</span></div>")

    def test_to_html_with_mixed_text_and_tags(self):
        node = ParentNode(
            "p",
            [
                LeafNode(None, "Hello "),
                LeafNode("b", "world"),
                LeafNode(None, "!"),
            ],
        )

        self.assertEqual(node.to_html(), "<p>Hello <b>world</b>!</p>")


if __name__ == "__main__":
    unittest.main()
