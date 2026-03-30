# Trino Data Types Reference

Trino is a strongly-typed SQL engine. Understanding data types is essential for writing correct queries.

---

## Type Hierarchy

```
Primitive Types (leaf nodes in hierarchy)
├── Numeric
│   ├── Exact: TINYINT, SMALLINT, INTEGER, BIGINT, DECIMAL
│   └── Approximate: REAL, DOUBLE
├── String: VARCHAR, CHAR
├── Date/Time: DATE, TIME, TIMESTAMP, INTERVAL
├── Boolean: BOOLEAN
└── Binary: VARBINARY

Complex Types (constructed from primitives)
├── Collections
│   ├── ARRAY(T) - ordered list
│   ├── MAP(K,V) - key-value pairs
│   └── ROW - structured record with named fields
└── JSON - semi-structured data
```

---

## Numeric Types

### Exact Integer Types

| Type | Bytes | Range |
|------|-------|-------|
| TINYINT | 1 | -128 to 127 |
| SMALLINT | 2 | -32,768 to 32,767 |
| INTEGER (INT) | 4 | -2,147,483,648 to 2,147,483,647 |
| BIGINT | 8 | -9,223,372,036,854,775,808 to 9,223,372,036,854,775,807 |

**Literals:**
```sql
SELECT 42::TINYINT, 1000::SMALLINT, 100000::INTEGER, 9223372036854775807::BIGINT;
```

---

### Floating-Point Types

| Type | Bytes | Range | Precision |
|------|-------|-------|-----------|
| REAL | 4 | ~10^-38 to 10^38 | 6-7 digits |
| DOUBLE | 8 | ~10^-308 to 10^308 | 15-16 digits |

**Special Values:**
```sql
SELECT
  CAST(1.0 / 0.0 AS DOUBLE),    -- Infinity
  CAST(-1.0 / 0.0 AS DOUBLE),   -- -Infinity
  CAST(0.0 / 0.0 AS DOUBLE);    -- NaN
```

**Testing Special Values:**
```sql
SELECT
  is_finite(x),     -- Check if finite number
  is_infinite(x),   -- Check if infinity
  is_nan(x);        -- Check if NaN
```

---

### Decimal Type

**Signature:** `DECIMAL(p, s)` or `DECIMAL(p)` or `DECIMAL`

- `p` (precision): Total number of digits (default 38)
- `s` (scale): Digits after decimal point (default 0)

**Example:**
```sql
SELECT
  CAST('123.45' AS DECIMAL(5, 2)) AS price,  -- 123.45
  CAST('999' AS DECIMAL(3, 0)) AS count;     -- 999

-- Type inference
SELECT 123.45::DECIMAL;                       -- DECIMAL(5,2)
```

**Use Cases:**
- Financial calculations (avoid rounding errors of DOUBLE)
- Precise measurements
- Tax/accounting systems

---

## String Types

### VARCHAR - Variable Length String

**Signature:** `VARCHAR` or `VARCHAR(n)`

- `n` (optional): Maximum length. No limit if omitted.

**Example:**
```sql
SELECT
  'Hello World'::VARCHAR,
  'Email'::VARCHAR(254),
  name::VARCHAR(50) FROM users;
```

---

### CHAR - Fixed Length String

**Signature:** `CHAR(n)`

- `n`: Fixed length (padded with spaces if shorter)

**Example:**
```sql
SELECT 'A'::CHAR(3);  -- 'A  ' (padded to 3 characters)
```

**Note:** Rarely used; VARCHAR is preferred.

---

## Date/Time Types

### DATE - Calendar Date

**Range:** 0001-01-01 to 5874-12-31

**Example:**
```sql
SELECT
  DATE '2024-03-15',
  CAST('2024-03-15' AS DATE),
  current_date;
```

---

### TIME - Time of Day (without timezone)

**Range:** 00:00:00 to 23:59:59.999999999

**Example:**
```sql
SELECT
  TIME '14:30:45',
  CAST('14:30:45' AS TIME),
  localtime;
```

---

### TIME WITH TIME ZONE - Time with Timezone

**Example:**
```sql
SELECT
  TIME '14:30:45-07:00',
  current_time;  -- Includes timezone
```

