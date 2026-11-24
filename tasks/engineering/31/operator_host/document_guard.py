"""Declarative native document guard; no task answers or scientific thresholds."""
import base64
import json
from pathlib import Path, PurePosixPath
import re
import stat
import xml.etree.ElementTree as ET
import zipfile


class CandidateContractError(ValueError):
    def __str__(self):
        return "CANDIDATE_CONTRACT: " + super().__str__()


def validate_fcstd(path):
    """Reject executable serialization before any FreeCAD document restore."""
    path = Path(path)
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 64 * 1024**2:
            raise CandidateContractError("missing/oversized/nonregular native CAD")
        with zipfile.ZipFile(path) as archive:
            members = archive.infolist()
            if len(members) > 512 or sum(m.file_size for m in members) > 128 * 1024**2:
                raise CandidateContractError("native CAD archive resource envelope")
            names = set()
            for member in members:
                name = PurePosixPath(member.filename)
                mode = stat.S_IFMT(member.external_attr >> 16)
                if (name.is_absolute() or ".." in name.parts or "\\" in member.filename
                        or len(member.filename) > 240 or member.filename in names
                        or mode not in (0, stat.S_IFREG, stat.S_IFDIR)
                        or member.file_size > 64 * 1024**2 or member.flag_bits & 1
                        or member.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}):
                    raise CandidateContractError("unsafe native CAD archive member")
                names.add(member.filename)
                if name.suffix.lower() in {".py", ".pyc", ".pyo", ".fcmacro", ".so", ".dll", ".dylib"}:
                    raise CandidateContractError("executable embedded CAD resource")
                if name.suffix.lower() != ".xml":
                    # Check the actual compressed stream and CRC before the
                    # C++ document reader touches it; never trust ZIP metadata
                    # or allocate an entire large shape in the root guardian.
                    count = 0
                    with archive.open(member) as source:
                        while True:
                            chunk = source.read(65536)
                            if not chunk:
                                break
                            count += len(chunk)
                            if count > 64 * 1024**2:
                                raise CandidateContractError("native CAD member decompression envelope")
                    continue
                if member.file_size > 2 * 1024**2:
                    raise CandidateContractError("oversized native CAD XML")
                raw = archive.read(member)
                if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
                    raise CandidateContractError("native CAD XML entity declarations forbidden")
                root = ET.fromstring(raw)
                for element in root.iter():
                    type_name = element.get("type", "")
                    if "python" in type_name.lower() and type_name not in {
                            "App::FeaturePython", "App::PropertyPythonObject"}:
                        raise CandidateContractError("executable Python CAD type")
                    if element.tag.rsplit("}", 1)[-1] == "Python":
                        # The protected source's FeaturePython has a null proxy.
                        # Never deserialize candidate non-null/pickled proxies.
                        if (set(element.attrib) != {"json", "encoded", "value"}
                                or element.get("json") != "yes" or element.get("encoded") not in {"yes", "no"}):
                            raise CandidateContractError("non-JSON Python CAD serialization")
                        value = element.get("value", "")
                        if element.get("encoded") == "yes":
                            value = base64.b64decode(value, validate=True).decode("utf-8")
                        if json.loads(value) is not None:
                            raise CandidateContractError("non-null Python CAD proxy")
                    if type_name == "App::PropertyPythonObject" and (len(element) != 1 or element[0].tag != "Python"):
                        raise CandidateContractError("missing explicit null Python CAD proxy")
            if "Document.xml" not in names:
                raise CandidateContractError("native CAD Document.xml absent")
    except (zipfile.BadZipFile, ET.ParseError, UnicodeError, ValueError, OSError) as exc:
        if isinstance(exc, CandidateContractError):
            raise
        raise CandidateContractError("invalid declarative FCStd: " + str(exc)) from exc


