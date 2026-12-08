
import math
import sqlite3
from decimal import Decimal, InvalidOperation
from pathlib import Path

DB_NAME = str(Path(__file__).resolve().parent / "treeguard.db")

ENVIRONMENTAL_LIMITS = {
    "temperature_c": ("Temperature (°C)", -10.0, 60.0),
    "humidity_pct": ("Relative humidity (%)", 0.0, 100.0),
    "rainfall_mm": ("Rainfall (mm)", 0.0, 500.0),
}

ENVIRONMENTAL_COLUMN_DEFINITIONS = {
    "temperature_c": (
        "temperature_c REAL CHECK (temperature_c IS NULL OR "
        "(temperature_c >= -10.0 AND temperature_c <= 60.0))"
    ),
    "humidity_pct": (
        "humidity_pct REAL CHECK (humidity_pct IS NULL OR "
        "(humidity_pct >= 0.0 AND humidity_pct <= 100.0))"
    ),
    "rainfall_mm": (
        "rainfall_mm REAL CHECK (rainfall_mm IS NULL OR "
        "(rainfall_mm >= 0.0 AND rainfall_mm <= 500.0))"
    ),
}


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        enabled = conn.execute("PRAGMA foreign_keys").fetchone()
        if enabled is None or enabled[0] != 1:
            raise sqlite3.OperationalError(
                "SQLite foreign-key enforcement could not be enabled."
            )
    except sqlite3.Error as error:
        conn.close()
        raise sqlite3.OperationalError(
            "Could not enable SQLite foreign-key enforcement."
        ) from error
    return conn


def validate_environmental_measurements(
    temperature_c=None,
    humidity_pct=None,
    rainfall_mm=None
):
    validated = []
    values = (temperature_c, humidity_pct, rainfall_mm)

    for (label, minimum, maximum), value in zip(
        ENVIRONMENTAL_LIMITS.values(),
        values
    ):
        if value is None:
            validated.append(None)
            continue

        if isinstance(value, bool):
            raise ValueError(
                f"{label} must be a number between {minimum:g} and {maximum:g}."
            )

        try:
            numeric_value = float(value)
        except (TypeError, ValueError):
            raise ValueError(
                f"{label} must be a number between {minimum:g} and {maximum:g}."
            ) from None

        if not math.isfinite(numeric_value) or not (
            minimum <= numeric_value <= maximum
        ):
            raise ValueError(
                f"{label} must be between {minimum:g} and {maximum:g}."
            )

        validated.append(numeric_value)

    return tuple(validated)


