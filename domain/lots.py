"""竞拍留样额度的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class LotsRecord:
    lot: str
    farm: str
    process: str
    grade: int
    packs: int
    sent: int
    rev: int

    identity = 'lot'
    schema = """
CREATE TABLE IF NOT EXISTS "lots" (
    "lot" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("lot")) > 0),
    "farm" TEXT NOT NULL CHECK(length(trim("farm")) > 0),
    "process" TEXT NOT NULL CHECK(length(trim("process")) > 0),
    "grade" INTEGER NOT NULL,
    "packs" INTEGER NOT NULL,
    "sent" INTEGER NOT NULL,
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "lots_farm" ON "lots"("farm", "lot");
CREATE INDEX IF NOT EXISTS "lots_process" ON "lots"("process", "lot");
"""

    def __post_init__(self):
        self.lot = check('lot', self.lot, str)
        self.farm = check('farm', self.farm, str)
        self.process = check('process', self.process, str)
        self.grade = check('grade', self.grade, int)
        self.packs = check('packs', self.packs, int)
        self.sent = check('sent', self.sent, int)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.lot, 'different_record')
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
            self.lot,
            self.farm,
            self.process,
            self.grade,
            self.packs,
            self.sent,
            self.rev,
        )
        db.execute('''
            INSERT INTO "lots" ("lot", "farm", "process", "grade", "packs", "sent", "rev")
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT("lot") DO UPDATE SET
                "farm" = excluded."farm",
                "process" = excluded."process",
                "grade" = excluded."grade",
                "packs" = excluded."packs",
                "sent" = excluded."sent",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            lot=row['lot'],
            farm=row['farm'],
            process=row['process'],
            grade=row['grade'],
            packs=row['packs'],
            sent=row['sent'],
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "lots" WHERE "lot" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "lots" ORDER BY "lot"')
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
        source = ' FROM "lots" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "lot" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
