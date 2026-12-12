class HTMLNode:
    def __init__(
        self,
        tag: str | None = None,
        value: str | None = None,
        children: list["HTMLNode"] | None = None,
        props: dict[str, str] | None = None,
    ) -> None:
        self.tag: str | None = tag
        self.value: str | None = value
        self.children: list[HTMLNode] | None = children
        self.props: dict[str, str] | None = props

    def to_html(self):
        raise NotImplementedError

    def props_to_html(self):
        if not self.props:
            return ""

        props_str: str = ""
        for key, value in self.props.items():
            props_str += f" {key}='{value}'"

        return props_str

    def __repr__(self):
        return f"tag = {self.tag}\nvalue = {self.value}\nchildren = {self.children}\nprops = {self.props}"


class LeafNode(HTMLNode):
    def __init__(
        self, tag: str | None, value: str, props: dict[str, str] | None = None
    ):
        super().__init__(tag=tag, value=value, children=None, props=props)

    def to_html(self) -> str:
        if self.value is None:
            raise ValueError("The LeafNode is missing a value")

        if not self.tag:
            return self.value

        if self.props:
            return f"<{self.tag}{self.props_to_html()}>{self.value}</{self.tag}>"

        return f"<{self.tag}>{self.value}</{self.tag}>"

    def __repr__(self):
        return f"tag = {self.tag}\nvalue = {self.value}\nprops = {self.props}"


class ParentNode(HTMLNode):
    def __init__(
        self, tag: str, children: list[HTMLNode], props: dict[str, str] | None = None
    ):
        super().__init__(tag=tag, value=None, children=children, props=props)

    def to_html(self) -> str:

        if not self.tag:
            raise ValueError("No Tag provided")

        if not self.children:
            raise ValueError("No list of children nodes provided")

        output = f"<{self.tag}"

        if self.props:
            output += f"{self.props_to_html()}"

        output += ">"

        for child in self.children:
            output += child.to_html()

        output += f"</{self.tag}>"

        return output