---

### TIMESTAMP - Date and Time (without timezone)

**Example:**
```sql
SELECT
  TIMESTAMP '2024-03-15 14:30:45',
  CAST('2024-03-15 14:30:45' AS TIMESTAMP),
  localtimestamp;
```

---

### TIMESTAMP WITH TIME ZONE - Date and Time with Timezone

**Example:**
```sql
SELECT
  TIMESTAMP '2024-03-15 14:30:45-07:00',
  current_timestamp,
  CAST('2024-03-15 14:30:45 UTC' AS TIMESTAMP WITH TIME ZONE);
```

**Timezone Conversions:**
```sql
SELECT
  with_timezone(ts, 'UTC'),           -- Interpret as UTC
  at_timezone(ts, 'America/New_York'); -- Convert to NY time
```

---

### INTERVAL - Time Duration

**Syntax:** `INTERVAL 'value' unit`

**Units:** YEAR, MONTH, DAY, HOUR, MINUTE, SECOND

**Example:**
```sql
SELECT
  INTERVAL '2' HOUR,
  INTERVAL '30' MINUTE,
  INTERVAL '1-2' YEAR TO MONTH,      -- 1 year 2 months
  INTERVAL '1 2:30:45' DAY TO SECOND; -- 1 day 2 hours 30 minutes 45 seconds

-- Arithmetic
SELECT current_timestamp() + INTERVAL '1' HOUR;
SELECT current_date - INTERVAL '7' DAY;
```

---

## Boolean Type

**Signature:** `BOOLEAN`

**Values:** TRUE, FALSE, NULL

**Example:**
```sql
SELECT
  TRUE,
  FALSE,
  CAST(1 = 1 AS BOOLEAN),
  CAST(1 = 2 AS BOOLEAN);
```

---

## Binary Type

### VARBINARY - Variable Length Binary Data

**Example:**
```sql
SELECT
  CAST('Hello' AS VARBINARY),
  X'48656C6C6F';  -- Hex literal (Hello)
```

**Encoding Functions:**
```sql
SELECT
  to_utf8('Hello'),           -- String to UTF-8 binary
  from_utf8(X'48656C6C6F');   -- UTF-8 binary to string
```

---

## Collection Types

### ARRAY - Ordered Collection

**Signature:** `ARRAY(T)`

**Example:**
```sql
SELECT
  ARRAY[1, 2, 3],
  ARRAY['a', 'b', 'c'],
  ARRAY[DATE '2024-01-01', DATE '2024-01-02'];

-- Type declaration
ARRAY<INTEGER>,
ARRAY<VARCHAR>,
ARRAY<ARRAY<DOUBLE>>  -- nested arrays
```

**Accessing Elements:**
```sql
SELECT ARRAY[10, 20, 30][2];  -- Returns 20 (1-indexed)
SELECT element_at(ARRAY[10, 20, 30], -1); -- Returns 30 (last)
```

---

### MAP - Key-Value Pairs

**Signature:** `MAP(K, V)`

**Example:**
```sql
SELECT
  MAP(ARRAY['name', 'age'], ARRAY['John', '30']),
  CAST(MAP(ARRAY[1, 2], ARRAY['a', 'b']) AS JSON);
```

**Accessing Values:**
```sql
SELECT map_col['key'];  -- Get value by key
SELECT subscript(map_col, 'key'); -- Equivalent
```

---

### ROW - Structured Record

**Signature:** `ROW(field1 T1, field2 T2, ...)`

**Example:**
```sql
SELECT
  ROW(1, 'name', DATE '2024-03-15') AS record,
  ROW(user_id AS id, user_name AS name) FROM users;

-- Accessing fields
SELECT record.field1, record.field2;
```

---

## JSON Type

**Signature:** `JSON` (stored as VARCHAR)

**Example:**
```sql
SELECT
  CAST('{"name":"John"}' AS JSON),
  JSON '{"age":30}';

-- Extraction
SELECT JSON_VALUE('{"name":"John"}', '$.name' RETURNING VARCHAR);
```

---

## Type Compatibility Matrix

### Implicit Conversions (automatic)

