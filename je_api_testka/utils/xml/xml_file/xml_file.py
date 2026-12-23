# _WriterElementTree is used only for write_xml serialization (ElementTree(...).write).
# Parsing is delegated to defusedxml below.
from xml.etree import ElementTree as _WriterElementTree  # nosec B405  # nosemgrep
# Exception type only; all parsing below uses defusedxml, not the stdlib parser.
# nosemgrep: python.lang.security.use-defused-xml.use-defused-xml
from xml.parsers.expat import ExpatError  # nosec B407

from defusedxml import DefusedXmlException, ElementTree, minidom

from je_api_testka.utils.exception.exception_tags import cant_read_xml_error, xml_type_error
from je_api_testka.utils.exception.exceptions import APITesterXMLException, APITesterXMLTypeException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger

# Malformed XML, and XML that defusedxml refuses (entity expansion, external entities, DTDs).
# The old clauses caught APITesterXMLException, which the parser never raises.
_PARSE_ERRORS = (ElementTree.ParseError, DefusedXmlException)


def reformat_xml_file(xml_string: str) -> str:
    """
    Format XML text with indentation.

    :param xml_string: the XML text, not a path.
    :return: the formatted text.
    :raises APITesterXMLException: for malformed XML, or XML that defusedxml refuses (entity expansion, external
        entities, DTDs); the parser's error is the cause.
    """
    try:
        dom = minidom.parseString(xml_string)
    except (ExpatError, DefusedXmlException) as error:
        raise APITesterXMLException(cant_read_xml_error) from error
    return dom.toprettyxml()


class XMLParser:
    """Parses XML from text or from a file."""

    def __init__(self, xml_string: str, xml_type: str = "string"):
        """
        :param xml_string: the XML text, or the path of a file.
        :param xml_type: ``string`` or ``file``.
        """
        apitestka_logger.info(f"Init XMLParser length: {len(xml_string)} xml_type: {xml_type}")
        self.element_tree = _WriterElementTree
        self.tree = None
        self.xml_root = None
        self.xml_from_type = "string"
        self.xml_string = xml_string.strip()

        xml_type = xml_type.lower()
        if xml_type not in ["file", "string"]:
            # 若傳入的 xml_type 非法，拋出例外
            # Raise exception if xml_type is invalid
            raise APITesterXMLTypeException(xml_type_error)

        if xml_type == "string":
            self.xml_parser_from_string()
        else:
            self.xml_parser_from_file()

    def xml_parser_from_string(self, **kwargs):
        """Parse the text and return its root element."""
        apitestka_logger.info(f"XMLParser xml_parser_from_string kwargs: {kwargs}")
        try:
            self.xml_root = ElementTree.fromstring(self.xml_string, **kwargs)
        except _PARSE_ERRORS as error:
            raise APITesterXMLException(f"{cant_read_xml_error}: {error}") from error
        return self.xml_root

    def xml_parser_from_file(self, **kwargs):
        """Parse the file and return its root element."""
        apitestka_logger.info(f"XMLParser xml_parser_from_file kwargs: {kwargs}")
        try:
            self.tree = ElementTree.parse(self.xml_string, **kwargs)
        except (OSError, *_PARSE_ERRORS) as error:
            raise APITesterXMLException(f"{cant_read_xml_error}: {error}") from error
        self.xml_root = self.tree.getroot()
        self.xml_from_type = "file"
        return self.xml_root

    def write_xml(self, write_xml_filename: str, write_content: str):
        """
        Write XML text to a file.

        :param write_xml_filename: path of the file.
        :param write_content: the XML text.
        """
        write_content = write_content.strip()
        content = ElementTree.fromstring(write_content)
        tree = self.element_tree.ElementTree(content)
        tree.write(write_xml_filename, encoding="utf-8")
