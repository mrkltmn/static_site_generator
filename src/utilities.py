import re

from CONSTANTS import IMAGE_PATTERN, LINK_PATTERN, BlockType, TextType
from htmlnode import LeafNode
from textnode import TextNode


# Helper functions
def split_nodes_delimiter(
    old_nodes: list[TextNode], delimiter: str, text_type: TextType
) -> list[TextNode]:
    split_nodes: list[TextNode] = []
    for node in old_nodes:
        if node.text_type is not TextType.TEXT:
            split_nodes.append(node)
            continue

        text = node.text
        split_text = text.split(delimiter)

        if len(split_text) % 2 == 0:
            raise Exception(  # noqa: TRY002
                f"Markdown is malformed, a relevant delimiter does not have a closing delimiter in node: {node!r}"
            )

        for index, text in enumerate(split_text):
            if text == "":
                continue
            piece_type = TextType.TEXT if index % 2 == 0 else text_type
            split_nodes.append(TextNode(text, piece_type))

    return split_nodes


def split_nodes_image(old_nodes: list[TextNode]) -> list[TextNode]:
    new_nodes = []
    for node in old_nodes:
        # Check to make sure that this is an text type node
        if node.text_type is not TextType.TEXT:
            new_nodes.append(node)
            continue

        # Set the cursor to zero. The cursor moves through the string for the later slice operation.
        cursor = 0
        text = node.text
        # This regex match finds all matches and creates an iterator of those matches.
        matches = re.finditer(IMAGE_PATTERN, text)
        # This loop goes through each match pulling the language before the match (via a slice) the match itself split into an alt_text and a url group, and then moves the cursor to the end of the match
        for match in matches:
            if text[cursor : match.start()]:
                new_nodes.append(TextNode(text[cursor : match.start()], TextType.TEXT))
            alt_text, url = match.groups()
            new_nodes.append(TextNode(alt_text, TextType.IMAGE, url))
            cursor = match.end()

        # Catches any text hanging out at the back of the node
        remaining = text[cursor:]
        if remaining:
            new_nodes.append(TextNode(remaining, TextType.TEXT))

    return new_nodes


def split_nodes_link(old_nodes: list[TextNode]) -> list[TextNode]:
    new_nodes = []
    for node in old_nodes:
        # Check to make sure that this is an text type node
        if node.text_type is not TextType.TEXT:
            new_nodes.append(node)
            continue

        # Set the cursor to zero. The cursor moves through the string for the later slice operation.
        cursor = 0
        text = node.text
        # This regex match finds all matches and creates an iterator of those matches.
        matches = re.finditer(LINK_PATTERN, text)
        # This loop goes through each match pulling the language before the match (via a slice) the match itself split into an link_text and a url group, and then moves the cursor to the end of the match
        for match in matches:
            if text[cursor : match.start()]:
                new_nodes.append(TextNode(text[cursor : match.start()], TextType.TEXT))
            link_text, url = match.groups()
            new_nodes.append(TextNode(link_text, TextType.LINK, url))
            cursor = match.end()

        # Catches any text hanging out at the back of the node
        remaining = text[cursor:]
        if remaining:
            new_nodes.append(TextNode(remaining, TextType.TEXT))

    return new_nodes


def extract_markdown_images(text: str) -> list[tuple]:
    matches = re.findall(IMAGE_PATTERN, text)
    return matches


def extract_markdown_links(text: str) -> list[tuple]:
    matches = re.findall(LINK_PATTERN, text)
    return matches


# Move on to handling raw markdown


def markdown_to_blocks(markdown) -> list[str]:
    raw_block_list = markdown.split("\n\n")

    for index, block in enumerate(raw_block_list):
        raw_block_list[index] = block.strip()

    clean_block_list = []

    for block in raw_block_list:
        if block:
            clean_block_list.append(block)

    return clean_block_list


def text_to_text_nodes(text: str) -> list[TextNode]:
    raw_text = text
    node_list = [TextNode(raw_text, TextType.TEXT)]

    node_list = split_nodes_delimiter(node_list, "`", TextType.CODE)
    node_list = split_nodes_image(node_list)
    node_list = split_nodes_link(node_list)
    node_list = split_nodes_delimiter(node_list, "**", TextType.BOLD)
    node_list = split_nodes_delimiter(node_list, "_", TextType.ITALIC)

    return node_list


def block_to_block_type(block: str) -> BlockType:

    if re.match(r"\d+\. ", block):
        return BlockType.ORDERED_LIST
    elif block.startswith("- "):
        return BlockType.UNORDERED_LIST
    elif block.startswith("> "):
        return BlockType.QUOTE
    elif re.match(r"^```", block):
        return BlockType.CODE
    elif re.match(r"^#{1,6} ", block):
        return BlockType.HEADING
    else:
        return BlockType.PARAGRAPH


# Translating to HTML Nodes


def text_node_to_html_node(text_node: TextNode) -> LeafNode:

    match text_node.text_type:
        case TextType.TEXT:
            return LeafNode(None, text_node.text)
        case TextType.BOLD:
            return LeafNode("b", text_node.text)
        case TextType.ITALIC:
            return LeafNode("i", text_node.text)
        case TextType.CODE:
            return LeafNode("code", text_node.text)
        case TextType.LINK:
            if not text_node.url:
                raise ValueError("Missing URL for link")
            return LeafNode("a", text_node.text, {"href": text_node.url})
        case TextType.IMAGE:
            if not text_node.url:
                raise ValueError("Missing URL for image")
            return LeafNode("img", "", {"src": text_node.url, "alt": text_node.text})
        case _:
            raise ValueError(
                "Not a proper tag or tag is not recognized by the available enum values"
            )
