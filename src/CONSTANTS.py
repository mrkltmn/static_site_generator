from enum import Enum


class TextType(Enum):
    TEXT = "plain text"
    BOLD = "bold text"
    ITALIC = "italic text"
    CODE = "code text"
    LINK = "links"
    IMAGE = "images"


class BlockType(Enum):
    PARAGRAPH = "paragraph"
    HEADING = "heading"
    CODE = "code"
    QUOTE = "quote"
    UNORDERED_LIST = "unordered list"
    ORDERED_LIST = "ordered list"


LINK_PATTERN = r"(?<!!)\[([^\]]*)\]\((https?:\/\/[^\s)]+|\/[^\s)]*)\)"

IMAGE_PATTERN = r"!\[([^\]]*)\]\(((?:https?://|/)[^\s)]+)\)"

PUBLIC_PATH = "/Users/maltman/Coding/StaticSiteGenerator/public"

STATIC_PATH = "/Users/maltman/Coding/StaticSiteGenerator/static"
