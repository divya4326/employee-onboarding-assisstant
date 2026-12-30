
import csv
import json
import re
import tempfile

from pathlib import Path

import yaml

from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from openpyxl import load_workbook
from pptx import Presentation
from pypdf import PdfReader
from git import Repo

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import (
    DOCUMENT_DIR,
    GITHUB_REPO_URL,
    GITHUB_BRANCH,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    MAX_FILE_SIZE,
    MAX_GITHUB_FILE_SIZE
)

from core.vectorstore import create_vectorstore


# Supported file formats
SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".md",
    ".log",
    ".csv",
    ".xlsx",
    ".pptx",
    ".html",
    ".htm",
    ".json",
    ".xml",
    ".yaml",
    ".yml",
    ".py",
    ".js",
    ".ts",
    ".jsx",
    ".tsx",
    ".java",
    ".c",
    ".cpp",
    ".h",
    ".css",
    ".sql",
    ".sh",
    ".go",
    ".rs",
    ".ipynb"
}


# Folders to skip when reading GitHub
SKIP_DIRECTORIES = {
    ".git",
    "node_modules",
    "venv",
    ".venv",
    "__pycache__",
    "dist",
    "build"
}


def clean_text(text):
    """Clean extracted text."""

    text = str(text)

    text = text.replace("\x00", " ")

    text = re.sub(
        r"[ \t]+",
        " ",
        text
    )

    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text
    )

    return text.strip()


def read_text_file(path):

    return path.read_text(
        encoding="utf-8",
        errors="ignore"
    )


def load_single_file(file_path, source, source_type):
    """Extract text from one supported file."""

    path = Path(file_path)

    extension = path.suffix.lower()

    documents = []

    if extension not in SUPPORTED_EXTENSIONS:
        return documents

    try:

        # PDF
        if extension == ".pdf":

            reader = PdfReader(str(path))

            for page_number, page in enumerate(
                reader.pages,
                start=1
            ):

                text = page.extract_text() or ""

                if text.strip():

                    documents.append(
                        Document(
                            page_content=text,
                            metadata={
                                "page": page_number
                            }
                        )
                    )

        # DOCX
        elif extension == ".docx":

            doc = DocxDocument(str(path))

            paragraphs = [
                paragraph.text
                for paragraph in doc.paragraphs
                if paragraph.text.strip()
            ]

            table_text = []

            for table in doc.tables:

                for row in table.rows:

                    row_text = " | ".join(
                        cell.text for cell in row.cells
                    )

                    table_text.append(row_text)

            text = "\n".join(
                paragraphs + table_text
            )

            if text.strip():

                documents.append(
                    Document(page_content=text)
                )

        # CSV
        elif extension == ".csv":

            with open(
                path,
                "r",
                encoding="utf-8-sig",
                errors="ignore",
                newline=""
            ) as file:

                rows = list(csv.reader(file))

            if rows:

                headers = rows[0]

                for row_number, row in enumerate(
                    rows[1:],
                    start=2
                ):

                    values = []

                    for index, value in enumerate(row):

                        if index < len(headers) and value.strip():

                            values.append(
                                f"{headers[index]}: {value}"
                            )

                    text = "\n".join(values)

                    if text.strip():

                        documents.append(
                            Document(
                                page_content=text,
                                metadata={
                                    "row": row_number
                                }
                            )
                        )

        # XLSX
        elif extension == ".xlsx":

            workbook = load_workbook(
                path,
                read_only=True,
                data_only=True
            )

            for sheet in workbook.worksheets:

                rows = []

                for row in sheet.iter_rows(
                    values_only=True
                ):

                    values = [
                        str(value)
                        for value in row
                        if value is not None
                    ]

                    if values:
                        rows.append(" | ".join(values))

                text = "\n".join(rows)

                if text.strip():

                    documents.append(
                        Document(
                            page_content=text,
                            metadata={
                                "sheet": sheet.title
                            }
                        )
                    )

            workbook.close()

        # PPTX
        elif extension == ".pptx":

            presentation = Presentation(str(path))

            for slide_number, slide in enumerate(
                presentation.slides,
                start=1
            ):

                slide_text = []

                for shape in slide.shapes:

                    if shape.has_text_frame:
                        slide_text.append(shape.text)

                    if shape.has_table:

                        for row in shape.table.rows:

                            slide_text.append(
                                " | ".join(
                                    cell.text
                                    for cell in row.cells
                                )
                            )

                text = "\n".join(slide_text)

                if text.strip():

                    documents.append(
                        Document(
                            page_content=text,
                            metadata={
                                "slide": slide_number
                            }
                        )
                    )

        # HTML
        elif extension in [".html", ".htm"]:

            html = read_text_file(path)

            soup = BeautifulSoup(
                html,
                "html.parser"
            )

            for tag in soup(
                ["script", "style", "noscript"]
            ):
                tag.decompose()

            text = soup.get_text(
                separator="\n"
            )

            if text.strip():
                documents.append(
                    Document(page_content=text)
                )

        # JSON
        elif extension == ".json":

            data = json.loads(read_text_file(path))

            text = json.dumps(
                data,
                indent=2,
                ensure_ascii=False
            )

            documents.append(
                Document(page_content=text)
            )

        # XML
        elif extension == ".xml":

            xml = read_text_file(path)

            soup = BeautifulSoup(
                xml,
                "xml"
            )

            text = soup.get_text(
                separator="\n"
            )

            if text.strip():
                documents.append(
                    Document(page_content=text)
                )

        # YAML
        elif extension in [".yaml", ".yml"]:

            data = yaml.safe_load(
                read_text_file(path)
            )

            text = json.dumps(
                data,
                indent=2,
                ensure_ascii=False
            )

            if text.strip():
                documents.append(
                    Document(page_content=text)
                )

        # Jupyter Notebook
        elif extension == ".ipynb":

            notebook = json.loads(
                read_text_file(path)
            )

            cells = []

            for cell in notebook.get("cells", []):

                cell_text = "".join(
                    cell.get("source", [])
                )

                if cell_text.strip():

                    cells.append(
                        f"Cell type: {cell.get('cell_type', 'unknown')}\n"
                        f"{cell_text}"
                    )

            if cells:
                documents.append(
                    Document(
                        page_content="\n\n".join(cells)
                    )
                )

        # Plain text and source-code files
        elif extension in {
            ".txt", ".md", ".log",
            ".py", ".js", ".ts", ".jsx", ".tsx",
            ".java", ".c", ".cpp", ".h", ".css",
            ".sql", ".sh", ".go", ".rs"
        }:

            text = read_text_file(path)

            if text.strip():
                documents.append(
                    Document(page_content=text)
                )

        # Add source metadata
        for document in documents:

            document.page_content = clean_text(
                document.page_content
            )

            document.metadata.update({
                "source": source,
                "source_type": source_type
            })

        return [
            document
            for document in documents
            if document.page_content
        ]

    except Exception as error:

        print(
            f"Could not read {path.name}: {error}"
        )

        return []


