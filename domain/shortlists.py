"""跨语寻样的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class ShortlistsRecord:
    search: str
    locale: str
    term: str
    process: str
    meters: int
    choices: list
    proofs: dict
    rev: int

    identity = 'search'
    schema = """
CREATE TABLE IF NOT EXISTS "shortlists" (
    "search" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("search")) > 0),
    "locale" TEXT NOT NULL CHECK(length(trim("locale")) > 0),
    "term" TEXT NOT NULL CHECK(length(trim("term")) > 0),
    "process" TEXT NOT NULL CHECK(length(trim("process")) > 0),
    "meters" INTEGER NOT NULL,
    "choices" TEXT NOT NULL CHECK(json_valid("choices") AND json_type("choices") = 'array'),
    "proofs" TEXT NOT NULL CHECK(json_valid("proofs") AND json_type("proofs") = 'object'),
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "shortlists_locale" ON "shortlists"("locale", "search");
CREATE INDEX IF NOT EXISTS "shortlists_term" ON "shortlists"("term", "search");
CREATE INDEX IF NOT EXISTS "shortlists_process" ON "shortlists"("process", "search");
"""

    def __post_init__(self):
        self.search = check('search', self.search, str)
        self.locale = check('locale', self.locale, str)
        self.term = check('term', self.term, str)
        self.process = check('process', self.process, str)
        self.meters = check('meters', self.meters, int)
        self.choices = check('choices', self.choices, list)
        self.proofs = check('proofs', self.proofs, dict)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.search, 'different_record')
            require(previous['rev'] + 1 == self.rev, 'revision_gap')
        else:
            require(self.rev == 1, 'no_predecessor')
        before = previous or {}
        changes = {}
        for field, value in self.as_record().items():
            if field in ('rev', self.identity):
                continue
            if field not in before or before[field] != value:
                changes[field] = {'from': before.get(field), 'to': value}
        return changes

    def write(self, db):
        parameters = (
            self.search,
            self.locale,
            self.term,
            self.process,
            self.meters,
            encode(self.choices),
            encode(self.proofs),
            self.rev,
        )
        db.execute('''
            INSERT INTO "shortlists" ("search", "locale", "term", "process", "meters", "choices", "proofs", "rev")
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT("search") DO UPDATE SET
                "locale" = excluded."locale",
                "term" = excluded."term",
                "process" = excluded."process",
                "meters" = excluded."meters",
                "choices" = excluded."choices",
                "proofs" = excluded."proofs",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            search=row['search'],
            locale=row['locale'],
            term=row['term'],
            process=row['process'],
            meters=row['meters'],
            choices=decode(row['choices']),
            proofs=decode(row['proofs']),
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "shortlists" WHERE "search" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "shortlists" ORDER BY "search"')
        return [cls.unpack(item) for item in cursor]

    @classmethod
    def select(cls, db, criteria, limit, offset):
        kinds = {column.name: column.type for column in fields(cls)}
        clauses = []
        parameters = []
        require(type(criteria) is dict, 'invalid_filter')
        for name, raw in criteria.items():
            require(name in kinds, 'unknown_filter', name)
            kind = kinds[name]
            value = check(name, raw, kind)
            if kind in (dict, list):
                value = encode(value)
            clauses.append(f'"{name}" = ?')
            parameters.append(value)
        condition = ' AND '.join(clauses) or '1'
        source = ' FROM "shortlists" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "search" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
