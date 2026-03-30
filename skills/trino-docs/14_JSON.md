# JSON Functions in Trino

JSON functions parse, query, generate, and manipulate JSON data. Trino supports both SQL/JSON standard functions and legacy functions.

---

## JSON Data Type

JSON values in Trino are represented as VARCHAR. JSON functions validate and transform JSON strings.

**Common JSON Types:**
- Object: `{"key": "value"}`
- Array: `[1, 2, 3]`
- String: `"hello"`
- Number: `123`, `45.67`
- Boolean: `true`, `false`
- Null: `null`

---

## SQL/JSON Standard Functions

### json_exists() - Check Path Exists

**Signature:** `JSON_EXISTS(json, path [PASSING arguments] [ON ERROR clause]) → boolean`

**Description:** Returns TRUE if JSON path evaluates to non-empty sequence, FALSE otherwise.

**Parameters:**
- `json` (VARCHAR): JSON input string
- `path` (VARCHAR): JSONPath expression

**Example:**
```sql
SELECT JSON_EXISTS('{"name":"John","age":30}', '$.name');  -- TRUE
SELECT JSON_EXISTS('{"name":"John"}', '$.email');          -- FALSE
SELECT JSON_EXISTS('[1,2,3]', '$[1]');                     -- TRUE

-- With error handling
SELECT JSON_EXISTS('{"a":1}', '$.b' NULL ON ERROR);        -- FALSE
SELECT JSON_EXISTS('invalid', '$.a' FALSE ON ERROR);       -- FALSE
```

---

### json_query() - Extract JSON Value

**Signature:** `JSON_QUERY(json, path [PASSING arguments] [RETURNING type] [WRAPPER options] [QUOTES options] [ON EMPTY/ERROR]) → varchar/varbinary`

**Description:** Extracts JSON value at path expression. Returns JSON as string or binary.

**Example:**
```sql
SELECT JSON_QUERY('{"user":{"name":"John"}}', '$.user');
-- Returns: '{"name":"John"}'

SELECT JSON_QUERY('{"items":[1,2,3]}', '$.items');
-- Returns: '[1,2,3]'

SELECT JSON_QUERY('{"a":1}', '$.b' NULL ON EMPTY);  -- NULL if path empty
```

---

### json_value() - Extract Scalar Value

**Signature:** `JSON_VALUE(json, path [PASSING arguments] [RETURNING type] [ON EMPTY/ERROR]) → sql_type`

**Description:** Extracts scalar SQL value from JSON. Converts JSON to SQL type.

**Parameters:**
- `json` (VARCHAR): JSON input
- `path` (VARCHAR): JSONPath expression
- `RETURNING type` (optional): Target SQL type (VARCHAR, INTEGER, DECIMAL, etc.)

**Example:**
```sql
SELECT JSON_VALUE('{"name":"John","age":30}', '$.name');   -- 'John'
SELECT JSON_VALUE('{"age":30}', '$.age' RETURNING INTEGER); -- 30
SELECT JSON_VALUE('{"price":19.99}', '$.price' RETURNING DECIMAL(5,2)); -- 19.99
SELECT JSON_VALUE('{"exists":true}', '$.exists' RETURNING BOOLEAN); -- TRUE
```

---

### json_table() - Shred JSON to Rows

**Signature:** `JSON_TABLE(json, path COLUMNS (column_definitions) [PLAN clause] [ON ERROR]) → TABLE`

**Description:** Transforms JSON into tabular format with specified columns.

**Example:**
```sql
SELECT *
FROM JSON_TABLE(
  '[{"id":1,"name":"John"},{"id":2,"name":"Jane"}]',
  '$[*]'
  COLUMNS (
    id INTEGER PATH '$.id',
    name VARCHAR PATH '$.name'
  )
) AS t;

-- Returns table:
-- | id | name |
-- |  1 | John |
-- |  2 | Jane |
```

---

## JSON Generation Functions

### json_array() - Create JSON Array

**Signature:** `JSON_ARRAY([elements] [NULL/ABSENT ON NULL] [RETURNING type]) → varchar/varbinary`

**Description:** Creates JSON array from SQL values.

