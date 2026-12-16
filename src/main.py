from pathlib import Path

from CONSTANTS import PUBLIC_PATH, STATIC_PATH
from utilities import copy_static_to_public, generate_page, generate_pages_recursive


def main():
    copy_static_to_public(STATIC_PATH, PUBLIC_PATH)
    content = "content"
    template = "template.html"
    destination = "public"

    generate_pages_recursive(content, template, destination)


main()
