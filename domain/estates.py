"""庄园溯源的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class EstatesRecord:
    farm: str
    country: str
    altitude: int
    certified: bool
    rev: int

    identity = 'farm'
    schema = """
CREATE TABLE IF NOT EXISTS "estates" (
    "farm" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("farm")) > 0),
    "country" TEXT NOT NULL CHECK(length(trim("country")) > 0),
    "altitude" INTEGER NOT NULL,
    "certified" INTEGER NOT NULL CHECK("certified" IN (0, 1)),
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "estates_country" ON "estates"("country", "farm");
"""

    def __post_init__(self):
        self.farm = check('farm', self.farm, str)
        self.country = check('country', self.country, str)
        self.altitude = check('altitude', self.altitude, int)
        self.certified = check('certified', self.certified, bool)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.farm, 'different_record')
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
            self.farm,
            self.country,
            self.altitude,
            self.certified,
            self.rev,
        )
        db.execute('''
            INSERT INTO "estates" ("farm", "country", "altitude", "certified", "rev")
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT("farm") DO UPDATE SET
                "country" = excluded."country",
                "altitude" = excluded."altitude",
                "certified" = excluded."certified",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            farm=row['farm'],
            country=row['country'],
            altitude=row['altitude'],
            certified=bool(row['certified']),
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "estates" WHERE "farm" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "estates" ORDER BY "farm"')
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
        source = ' FROM "estates" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "farm" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
