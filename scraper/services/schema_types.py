import hashlib
import re
from datetime import date, datetime
from decimal import Decimal

from dateutil import parser as date_parser


class Column:
    type_name = "string"
    es_type = "keyword"

    def __init__(self, name, index=True, doc=None, key=False, default=None, **options):
        self.name = name
        self.index = index
        self.doc = doc
        self.key = key
        self.default = default
        self.options = options

    def coerce(self, value):
        return value

    def to_mapping(self):
        mapping = {"type": self.es_type}
        if not self.index:
            mapping["index"] = False
        return mapping

    def to_dict(self):
        data = {"name": self.name, "type": self.type_name}
        if not self.index:
            data["index"] = False
        if self.doc:
            data["doc"] = self.doc
        if self.key:
            data["key"] = True
        if self.default is not None:
            data["default"] = self.default
        data.update(self.options)
        return data

    def __repr__(self):
        return f"<{type(self).__name__} {self.name}>"


class String(Column):
    type_name = "string"
    es_type = "keyword"

    def coerce(self, value):
        if value is None:
            return None
        return str(value).strip()


class Text(String):
    type_name = "text"
    es_type = "text"


class Keyword(String):
    type_name = "keyword"
    es_type = "keyword"


class Number(Column):
    type_name = "number"
    es_type = "float"
    pattern = re.compile(r"[-+]?\d[\d,]*\.?\d*")

    def coerce(self, value):
        if value is None:
            return None
        if isinstance(value, bool):
            return float(value)
        if isinstance(value, (int, float, Decimal)):
            return float(value)
        text = str(value).strip()
        if not text:
            return None
        negative = text.startswith("(") and text.endswith(")")
        match = self.pattern.search(text)
        if not match:
            return None
        try:
            number = float(match.group(0).replace(",", ""))
        except ValueError:
            return None
        return -abs(number) if negative else number


class Integer(Number):
    type_name = "integer"
    es_type = "integer"

    def coerce(self, value):
        number = super().coerce(value)
        return None if number is None else int(round(number))


class Currency(Number):
    type_name = "currency"
    es_type = "float"


class Date(Column):
    type_name = "date"
    es_type = "date"

    def __init__(self, name, formats=None, **kwargs):
        self.formats = formats or []
        super().__init__(name, **kwargs)

    def coerce(self, value):
        if value is None or value == "":
            return None
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        text = str(value).strip()
        for fmt in self.formats:
            try:
                return datetime.strptime(text, fmt).date()
            except ValueError:
                continue
        try:
            return date_parser.parse(text, fuzzy=True).date()
        except (ValueError, OverflowError, TypeError):
            return None


class Datetime(Column):
    type_name = "datetime"
    es_type = "date"

    def __init__(self, name, formats=None, **kwargs):
        self.formats = formats or []
        super().__init__(name, **kwargs)

    def coerce(self, value):
        if value is None or value == "":
            return None
        if isinstance(value, datetime):
            return value
        if isinstance(value, date):
            return datetime(value.year, value.month, value.day)
        text = str(value).strip()
        for fmt in self.formats:
            try:
                return datetime.strptime(text, fmt)
            except ValueError:
                continue
        try:
            return date_parser.parse(text, fuzzy=True)
        except (ValueError, OverflowError, TypeError):
            return None


class Boolean(Column):
    type_name = "boolean"
    es_type = "boolean"
    truthy = {"true", "t", "yes", "y", "1", "on"}
    falsy = {"false", "f", "no", "n", "0", "off", ""}

    def coerce(self, value):
        if value is None:
            return None
        if isinstance(value, bool):
            return value
        text = str(value).strip().lower()
        if text in self.truthy:
            return True
        if text in self.falsy:
            return False
        return None


class Url(String):
    type_name = "url"


class Email(String):
    type_name = "email"


class Phone(String):
    type_name = "phone"


class GeoPoint(Column):
    type_name = "geo_point"
    es_type = "geo_point"

    def coerce(self, value):
        if value is None:
            return None
        if isinstance(value, dict) and "lat" in value and "lon" in value:
            return {"lat": float(value["lat"]), "lon": float(value["lon"])}
        if isinstance(value, (list, tuple)) and len(value) == 2:
            return {"lon": float(value[0]), "lat": float(value[1])}
        return None


COLUMN_TYPES = {
    "string": String,
    "text": Text,
    "keyword": Keyword,
    "number": Number,
    "integer": Integer,
    "currency": Currency,
    "date": Date,
    "datetime": Datetime,
    "boolean": Boolean,
    "url": Url,
    "email": Email,
    "phone": Phone,
    "geo_point": GeoPoint,
}


def column_from_spec(spec):
    spec = dict(spec)
    type_name = spec.pop("type", "string")
    try:
        column_class = COLUMN_TYPES[type_name]
    except KeyError as exc:
        raise ValueError(f"Unknown column type: {type_name!r}") from exc
    return column_class(**spec)


def columns_from_specs(specs):
    return [column_from_spec(spec) for spec in specs]


def record_from_columns(columns, data):
    record = {}
    for column in columns:
        raw = data.get(column.name)
        if (raw is None or raw == "") and column.default is not None:
            raw = column.default
        record[column.name] = column.coerce(raw)
    return record


def key_for_record(columns, record):
    key_columns = [column for column in columns if column.key] or list(columns)
    parts = [f"{column.name}={record.get(column.name)}" for column in key_columns]
    return hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()


def es_mapping(columns):
    return {"properties": {column.name: column.to_mapping() for column in columns}}


def to_es_document(record):
    document = {}
    for key, value in record.items():
        if isinstance(value, datetime):
            document[key] = value.isoformat()
        elif isinstance(value, date):
            document[key] = value.isoformat()
        elif isinstance(value, Decimal):
            document[key] = float(value)
        else:
            document[key] = value
    return document