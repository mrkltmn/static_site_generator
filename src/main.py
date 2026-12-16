from pathlib import Path

from CONSTANTS import PUBLIC_PATH, STATIC_PATH
from utilities import copy_static_to_public, generate_page


def main():
    copy_static_to_public(STATIC_PATH, PUBLIC_PATH)
    content = "content/index.md"
    template = "template.html"
    destination = "public/index.html"

    generate_page(content, template, destination)


main()
