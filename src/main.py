from multiprocessing import Value

from textnode import TextNode, TextType


def main():
    test_node = TextNode(
        "This is some anchor text", TextType.LINKS, url="https://www.boot.dev"
    )

    print(test_node)


main()
