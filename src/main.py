from multiprocessing import Value

from CONSTANTS import TextType
from textnode import TextNode


def main():
    test_node = TextNode(
        "This is some anchor text", TextType.LINK, url="https://www.boot.dev"
    )

    print(test_node)


main()
