"""目录译名的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class RenditionsRecord:
    translation: str
    locale: str
    spelling: str
    farm: str
    approved: bool
    folded: str
    rev: int

    identity = 'translation'
    schema = """
CREATE TABLE IF NOT EXISTS "renditions" (
    "translation" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("translation")) > 0),
    "locale" TEXT NOT NULL CHECK(length(trim("locale")) > 0),
    "spelling" TEXT NOT NULL CHECK(length(trim("spelling")) > 0),
    "farm" TEXT NOT NULL CHECK(length(trim("farm")) > 0),
    "approved" INTEGER NOT NULL CHECK("approved" IN (0, 1)),
    "folded" TEXT NOT NULL CHECK(length(trim("folded")) > 0),
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "renditions_locale" ON "renditions"("locale", "translation");
CREATE INDEX IF NOT EXISTS "renditions_spelling" ON "renditions"("spelling", "translation");
CREATE INDEX IF NOT EXISTS "renditions_farm" ON "renditions"("farm", "translation");
"""

    def __post_init__(self):
        self.translation = check('translation', self.translation, str)
        self.locale = check('locale', self.locale, str)
        self.spelling = check('spelling', self.spelling, str)
        self.farm = check('farm', self.farm, str)
        self.approved = check('approved', self.approved, bool)
        self.folded = check('folded', self.folded, str)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.translation, 'different_record')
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
            self.translation,
            self.locale,
            self.spelling,
            self.farm,
            self.approved,
            self.folded,
            self.rev,
        )
        db.execute('''
            INSERT INTO "renditions" ("translation", "locale", "spelling", "farm", "approved", "folded", "rev")
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT("translation") DO UPDATE SET
                "locale" = excluded."locale",
                "spelling" = excluded."spelling",
                "farm" = excluded."farm",
                "approved" = excluded."approved",
                "folded" = excluded."folded",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            translation=row['translation'],
            locale=row['locale'],
            spelling=row['spelling'],
            farm=row['farm'],
            approved=bool(row['approved']),
            folded=row['folded'],
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "renditions" WHERE "translation" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "renditions" ORDER BY "translation"')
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
        source = ' FROM "renditions" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "translation" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