def save_uploaded_files(uploaded_files):
    """Save uploaded files in the documents folder."""

    for uploaded_file in uploaded_files:

        filename = Path(
            uploaded_file.name
        ).name

        extension = Path(filename).suffix.lower()

        if extension not in SUPPORTED_EXTENSIONS:
            continue

        content = uploaded_file.getvalue()

        if len(content) > MAX_FILE_SIZE:
            raise ValueError(
                f"{filename} exceeds the 20 MB file limit."
            )

        destination = DOCUMENT_DIR / filename

        # Replacing a same-named uploaded file updates its contents.
        destination.write_bytes(content)


def load_local_documents():
    """Load all previously uploaded HR documents."""

    all_documents = []

    for path in DOCUMENT_DIR.rglob("*"):

        if not path.is_file():
            continue

        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        documents = load_single_file(
            file_path=path,
            source=f"upload:{path.name}",
            source_type="Uploaded Document"
        )

        all_documents.extend(documents)

    return all_documents


def load_github_documents():
    """Clone and read the configured GitHub repository."""

    all_documents = []

    if "YOUR_USERNAME" in GITHUB_REPO_URL:
        raise ValueError(
            "Please configure your real GitHub URL in config.py."
        )

    with tempfile.TemporaryDirectory() as temp_dir:

        Repo.clone_from(
            GITHUB_REPO_URL,
            temp_dir,
            branch=GITHUB_BRANCH,
            depth=1
        )

        repo_path = Path(temp_dir)

        for path in repo_path.rglob("*"):

            if not path.is_file():
                continue

            relative_path = path.relative_to(repo_path)

            # Ignore unwanted folders
            if any(
                part in SKIP_DIRECTORIES
                for part in relative_path.parts
            ):
                continue

            extension = path.suffix.lower()

            if extension not in SUPPORTED_EXTENSIONS:
                continue

            if path.stat().st_size > MAX_GITHUB_FILE_SIZE:
                print(
                    f"Skipping large GitHub file: {relative_path}"
                )
                continue

            documents = load_single_file(
                file_path=path,
                source=f"github:{relative_path.as_posix()}",
                source_type="GitHub Repository"
            )

            all_documents.extend(documents)

    return all_documents


def build_knowledge_base(uploaded_files=None):
    """Combine GitHub and uploaded documents into one FAISS database."""

    # Save new uploads
    if uploaded_files:
        save_uploaded_files(uploaded_files)

    # Read GitHub repository
    github_documents = load_github_documents()

    # Read uploaded documents
    uploaded_documents = load_local_documents()

    # Combine both sources
    all_documents = (
        github_documents + uploaded_documents
    )

    if not all_documents:

        raise ValueError(
            "No readable documents were found. "
            "Check your GitHub repository and uploaded files."
        )

    # Split documents into chunks
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP
    )

    chunks = splitter.split_documents(
        all_documents
    )

    if not chunks:
        raise ValueError(
            "No document chunks were generated."
        )

    # Create FAISS database
    vectorstore = create_vectorstore(chunks)

    return {
        "github_documents": len(github_documents),
        "uploaded_documents": len(uploaded_documents),
        "total_documents": len(all_documents),
        "total_chunks": len(chunks),
        "vectorstore": vectorstore
    }
