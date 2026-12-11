import unittest

from htmlnode import HTMLNode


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
        node_text = f"tag = <span>\nvalue = None\nchildren = [{repr(fake_node_1)}, {repr(fake_node_2)}]\nprops = None"
        self.assertEqual(repr(node), node_text)


if __name__ == "__main__":
    unittest.main()
