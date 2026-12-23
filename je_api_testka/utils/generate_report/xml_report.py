from threading import Lock
from typing import Tuple

from defusedxml.minidom import parseString

from je_api_testka.utils.generate_report.json_report import generate_json
from je_api_testka.utils.generate_report.report_path import report_path
from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.xml.change_xml_structure.change_xml_structure import dict_to_elements_tree

# 確保多執行緒寫檔安全 / Ensures thread-safe file writing
_write_lock = Lock()


def generate_xml() -> Tuple[str, str]:
    """
    The test record as XML text.

    :return: one text for passed and one for failed requests.
    """
    apitestka_logger.info("xml_report.py generate_xml")

    # 從 JSON 報告生成成功與失敗的字典
    # Generate success and failure dictionaries from JSON report
    success_dict, failure_dict = generate_json()

    # 包裝成 xml_data 根節點
    # Wrap into xml_data root node
    success_dict = {"xml_data": success_dict}
    failure_dict = {"xml_data": failure_dict}

    # 將 dict 轉換為 XML 結構字串
    # Convert dict to XML structure string
    success_json_to_xml = dict_to_elements_tree(success_dict)
    failure_json_to_xml = dict_to_elements_tree(failure_dict)

    return success_json_to_xml, failure_json_to_xml


def generate_xml_report(xml_file_name: str = "default_name") -> None:
    """
    Write the test record to ``NAME_success.xml`` and ``NAME_failure.xml``.

    :param xml_file_name: path without the endings; the folder must exist.
    :raises OSError: when a file cannot be written.
    """
    apitestka_logger.info(f"xml_report.py generate_xml_report xml_file_name: {xml_file_name}")

    # 取得成功與失敗的 XML 字串
    # Get success and failure XML strings
    success_xml, failure_xml = generate_xml()

    for suffix, xml_text in (("_failure.xml", failure_xml), ("_success.xml", success_xml)):
        # 使用 minidom 美化 XML 格式 / Use minidom to pretty-print XML
        pretty = parseString(xml_text).toprettyxml()
        with _write_lock, open(report_path(xml_file_name + suffix), "w", encoding="utf-8") as file_to_write:
            file_to_write.write(pretty)
