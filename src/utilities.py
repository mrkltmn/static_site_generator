import re
import shutil
from pathlib import Path
from ssl import ALERT_DESCRIPTION_DECOMPRESSION_FAILURE

from CONSTANTS import IMAGE_PATTERN, LINK_PATTERN, BlockType, TextType
from htmlnode import LeafNode, ParentNode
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


# Handling raw markdown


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


def block_clean_list_quote(text: str, prefix: str) -> list[TextNode]:
    bullet = re.match(prefix, text)
    adjusted_text = text
    if bullet:
        adjusted_text = text.removeprefix(bullet.group(0))

    text_nodes = text_to_text_nodes(adjusted_text)
    return text_nodes


def block_to_block_node(block: str, block_type: BlockType) -> ParentNode:

    match block_type:
        case BlockType.ORDERED_LIST:
            text_list = block.split("\n")
            full_list_child_nodes = []
            for text in text_list:
                text_nodes = block_clean_list_quote(text, r"\d+\. ")
                if not text_nodes:
                    continue
                line_child_nodes = []
                for node in text_nodes:
                    line_child_nodes.append(text_node_to_html_node(node))

                full_list_child_nodes.append(ParentNode("li", line_child_nodes))

            return ParentNode("ol", full_list_child_nodes)

        case BlockType.UNORDERED_LIST:
            text_list = block.split("\n")
            full_list_child_nodes = []
            for text in text_list:
                line_child_nodes = []
                text_nodes = block_clean_list_quote(text, r"- ")
                if not text_nodes:
                    continue
                for node in text_nodes:
                    line_child_nodes.append(text_node_to_html_node(node))

                full_list_child_nodes.append(ParentNode("li", line_child_nodes))

            return ParentNode("ul", full_list_child_nodes)

        case BlockType.QUOTE:
            quote_lines = [
                re.sub(r"^> ?", "", line).strip() for line in block.splitlines()
            ]
            quote_text = " ".join(line for line in quote_lines if line)
            return ParentNode(
                "blockquote",
                [
                    text_node_to_html_node(node)
                    for node in text_to_text_nodes(quote_text)
                ],
            )

        case BlockType.HEADING:
            full_list_child_nodes = []

            # Count number of # symbols to determine heading level
            prefix = re.match(r"^#{1,6} ", block)
            if prefix:
                count = prefix.group(0).count("#")
            else:
                raise Exception("Heading Markdown is Malformed")

            clean_text = block[prefix.end() :]
            text_nodes = text_to_text_nodes(clean_text)

            for node in text_nodes:
                full_list_child_nodes.append(text_node_to_html_node(node))

            return ParentNode(f"h{count}", full_list_child_nodes)

        case BlockType.CODE:
            front_backticks = re.match(r"(`{3}\n)", block)
            end_backticks = re.search(r"(?<=\n)`{3}\Z", block)

            if front_backticks and end_backticks:
                text = block[front_backticks.end() : end_backticks.start()]
            else:
                raise Exception("Missing backticks at either front or end of code")

            node = TextNode(text, TextType.CODE)
            node = text_node_to_html_node(node)

            return ParentNode("pre", [node])

        case _:
            full_list_child_nodes = []
            updated_block = block.replace("\n", " ")
            text_nodes = text_to_text_nodes(updated_block)
            for node in text_nodes:
                full_list_child_nodes.append(text_node_to_html_node(node))

            return ParentNode("p", full_list_child_nodes)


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


def markdown_to_html_node(md: str) -> ParentNode:
    # Create ultimate parent node that will be a <div>
    children_list = []
    md_blocks = markdown_to_blocks(md)
    for block in md_blocks:
        block_type = block_to_block_type(block)
        block_node = block_to_block_node(block, block_type)

        children_list.append(block_node)

    div_node = ParentNode("div", children_list)

    return div_node


# File manipulation helper functions


def copy_static_to_public(
    source_path: str | Path, destination_path: str | Path
) -> None:
    source = Path(source_path).absolute()
    destination = Path(destination_path).absolute()

    if not source.exists():
        raise ValueError("Source path does not exist. Please create static directory.")

    if destination.exists():
        shutil.rmtree(destination)

    destination.mkdir()

    source_files = source.iterdir()

    for item in source_files:
        if item.is_file():
            file_name = item.name
            copied_file_name = destination.joinpath(file_name)
            shutil.copy(item, copied_file_name)
        elif item.is_dir():
            new_destination = destination.joinpath(item.name)
            copy_static_to_public(item, new_destination)


def extract_title(markdown: Path) -> str:

    with open(markdown) as file:
        file_text = file.read()
        pattern = r"^# (.+)$"
        match = re.search(pattern, file_text, flags=re.MULTILINE)
        if match:
            title: str = match.group(1)
        else:
            raise ValueError("No Title Heading")

    return title


def generate_page(
    from_path: str | Path,
    template_path: str | Path,
    dest_path: str | Path,
    base_path: str = "/",
) -> None:

    print(f"Generating page from {from_path} to {dest_path} using {template_path}")

    from_absolute = Path(from_path).absolute()
    template_absolute = Path(template_path).absolute()
    dest_absolute = Path(dest_path).absolute()

    with open(from_absolute) as f:
        source = f.read()

    with open(template_absolute) as t:
        template = t.read()

    html = markdown_to_html_node(source).to_html()
    title = extract_title(from_absolute)

    to_write = (
        template.replace("{{ Title }}", title)
        .replace("{{ Content }}", html)
        .replace('href="/', f'href="{base_path}')
        .replace('src="/', f'src="{base_path}')
        .replace("href='/", f"href='{base_path}")
        .replace("src='/", f"src='{base_path}")
    )

    dest_absolute.write_text(to_write, encoding="utf-8")


def generate_pages_recursive(
    dir_path_content: str | Path,
    template_path: str | Path,
    dest_dir_path: str | Path,
    base_path: str = "/",
) -> None:
    source = Path(dir_path_content).absolute()
    destination = Path(dest_dir_path).absolute()

    if not source.exists():
        raise ValueError("Source path does not exist. Please create static directory.")

    if not destination.exists():
        destination.mkdir()

    source_files = source.iterdir()

    for item in source_files:
        if item.is_file() and item.suffix == ".md":
            destination_file_name = (destination / item.name).with_suffix(".html")
            generate_page(item, template_path, destination_file_name, base_path)
        elif item.is_dir():
            new_destination = destination.joinpath(item.name)
            generate_pages_recursive(item, template_path, new_destination, base_path)
