from multiprocessing import Value

from CONSTANTS import PUBLIC_PATH, STATIC_PATH, TextType
from textnode import TextNode
from utilities import copy_static_to_public


def main():
    copy_static_to_public(STATIC_PATH, PUBLIC_PATH)


main()
