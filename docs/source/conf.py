"""Configuration of the Sphinx documentation: https://www.sphinx-doc.org/en/master/usage/configuration.html"""
import sys
from pathlib import Path

# The API reference is made from the docstrings of this checkout.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

project = "APITestka"
author = "JE-Chen"
project_copyright = "2020-2026, JE-Chen"
language = "en"

extensions = ["sphinx.ext.autodoc"]
autodoc_member_order = "bysource"
python_maximum_signature_line_length = 80
add_module_names = False

html_theme = "sphinx_rtd_theme"
html_title = "APITestka"
html_static_path = ["_static"]
html_css_files = ["guide.css"]