**Example:**
```sql
SELECT JSON_ARRAY(1, 2, 3);                      -- '[1,2,3]'
SELECT JSON_ARRAY('a', 'b', 'c');                -- '["a","b","c"]'
SELECT JSON_ARRAY(1, NULL, 3);                   -- '[1,null,3]'
SELECT JSON_ARRAY(1, NULL, 3 NULL ON NULL);      -- '[1,3]' (ignores NULLs)
```

---

### json_object() - Create JSON Object

**Signature:** `JSON_OBJECT([key_value_pairs] [NULL/ABSENT ON NULL] [UNIQUE KEYS] [RETURNING type]) → varchar/varbinary`

**Description:** Creates JSON object from key-value pairs.

**Example:**
```sql
SELECT JSON_OBJECT('name', 'John', 'age', 30);
-- '{"name":"John","age":30}'

SELECT JSON_OBJECT('a', 1, 'b', NULL);
-- '{"a":1,"b":null}'

SELECT JSON_OBJECT('a', 1, 'b', NULL NULL ON NULL);
-- '{"a":1}' (omits NULL values)
```

---

## Legacy JSON Functions

### json_parse() - Parse String to JSON

**Signature:** `json_parse(s: varchar) → json`

**Description:** Parses JSON string. Throws error if invalid JSON.

**Example:**
```sql
SELECT json_parse('{"name":"John"}');
SELECT json_parse('[1, 2, 3]');
```

---

### json_format() - Format JSON to String

**Signature:** `json_format(j: json) → varchar`

**Description:** Serializes JSON value to RFC 7159-compliant string.

**Example:**
```sql
SELECT json_format(json_parse('{"a":1}'));       -- '{"a":1}'
```

---

### json_extract() - Extract by JSONPath

**Signature:** `json_extract(j: json, path: varchar) → json`

**Description:** Evaluates JSONPath-like expression (legacy function).

**Example:**
```sql
SELECT json_extract(json_parse('{"a":{"b":1}}'), '$.a.b');  -- 1
SELECT json_extract(json_parse('[1,2,3]'), '$[1]');         -- 2
```

---

### json_extract_scalar() - Extract as String

**Signature:** `json_extract_scalar(j: json, path: varchar) → varchar`

**Description:** Extracts value as string, removing JSON quotes.

**Example:**
```sql
SELECT json_extract_scalar(json_parse('{"name":"John"}'), '$.name');
-- 'John' (without quotes)

SELECT json_extract_scalar(json_parse('{"age":30}'), '$.age');
-- '30' (as string)
```

---

### json_array_contains() - Check Array Membership

**Signature:** `json_array_contains(j: json, value: varchar) → boolean`

**Description:** Tests if JSON array contains specified value.

**Example:**
```sql
SELECT json_array_contains(json_parse('[1,2,3]'), '2');     -- TRUE
SELECT json_array_contains(json_parse('["a","b"]'), '"a"'); -- TRUE
```

---

### json_array_get() - Get Array Element

**Signature:** `json_array_get(j: json, idx: integer) → json`

**Description:** Returns element at 0-based index from JSON array.

**Example:**
```sql
SELECT json_array_get(json_parse('[10,20,30]'), 0);  -- 10
SELECT json_array_get(json_parse('[10,20,30]'), 1);  -- 20
```

---

### json_array_length() - Array Size

**Signature:** `json_array_length(j: json) → integer`

**Description:** Returns number of elements in JSON array.

**Example:**
```sql
SELECT json_array_length(json_parse('[1,2,3,4]'));   -- 4
SELECT json_array_length(json_parse('{"a":1}'));     -- NULL (not an array)
```

---

### json_size() - JSON Value Size

**Signature:** `json_size(j: json) → integer`

**Description:** Returns size: member count for objects, length for arrays.

**Example:**
```sql
SELECT json_size(json_parse('{"a":1,"b":2}'));      -- 2 (two members)
SELECT json_size(json_parse('[1,2,3]'));            -- 3 (three elements)
SELECT json_size(json_parse('"hello"'));            -- NULL (scalar)
```

---

## JSON Type Checking

### is_json_scalar() - Check if Scalar

**Signature:** `is_json_scalar(j: json) → boolean`

**Description:** Returns TRUE if JSON value is scalar (not object or array).