| From | To | Notes |
|------|----|----|
| TINYINT | SMALLINT, INTEGER, BIGINT, DECIMAL, REAL, DOUBLE | Widening |
| SMALLINT | INTEGER, BIGINT, DECIMAL, REAL, DOUBLE | Widening |
| INTEGER | BIGINT, DECIMAL, REAL, DOUBLE | Widening |
| REAL | DOUBLE | Widening |
| VARCHAR | DOUBLE, DECIMAL, DATE, TIMESTAMP | Context-dependent |

### Explicit Conversions (CAST required)

```sql
SELECT
  CAST(123 AS VARCHAR),          -- INTEGER to VARCHAR
  CAST('2024-03-15' AS DATE),    -- VARCHAR to DATE
  CAST(3.14159 AS DECIMAL(3,2)), -- DOUBLE to DECIMAL
  CAST(ARRAY[1,2] AS JSON);      -- ARRAY to JSON
```

---

## NULL Handling

**Definition:** NULL represents missing or unknown value.

**Properties:**
- NULL = anything → NULL (comparison always NULL)
- NULL || 'text' → NULL (concatenation propagates NULL)
- Arithmetic with NULL → NULL

**Testing NULL:**
```sql
SELECT
  x IS NULL,          -- Correct way
  x = NULL;           -- Wrong: returns NULL, not FALSE

-- Handling NULL
SELECT COALESCE(x, 'default');
SELECT IFNULL(x, 'default');
SELECT IF(x IS NULL, 'default', x);
```

---

## Type Casting

### CAST Function

**Syntax:** `CAST(expression AS type)`

**Example:**
```sql
SELECT
  CAST('123' AS INTEGER),
  CAST(123 AS VARCHAR),
  CAST(123.45 AS INTEGER),        -- Truncates: 123
  CAST(DATE '2024-03-15' AS VARCHAR); -- '2024-03-15'
```

### :: Operator (PostgreSQL Syntax)

**Equivalent to CAST:**
```sql
SELECT
  '123'::INTEGER,
  123::VARCHAR,
  3.14159::DECIMAL(5,2),
  DATE '2024-03-15'::VARCHAR;
```

---

## Type Functions

### typeof(x) - Get Type Name

**Signature:** `typeof(x) → varchar`

**Example:**
```sql
SELECT
  typeof(123),              -- 'integer'
  typeof('hello'),          -- 'varchar'
  typeof(ARRAY[1,2]),       -- 'array(integer)'
  typeof(ROW(1, 'a'));      -- 'row(integer,varchar(1))'
```

---

## Performance Considerations

1. **Numeric Precision**: Use DECIMAL for money, not DOUBLE
2. **String Length**: Limit VARCHAR length when possible for performance
3. **Timezone Handling**: Store timestamps as TIMESTAMP WITH TIME ZONE
4. **NULL Overhead**: NULL checks have minimal performance impact
5. **Type Coercion**: Avoid implicit conversions in WHERE clauses

---

## Common Type Patterns

### Phone Numbers
```sql
SELECT phone::VARCHAR(20) FROM contacts;
```

### Zip Codes
```sql
SELECT LPAD(zip::VARCHAR, 5, '0') FROM addresses;
```

### Prices
```sql
SELECT CAST(amount AS DECIMAL(10, 2)) FROM orders;
```

### Dates with Time
```sql
SELECT CAST(created_at AS TIMESTAMP WITH TIME ZONE) FROM events;
```

### Structured Data
```sql
SELECT
  ROW(user_id, user_name, email) AS user,
  ARRAY[tag1, tag2, tag3] AS tags,
  CAST(metadata AS JSON) AS properties
FROM users;
```

---

## Related Functions

- **String functions** - VARCHAR operations ([String Functions](09_STRING.md))
- **Date functions** - DATE, TIMESTAMP operations ([Date/Time Functions](11_DATETIME.md))
- **Array functions** - ARRAY operations ([Array Functions](12_ARRAY.md))
- **JSON functions** - JSON operations ([JSON Functions](14_JSON.md))
- **Type conversion** - Explicit type conversions ([Conversion Functions](04_CONVERSION.md))