def validate_ods(path):
    """Reject executable/external ODF content before native Calc loading."""
    path = Path(path)
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size >= 20_000_000:
            raise CandidateContractError("missing/oversized/nonregular ODS")
        with zipfile.ZipFile(path) as archive:
            members = archive.infolist()
            if len(members) > 512 or sum(m.file_size for m in members) >= 20_000_000:
                raise CandidateContractError("ODS package expansion envelope")
            names = set()
            for member in members:
                name = PurePosixPath(member.filename)
                mode = stat.S_IFMT(member.external_attr >> 16)
                parts = {x.lower() for x in name.parts}
                if (name.is_absolute() or ".." in name.parts or "\\" in member.filename
                        or member.filename in names or len(member.filename) > 240
                        or mode not in (0, stat.S_IFREG, stat.S_IFDIR)
                        or member.flag_bits & 1
                        or member.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}):
                    raise CandidateContractError("unsafe ODS package member")
                names.add(member.filename)
                if parts & {"scripts", "basic", "dialogs"} or name.suffix.lower() in {
                        ".py", ".pyc", ".js", ".vbs", ".bas", ".xba", ".xlb", ".so", ".dll", ".dylib"}:
                    raise CandidateContractError("ODS executable macro/script content")
                data = archive.read(member)
                if len(data) != member.file_size:
                    raise CandidateContractError("ODS member size/CRC differs")
                if name.suffix.lower() != ".xml":
                    continue
                if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
                    raise CandidateContractError("ODS XML entities forbidden")
                root = ET.fromstring(data)
                pending = [(root, 0)]
                while pending:
                    element, depth = pending.pop()
                    if depth > 128:
                        raise CandidateContractError("ODS XML depth envelope")
                    pending.extend((child, depth + 1) for child in element)
                    local = element.tag.rsplit("}", 1)[-1].lower()
                    if local in {"script", "script-data", "event-listener", "database-source-sql",
                                 "database-source-query", "database-source-table", "dde-link", "dde-source",
                                 "source-service", "table-source", "object", "object-ole", "binary-data"}:
                        raise CandidateContractError("ODS executable or external connection element")
                    if local in {"scripts", "event-listeners"} and (len(element) or (element.text or "").strip()):
                        raise CandidateContractError("ODS script/event listener payload")
                    for key, value in element.attrib.items():
                        attr = key.rsplit("}", 1)[-1].lower()
                        if "xmlns:script:" in key or key.startswith("{urn:oasis:names:tc:opendocument:xmlns:script:"):
                            raise CandidateContractError("ODS macro event attribute")
                        if attr == "href" and value and not value.startswith("#"):
                            # Internal image/package references are allowed. No
                            # external URI, filesystem traversal or encoded URI.
                            target = PurePosixPath(value)
                            if (target.is_absolute() or ".." in target.parts or "%" in value
                                    or ":" in value or value.lstrip("./") not in archive.namelist()):
                                raise CandidateContractError("ODS external resource reference")
                        if attr == "formula":
                            expression = re.sub(r"^of:", "", value, flags=re.I)
                            if re.search(r"[^0-9A-Za-z_\[\].$+*/^=():;, <>&%!\-]", expression):
                                raise CandidateContractError("ODS non-declarative formula syntax")
                            functions = re.findall(r"([A-Za-z_][A-Za-z0-9_.]*)\s*\(", expression)
                            allowed = {"SUM", "ROUND", "MIN", "MAX", "ABS", "AVERAGE", "IF", "AND", "OR",
                                       "NOT", "COUNT", "POWER", "SQRT", "CEILING", "FLOOR"}
                            if any(function.upper() not in allowed for function in functions):
                                raise CandidateContractError("ODS external/script formula function")
                        if attr in {"number-rows-repeated", "number-columns-repeated"}:
                            bound = 1048576 if "rows" in attr else 16384
                            if not value.isdecimal() or not 1 <= int(value) <= bound:
                                raise CandidateContractError("ODS repeated cell geometry envelope")
            if "content.xml" not in names or "mimetype" not in names:
                raise CandidateContractError("ODS core package members absent")
            if archive.read("mimetype") != b"application/vnd.oasis.opendocument.spreadsheet":
                raise CandidateContractError("ODS spreadsheet MIME identity")
    except (zipfile.BadZipFile, ET.ParseError, UnicodeError, ValueError, OSError) as exc:
        if isinstance(exc, CandidateContractError):
            raise
        raise CandidateContractError("invalid declarative ODS: " + str(exc)) from exc