**Example:**
```sql
SELECT is_json_scalar(json_parse('123'));           -- TRUE
SELECT is_json_scalar(json_parse('"string"'));      -- TRUE
SELECT is_json_scalar(json_parse('true'));          -- TRUE
SELECT is_json_scalar(json_parse('{"a":1}'));       -- FALSE (object)
SELECT is_json_scalar(json_parse('[1,2,3]'));       -- FALSE (array)
```

---

## JSON Type Conversions

### Cast to JSON

**Signature:** `CAST(value AS JSON)`

**Description:** Converts SQL type to JSON representation.

**Supported Types:**
- BOOLEAN → `true` or `false`
- TINYINT, SMALLINT, INTEGER, BIGINT, DECIMAL → JSON number
- REAL, DOUBLE → JSON number
- VARCHAR → JSON string (with quotes)
- ARRAY → JSON array
- MAP → JSON object
- ROW → JSON object

**Example:**
```sql
SELECT CAST(true AS JSON);              -- 'true'
SELECT CAST(42 AS JSON);                -- '42'
SELECT CAST('hello' AS JSON);           -- '"hello"'
SELECT CAST(ARRAY[1,2,3] AS JSON);      -- '[1,2,3]'
```

---

### Cast from JSON

**Signature:** `CAST(json_value AS target_type)`

**Description:** Converts JSON to SQL type with validation.

**Example:**
```sql
SELECT CAST(json_parse('42') AS INTEGER);         -- 42
SELECT CAST(json_parse('"hello"') AS VARCHAR);    -- 'hello'
SELECT CAST(json_parse('[1,2,3]') AS ARRAY(INTEGER)); -- [1,2,3]
SELECT CAST(json_parse('{"a":1}') AS MAP(VARCHAR, INTEGER)); -- {a: 1}
```

---

## Practical JSON Examples

### Parse JSON and Extract Fields

```sql
SELECT
  id,
  JSON_VALUE(data, '$.name' RETURNING VARCHAR) AS name,
  JSON_VALUE(data, '$.age' RETURNING INTEGER) AS age,
  JSON_VALUE(data, '$.email' RETURNING VARCHAR) AS email
FROM users
WHERE JSON_EXISTS(data, '$.name');
```

### Flatten Nested JSON

```sql
SELECT
  user_id,
  item.id,
  item.quantity,
  item.price
FROM orders,
LATERAL (
  SELECT JSON_QUERY(order_data, '$.items[*]') AS items_array
) t,
LATERAL (
  SELECT *
  FROM JSON_TABLE(
    t.items_array,
    '$[*]'
    COLUMNS (
      id INTEGER PATH '$.id',
      quantity INTEGER PATH '$.qty',
      price DECIMAL(10,2) PATH '$.price'
    )
  ) AS item
);
```

### Generate JSON Response

```sql
SELECT JSON_OBJECT(
  'id', user_id,
  'name', user_name,
  'email', email,
  'roles', CAST(role_array AS JSON),
  'metadata', CAST(
    MAP_CONCAT(
      MAP(ARRAY['created'], ARRAY[CAST(created_at AS VARCHAR)]),
      MAP(ARRAY['updated'], ARRAY[CAST(updated_at AS VARCHAR)])
    ) AS JSON
  )
) AS user_json
FROM users;
```

---

## JSON Path Expressions

### Path Syntax

| Syntax | Meaning |
|--------|---------|
| `$` | Root element |
| `$.name` | Object member "name" |
| `$[0]` | Array element at index 0 |
| `$.items[*]` | All elements in "items" array |
| `$.*.field` | "field" in all object members |
| `$.**` | Recursive descent (all nested values) |

**Example:**
```sql
SELECT JSON_VALUE(
  '{"users":[{"name":"John","age":30},{"name":"Jane","age":25}]}',
  '$.users[0].name'
); -- 'John'
```

---

## Performance Considerations

1. **JSON Parsing**: Parsing JSON string is CPU-intensive, cache results when possible
2. **Path Complexity**: Simple paths ($.field) are faster than complex paths with wildcards
3. **Type Validation**: RETURNING type specification validates on extraction, adds overhead
4. **NULL Handling**: NULL ON NULL/ERROR can help filter invalid data

---

## Related Functions

- **String functions** - Work with JSON strings ([String Functions](09_STRING.md))
- **Type conversion** - CAST for JSON conversion ([Conversion Functions](04_CONVERSION.md))
- **Map functions** - Similar collection type ([Map Functions](13_MAP.md))
