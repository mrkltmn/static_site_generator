import sys
from pathlib import Path

from CONSTANTS import PUBLIC_PATH, STATIC_PATH
from utilities import copy_static_to_public, generate_pages_recursive


def main():
    basepath = sys.argv[1] if len(sys.argv) > 1 else "/"

    copy_static_to_public(STATIC_PATH, PUBLIC_PATH)
    content = "content"
    template = "template.html"
    destination = "docs"

    generate_pages_recursive(content, template, destination, basepath)


main()