def insert_observation(
    tree_id,
    observation_date,
    health_status,
    soil_moisture,
    watering_done,
    damage_observed,
    notes,
    temperature_c=None,
    humidity_pct=None,
    rainfall_mm=None
):
    temperature_c, humidity_pct, rainfall_mm = (
        validate_environmental_measurements(
            temperature_c,
            humidity_pct,
            rainfall_mm
        )
    )

    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO observations (
                tree_id,
                observation_date,
                health_status,
                soil_moisture,
                watering_done,
                damage_observed,
                notes,
                temperature_c,
                humidity_pct,
                rainfall_mm
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                tree_id,
                observation_date,
                health_status,
                soil_moisture,
                watering_done,
                damage_observed,
                notes,
                temperature_c,
                humidity_pct,
                rainfall_mm
            )
        )
        conn.commit()
        return cursor.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_observations():
    conn = get_connection()
    try:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT
                o.observation_date,
                t.species,
                t.location,
                o.health_status,
                o.soil_moisture,
                o.watering_done,
                o.damage_observed,
                o.notes,
                o.temperature_c,
                o.humidity_pct,
                o.rainfall_mm
            FROM observations o
            JOIN trees t ON o.tree_id = t.tree_id
            ORDER BY o.observation_date DESC,
                     o.observation_id DESC
            """
        )
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_environmental_assessment_data():
    conn = get_connection()
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA query_only = ON")
        rows = conn.execute(
            """
            WITH observation_summary AS (
                SELECT
                    tree_id,
                    COUNT(*) AS observation_count,
                    COUNT(temperature_c) AS temperature_c_observation_count,
                    COUNT(humidity_pct) AS humidity_pct_observation_count,
                    COUNT(rainfall_mm) AS rainfall_mm_observation_count,
                    SUM(
                        CASE WHEN temperature_c IS NOT NULL
                                  OR humidity_pct IS NOT NULL
                                  OR rainfall_mm IS NOT NULL
                             THEN 1 ELSE 0 END
                    ) AS observations_with_any_measurement_count,
                    SUM(
                        CASE WHEN temperature_c IS NOT NULL
                                  AND humidity_pct IS NOT NULL
                                  AND rainfall_mm IS NOT NULL
                             THEN 1 ELSE 0 END
                    ) AS observations_with_all_measurements_count
                FROM observations
                GROUP BY tree_id
            )
            SELECT
                t.tree_id,
                t.species,
                latest.observation_date AS latest_observation_date,
                latest.temperature_c,
                latest.humidity_pct,
                latest.rainfall_mm,
                COALESCE(summary.observation_count, 0) AS observation_count,
                COALESCE(
                    summary.temperature_c_observation_count, 0
                ) AS temperature_c_observation_count,
                COALESCE(
                    summary.humidity_pct_observation_count, 0
                ) AS humidity_pct_observation_count,
                COALESCE(
                    summary.rainfall_mm_observation_count, 0
                ) AS rainfall_mm_observation_count,
                COALESCE(
                    summary.observations_with_any_measurement_count, 0
                ) AS observations_with_any_measurement_count,
                COALESCE(
                    summary.observations_with_all_measurements_count, 0
                ) AS observations_with_all_measurements_count
            FROM trees AS t
            LEFT JOIN observation_summary AS summary
                ON summary.tree_id = t.tree_id
            LEFT JOIN observations AS latest
                ON latest.observation_id = (
                    SELECT candidate.observation_id
                    FROM observations AS candidate
                    WHERE candidate.tree_id = t.tree_id
                    ORDER BY candidate.observation_date DESC,
                             candidate.observation_id DESC
                    LIMIT 1
                )
            ORDER BY t.tree_id
            """
        )
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_environmental_observation_history(tree_id):
    conn = get_connection()
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA query_only = ON")
        rows = conn.execute(
            """
            SELECT
                observation_id,
                observation_date,
                temperature_c,
                humidity_pct,
                rainfall_mm,
                notes
            FROM observations
            WHERE tree_id = ?
            ORDER BY observation_date ASC, observation_id ASC
            """,
            (tree_id,)
        )
        return [dict(row) for row in rows]
    finally:
        conn.close()


def _tokenize_schema_sql(sql):
    tokens = []
    index = 0

    while index < len(sql):
        character = sql[index]
        if character.isspace():
            index += 1
            continue
        if sql.startswith("--", index):
            newline = sql.find("\n", index + 2)
            index = len(sql) if newline == -1 else newline + 1
            continue
        if sql.startswith("/*", index):
            comment_end = sql.find("*/", index + 2)
            if comment_end == -1:
                raise ValueError("Unterminated comment in observations schema.")
            index = comment_end + 2
            continue

        if character in ("'", '"', "`", "["):
            closing = "]" if character == "[" else character
            token_kind = "STRING" if character == "'" else "IDENT"
            index += 1
            value = []
            while index < len(sql):
                if sql[index] == closing:
                    if closing != "]" and sql.startswith(closing * 2, index):
                        value.append(closing)
                        index += 2
                        continue
                    index += 1
                    break
                value.append(sql[index])
                index += 1
            else:
                raise ValueError("Unterminated quoted token in observations schema.")
            token_value = "".join(value)
            if token_kind == "IDENT":
                token_value = token_value.lower()
            tokens.append((token_kind, token_value))
            continue

        if character.isalpha() or character in ("_", "$"):
            end = index + 1
            while end < len(sql) and (
                sql[end].isalnum() or sql[end] in ("_", "$")
            ):
                end += 1
            tokens.append(("WORD", sql[index:end].lower()))
            index = end
            continue

        if character.isdigit() or (
            character == "."
            and index + 1 < len(sql)
            and sql[index + 1].isdigit()
        ):
            end = index
            while end < len(sql) and sql[end].isdigit():
                end += 1
            if end < len(sql) and sql[end] == ".":
                end += 1
                while end < len(sql) and sql[end].isdigit():
                    end += 1
            if end < len(sql) and sql[end] in ("e", "E"):
                exponent_end = end + 1
                if exponent_end < len(sql) and sql[exponent_end] in ("+", "-"):
                    exponent_end += 1
                digits_start = exponent_end
                while exponent_end < len(sql) and sql[exponent_end].isdigit():
                    exponent_end += 1
                if exponent_end == digits_start:
                    raise ValueError("Invalid numeric token in observations schema.")
                end = exponent_end
            tokens.append(("NUMBER", sql[index:end]))
            index = end
            continue

        two_character_operator = sql[index:index + 2]
        if two_character_operator in (">=", "<=", "<>", "!=", "=="):
            tokens.append(("OP", two_character_operator))
            index += 2
            continue
        if character in "(),.":
            tokens.append(("SYMBOL", character))
        elif character in "=<>+-*/%":
            tokens.append(("OP", character))
        else:
            tokens.append(("OTHER", character))
        index += 1

    return tokens


def _is_word(token, value):
    return token[0] == "WORD" and token[1] == value


def _table_definition_segments(sql):
    tokens = _tokenize_schema_sql(sql)
    table_keyword = next(
        (
            index
            for index, token in enumerate(tokens)
            if _is_word(token, "table")
        ),
        None
    )
    if table_keyword is None:
        raise ValueError("Could not find CREATE TABLE in observations schema.")

    opening = next(
        (
            index
            for index in range(table_keyword + 1, len(tokens))
            if tokens[index] == ("SYMBOL", "(")
        ),
        None
    )
    if opening is None:
        raise ValueError("Could not find the observations table definition.")

    segments = []
    current = []
    depth = 1
    for token in tokens[opening + 1:]:
        if token == ("SYMBOL", "("):
            depth += 1
            current.append(token)
        elif token == ("SYMBOL", ")"):
            depth -= 1
            if depth == 0:
                if current:
                    segments.append(current)
                return segments
            current.append(token)
        elif token == ("SYMBOL", ",") and depth == 1:
            segments.append(current)
            current = []
        else:
            current.append(token)

    raise ValueError("Unterminated observations table definition.")


def _extract_check_expressions(segment):
    checks = []
    index = 0
    depth = 0
    while index < len(segment):
        token = segment[index]
        if (
            depth == 0
            and _is_word(token, "check")
            and index + 1 < len(segment)
            and segment[index + 1] == ("SYMBOL", "(")
        ):
            expression = []
            index += 2
            expression_depth = 1
            while index < len(segment) and expression_depth:
                current = segment[index]
                if current == ("SYMBOL", "("):
                    expression_depth += 1
                    expression.append(current)
                elif current == ("SYMBOL", ")"):
                    expression_depth -= 1
                    if expression_depth:
                        expression.append(current)
                else:
                    expression.append(current)
                index += 1
            if expression_depth:
                raise ValueError("Unterminated CHECK constraint.")
            checks.append(expression)
            continue

        if token == ("SYMBOL", "("):
            depth += 1
        elif token == ("SYMBOL", ")"):
            depth -= 1
        index += 1
    return checks


class _CheckExpressionParser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.index = 0

    def parse(self):
        expression = self._parse_or()
        if self.index != len(self.tokens):
            raise ValueError("Unsupported tokens in CHECK expression.")
        return expression

    def _accept_word(self, word):
        if self.index < len(self.tokens) and _is_word(self.tokens[self.index], word):
            self.index += 1
            return True
        return False

    def _accept_operator(self, operator):
        if (
            self.index < len(self.tokens)
            and self.tokens[self.index] == ("OP", operator)
        ):
            self.index += 1
            return True
        return False

    def _parse_or(self):
        expressions = [self._parse_and()]
        while self._accept_word("or"):
            expressions.append(self._parse_and())
        return self._combine("or", expressions)

    def _parse_and(self):
        expressions = [self._parse_comparison()]
        while self._accept_word("and"):
            expressions.append(self._parse_comparison())
        return self._combine("and", expressions)

    @staticmethod
    def _combine(operator, expressions):
        flattened = []
        for expression in expressions:
            if expression[0] == operator:
                flattened.extend(expression[1])
            else:
                flattened.append(expression)
        if len(flattened) == 1:
            return flattened[0]
        return operator, tuple(sorted(flattened, key=repr))

    def _parse_comparison(self):
        left = self._parse_primary()

        if self._accept_word("is"):
            negated = self._accept_word("not")
            if not self._accept_word("null"):
                raise ValueError("Expected NULL after IS in CHECK expression.")
            return ("is_not_null" if negated else "is_null", left)

        negated_between = False
        if self._accept_word("not"):
            negated_between = True
        if self._accept_word("between"):
            lower = self._parse_primary()
            if not self._accept_word("and"):
                raise ValueError("Expected AND in BETWEEN expression.")
            upper = self._parse_primary()
            return ("not_between" if negated_between else "between", left, lower, upper)
        if negated_between:
            raise ValueError("Unsupported NOT expression in CHECK constraint.")

        if self.index < len(self.tokens) and self.tokens[self.index][0] == "OP":
            operator = self.tokens[self.index][1]
            if operator in (">=", "<=", ">", "<", "=", "==", "!=", "<>"):
                self.index += 1
                right = self._parse_primary()
                return self._comparison(left, operator, right)
        return left

    @staticmethod
    def _comparison(left, operator, right):
        normalized_operator = {
            ">=": "ge",
            "<=": "le",
            ">": "gt",
            "<": "lt",
            "=": "eq",
            "==": "eq",
            "!=": "ne",
            "<>": "ne",
        }[operator]

        if left[0] == "number" and right[0] == "identifier":
            normalized_operator = {
                "ge": "le",
                "le": "ge",
                "gt": "lt",
                "lt": "gt",
                "eq": "eq",
                "ne": "ne",
            }[normalized_operator]
            left, right = right, left
        return normalized_operator, left, right

    def _parse_primary(self):
        if self.index >= len(self.tokens):
            raise ValueError("Unexpected end of CHECK expression.")

        token = self.tokens[self.index]
        if token == ("SYMBOL", "("):
            self.index += 1
            expression = self._parse_or()
            if (
                self.index >= len(self.tokens)
                or self.tokens[self.index] != ("SYMBOL", ")")
            ):
                raise ValueError("Unmatched parenthesis in CHECK expression.")
            self.index += 1
            return expression

        sign = Decimal(1)
        if token == ("OP", "-") or token == ("OP", "+"):
            sign = Decimal(-1 if token[1] == "-" else 1)
            self.index += 1
            if self.index >= len(self.tokens):
                raise ValueError("Expected a value after numeric sign.")
            token = self.tokens[self.index]

        if token[0] == "NUMBER":
            try:
                number = Decimal(token[1]) * sign
            except InvalidOperation as error:
                raise ValueError("Invalid number in CHECK expression.") from error
            self.index += 1
            return ("number", number)
        if sign != Decimal(1):
            raise ValueError("A numeric sign must precede a number.")
        if token[0] in ("WORD", "IDENT"):
            self.index += 1
            if token[0] == "WORD" and token[1] == "null":
                return ("null",)
            return ("identifier", token[1])
        if token[0] == "STRING":
            self.index += 1
            return ("string", token[1])
        raise ValueError("Unsupported value in CHECK expression.")


def _extract_environmental_checks(table_sql):
    checks = []
    environmental_names = set(ENVIRONMENTAL_LIMITS)
    table_constraint_keywords = {
        "check", "constraint", "foreign", "primary", "unique"
    }
    for segment in _table_definition_segments(table_sql):
        if not segment:
            continue
        first = segment[0]
        if first[0] == "WORD" and first[1] in table_constraint_keywords:
            owner = None
        elif first[0] in ("WORD", "IDENT"):
            owner = first[1]
        else:
            raise ValueError("Could not identify an observations schema column.")

        for expression_tokens in _extract_check_expressions(segment):
            identifiers = {
                token[1]
                for token in expression_tokens
                if token[0] in ("WORD", "IDENT")
            }
            try:
                expression = _CheckExpressionParser(expression_tokens).parse()
            except ValueError:
                expression = None
            if (
                expression is None
                and (
                    owner in environmental_names
                    or identifiers.intersection(environmental_names)
                )
            ):
                checks.append((owner, None, identifiers))
            else:
                checks.append((owner, expression, identifiers))
    return checks


def _combine_check_terms(operator, terms):
    return _CheckExpressionParser._combine(operator, terms)


def _expected_environmental_checks(column_name):
    minimum, maximum = ENVIRONMENTAL_LIMITS[column_name][1:]
    column = ("identifier", column_name)
    lower_bound = ("number", Decimal(str(minimum)))
    upper_bound = ("number", Decimal(str(maximum)))
    is_null = ("is_null", column)
    bounded = _combine_check_terms("and", (
        ("ge", column, lower_bound),
        ("le", column, upper_bound),
    ))
    between = ("between", column, lower_bound, upper_bound)
    return {
        _combine_check_terms("or", (is_null, bounded)),
        _combine_check_terms("or", (is_null, between)),
    }


def _expression_identifiers(expression):
    if expression[0] == "identifier":
        return {expression[1]}
    identifiers = set()
    for item in expression[1:]:
        if isinstance(item, tuple):
            if item and isinstance(item[0], str):
                identifiers.update(_expression_identifiers(item))
            else:
                for child in item:
                    if isinstance(child, tuple):
                        identifiers.update(_expression_identifiers(child))
    return identifiers


def _expression_numbers(expression):
    if expression[0] == "number":
        return {expression[1]}
    numbers = set()
    for item in expression[1:]:
        if isinstance(item, tuple):
            if item and isinstance(item[0], str):
                numbers.update(_expression_numbers(item))
            else:
                for child in item:
                    if isinstance(child, tuple):
                        numbers.update(_expression_numbers(child))
    return numbers


def _check_expression_value(expression, values):
    kind = expression[0]
    if kind == "and" or kind == "or":
        results = [
            _check_expression_value(term, values)
            for term in expression[1]
        ]
        if kind == "and":
            if False in results:
                return False
            return None if None in results else True
        if True in results:
            return True
        return None if None in results else False
    if kind == "identifier":
        return values[expression[1]]
    if kind == "number":
        return expression[1]
    if kind == "null":
        return None
    if kind in ("is_null", "is_not_null"):
        is_null = _check_expression_value(expression[1], values) is None
        return is_null if kind == "is_null" else not is_null
    if kind in ("ge", "le", "gt", "lt", "eq", "ne"):
        left = _check_expression_value(expression[1], values)
        right = _check_expression_value(expression[2], values)
        if left is None or right is None:
            return None
        if not isinstance(left, Decimal) or not isinstance(right, Decimal):
            raise ValueError("Unsupported environmental CHECK value.")
        return {
            "ge": left >= right,
            "le": left <= right,
            "gt": left > right,
            "lt": left < right,
            "eq": left == right,
            "ne": left != right,
        }[kind]
    if kind in ("between", "not_between"):
        value = _check_expression_value(expression[1], values)
        lower = _check_expression_value(expression[2], values)
        upper = _check_expression_value(expression[3], values)
        if value is None or lower is None or upper is None:
            return None
        if not all(isinstance(item, Decimal) for item in (value, lower, upper)):
            raise ValueError("Unsupported environmental CHECK value.")
        inside = lower <= value <= upper
        return not inside if kind == "not_between" else inside
    raise ValueError("Unsupported environmental CHECK expression.")


def _environmental_check_is_redundant(expression):
    identifiers = _expression_identifiers(expression)
    if len(identifiers) != 1:
        return False
    column_name = next(iter(identifiers))
    if column_name not in ENVIRONMENTAL_LIMITS:
        return False

    _, minimum, maximum = ENVIRONMENTAL_LIMITS[column_name]
    lower = Decimal(str(minimum))
    upper = Decimal(str(maximum))
    breakpoints = {
        lower,
        upper,
        *(
            number for number in _expression_numbers(expression)
            if lower <= number <= upper
        ),
    }
    ordered = sorted(breakpoints)
    samples = {None, *ordered}
    samples.update(
        (left + right) / Decimal(2)
        for left, right in zip(ordered, ordered[1:])
    )
    return all(
        _check_expression_value(expression, {column_name: sample}) is not False
        for sample in samples
    )


def _validate_environmental_columns(conn):
    columns = {
        row[1]: row
        for row in conn.execute("PRAGMA table_info(observations)")
    }
    table_sql_row = conn.execute(
        "SELECT sql FROM sqlite_master "
        "WHERE type = 'table' AND name = 'observations'"
    ).fetchone()
    if table_sql_row is None or table_sql_row[0] is None:
        raise sqlite3.DatabaseError(
            "The observations table schema could not be inspected."
        )
    try:
        checks = _extract_environmental_checks(table_sql_row[0])
    except ValueError as error:
        raise sqlite3.DatabaseError(
            "Could not safely parse environmental CHECK constraints "
            "from the observations schema."
        ) from error

    environmental_names = set(ENVIRONMENTAL_LIMITS)
    for name, definition in ENVIRONMENTAL_COLUMN_DEFINITIONS.items():
        column = columns.get(name)
        if column is None:
            raise sqlite3.DatabaseError(
                f"Environmental column observations.{name} is missing "
                "after initialization."
            )
        if (
            column[2].upper() != "REAL"
            or column[3] != 0
            or column[4] is not None
        ):
            raise sqlite3.DatabaseError(
                f"Incompatible definition for observations.{name}: "
                "expected nullable REAL with no default."
            )

        has_expected_check = False
        for owner, expression, token_identifiers in checks:
            identifiers = (
                token_identifiers
                if expression is None
                else _expression_identifiers(expression)
            )
            if expression is None:
                if owner == name or name in identifiers:
                    raise sqlite3.DatabaseError(
                        f"Incompatible definition for observations.{name}: "
                        "an environmental CHECK constraint could not be "
                        "safely parsed."
                    )
                continue

            if owner != name and name not in identifiers:
                continue

            terms = expression[1] if expression[0] == "and" else (expression,)
            for term in terms:
                term_identifiers = _expression_identifiers(term)
                matched_names = {
                    environmental_name
                    for environmental_name in environmental_names
                    if (owner is None or owner == environmental_name)
                    if term in _expected_environmental_checks(
                        environmental_name
                    )
                }
                if matched_names:
                    has_expected_check = has_expected_check or name in matched_names
                    continue
                if term_identifiers.intersection(environmental_names):
                    if not _environmental_check_is_redundant(term):
                        raise sqlite3.DatabaseError(
                            f"Incompatible definition for observations.{name}: "
                            "an environmental CHECK constraint imposes an "
                            "unsupported restriction."
                        )

        if not has_expected_check:
            raise sqlite3.DatabaseError(
                f"Incompatible definition for observations.{name}: "
                "the required environmental CHECK constraint is missing, "
                "misassociated, or differs from the supported range."
            )


def initialize_database():
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS trees (
                tree_id INTEGER PRIMARY KEY AUTOINCREMENT,
                species TEXT NOT NULL,
                location TEXT NOT NULL,
                planting_date TEXT NOT NULL,
                initial_condition TEXT NOT NULL,
                notes TEXT
            )
        """)

        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS observations (
                observation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                tree_id INTEGER NOT NULL,
                observation_date TEXT NOT NULL,
                health_status TEXT NOT NULL,
                soil_moisture TEXT,
                watering_done INTEGER DEFAULT 0,
                damage_observed INTEGER DEFAULT 0,
                notes TEXT,
                {ENVIRONMENTAL_COLUMN_DEFINITIONS["temperature_c"]},
                {ENVIRONMENTAL_COLUMN_DEFINITIONS["humidity_pct"]},
                {ENVIRONMENTAL_COLUMN_DEFINITIONS["rainfall_mm"]},
                FOREIGN KEY (tree_id) REFERENCES trees(tree_id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS maintenance (
                maintenance_id INTEGER PRIMARY KEY AUTOINCREMENT,
                tree_id INTEGER NOT NULL,
                task TEXT NOT NULL,
                priority TEXT NOT NULL,
                due_date TEXT,
                status TEXT DEFAULT 'Pending',
                notes TEXT,
                FOREIGN KEY (tree_id) REFERENCES trees(tree_id)
            )
        """)

        existing_columns = {
            row[1]
            for row in conn.execute("PRAGMA table_info(observations)")
        }
        for name, definition in ENVIRONMENTAL_COLUMN_DEFINITIONS.items():
            if name not in existing_columns:
                conn.execute(
                    "ALTER TABLE observations ADD COLUMN " + definition
                )

        _validate_environmental_columns(conn)
        conn.commit()
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    initialize_database()
    print("TreeGuard AI database initialized successfully!")
