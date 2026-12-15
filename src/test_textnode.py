import unittest

from CONSTANTS import TextType
from textnode import TextNode


class TestTextNode(unittest.TestCase):
    def test_eq(self):
        node = TextNode("This is a text node", TextType.BOLD)
        node2 = TextNode("This is a text node", TextType.BOLD)
        self.assertEqual(node, node2)

    def test_notEqual_text(self):
        node = TextNode("This is not a text Node", TextType.BOLD)
        node2 = TextNode("This is a text Node", TextType.BOLD)
        self.assertNotEqual(node, node2)

    def test_notEqual_type(self):
        node = TextNode("This is a text Node", TextType.BOLD)
        node2 = TextNode("This is a text Node", TextType.LINK)
        self.assertNotEqual(node, node2)

    def test_notEqual_url(self):
        node = TextNode(
            "This is a text Node", TextType.BOLD, url="https://www.google.com"
        )
        node2 = TextNode(
            "This is a text Node", TextType.BOLD, url="https://www.gogle.com"
        )
        self.assertNotEqual(node, node2)


if __name__ == "__main__":
    unittest.main()
