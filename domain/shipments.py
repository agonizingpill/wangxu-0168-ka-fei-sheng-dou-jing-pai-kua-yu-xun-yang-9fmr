"""样包寄发的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class ShipmentsRecord:
    parcel: str
    search: str
    lot: str
    buyer: str
    remaining: int
    rev: int

    identity = 'parcel'
    schema = """
CREATE TABLE IF NOT EXISTS "shipments" (
    "parcel" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("parcel")) > 0),
    "search" TEXT NOT NULL CHECK(length(trim("search")) > 0),
    "lot" TEXT NOT NULL CHECK(length(trim("lot")) > 0),
    "buyer" TEXT NOT NULL CHECK(length(trim("buyer")) > 0),
    "remaining" INTEGER NOT NULL,
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "shipments_search" ON "shipments"("search", "parcel");
CREATE INDEX IF NOT EXISTS "shipments_lot" ON "shipments"("lot", "parcel");
CREATE INDEX IF NOT EXISTS "shipments_buyer" ON "shipments"("buyer", "parcel");
"""

    def __post_init__(self):
        self.parcel = check('parcel', self.parcel, str)
        self.search = check('search', self.search, str)
        self.lot = check('lot', self.lot, str)
        self.buyer = check('buyer', self.buyer, str)
        self.remaining = check('remaining', self.remaining, int)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.parcel, 'different_record')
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
            self.parcel,
            self.search,
            self.lot,
            self.buyer,
            self.remaining,
            self.rev,
        )
        db.execute('''
            INSERT INTO "shipments" ("parcel", "search", "lot", "buyer", "remaining", "rev")
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT("parcel") DO UPDATE SET
                "search" = excluded."search",
                "lot" = excluded."lot",
                "buyer" = excluded."buyer",
                "remaining" = excluded."remaining",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            parcel=row['parcel'],
            search=row['search'],
            lot=row['lot'],
            buyer=row['buyer'],
            remaining=row['remaining'],
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "shipments" WHERE "parcel" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "shipments" ORDER BY "parcel"')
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
        source = ' FROM "shipments" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "parcel" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
