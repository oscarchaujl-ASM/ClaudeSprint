# Comparison Functions and Operators in Trino

Comparison operators evaluate two values and return a boolean result (TRUE, FALSE, or NULL).

---

## Basic Comparison Operators

### Equality and Inequality

**Signature:** `T = T → boolean` and `T <> T → boolean`

| Operator | Name | Example | Result |
|----------|------|---------|--------|
| `=` | Equal to | `5 = 5` | TRUE |
| `<>` or `!=` | Not equal to | `5 <> 3` | TRUE |

**NULL Behavior:**
```sql
SELECT
  NULL = NULL,      -- Returns NULL (unknown = unknown is unknown)
  NULL <> 5,        -- Returns NULL
  5 = 5,            -- Returns TRUE
  5 <> 5;           -- Returns FALSE
```

**Example:**
```sql
SELECT * FROM users WHERE email = 'john@example.com';
SELECT * FROM products WHERE status <> 'discontinued';
```

---

### Ordering Comparisons

**Signature:** `T < T → boolean`, `T > T → boolean`, `T <= T → boolean`, `T >= T → boolean`

| Operator | Name | Example | Result |
|----------|------|---------|--------|
| `<` | Less than | `3 < 5` | TRUE |
| `>` | Greater than | `5 > 3` | TRUE |
| `<=` | Less than or equal | `5 <= 5` | TRUE |
| `>=` | Greater than or equal | `5 >= 3` | TRUE |

**NULL Behavior:**
```sql
SELECT
  NULL < 5,         -- Returns NULL
  5 > NULL,         -- Returns NULL
  NULL <= NULL;     -- Returns NULL
```

**Example:**
```sql
SELECT * FROM sales WHERE amount > 1000;
SELECT * FROM orders WHERE created_date >= '2024-01-01';
SELECT * FROM users WHERE age <= 30;
```

---

## BETWEEN Operator

**Signature:** `value BETWEEN min AND max → boolean`

**Description:** Tests whether a value falls within an inclusive range. Equivalent to `(value >= min AND value <= max)`.

**Parameters:**
- `value` (T): The value to test
- `min` (T): The minimum boundary (inclusive)
- `max` (T): The maximum boundary (inclusive)

**Return:** BOOLEAN

**Example:**
```sql
SELECT 3 BETWEEN 2 AND 6;                    -- TRUE
SELECT 'b' BETWEEN 'a' AND 'c';              -- TRUE
SELECT DATE '2024-03-15' BETWEEN DATE '2024-01-01' AND DATE '2024-12-31';  -- TRUE

-- With NOT
SELECT 10 NOT BETWEEN 1 AND 5;               -- TRUE
```

**SQL Equivalent:**
```sql
-- These are equivalent:
SELECT * FROM orders WHERE amount BETWEEN 100 AND 500;
SELECT * FROM orders WHERE amount >= 100 AND amount <= 500;
```

**NULL Behavior:**
```sql
SELECT NULL BETWEEN 1 AND 10;                -- NULL
SELECT 5 BETWEEN NULL AND 10;                -- NULL
SELECT 5 BETWEEN 1 AND NULL;                 -- NULL
```

---

## NULL Testing Operators

### IS NULL / IS NOT NULL

**Signature:** `value IS [NOT] NULL → boolean`

**Description:** Tests whether a value is NULL. Returns TRUE or FALSE (never NULL). This is the ONLY way to test for NULL values.

**Example:**
```sql
SELECT * FROM users WHERE email IS NULL;
SELECT * FROM products WHERE description IS NOT NULL;

-- WRONG: This will NOT work as expected
SELECT * FROM users WHERE email = NULL;  -- Returns no rows (NULL = NULL is NULL, not TRUE)
```

**NULL Behavior:**
```sql
SELECT NULL IS NULL;        -- TRUE
SELECT 5 IS NULL;           -- FALSE
SELECT NULL IS NOT NULL;    -- FALSE
SELECT 5 IS NOT NULL;       -- TRUE
```

---

### IS DISTINCT FROM / IS NOT DISTINCT FROM

**Signature:** `value IS [NOT] DISTINCT FROM value → boolean`

**Description:** Treats NULL as a known value for comparison purposes. Always returns TRUE or FALSE (never NULL). Useful for comparing values that might be NULL.

**Example:**
```sql
-- IS DISTINCT FROM: treats NULL like a value
SELECT NULL IS DISTINCT FROM NULL;         -- FALSE (NULL equals NULL here)
SELECT NULL IS DISTINCT FROM 5;            -- TRUE
SELECT 5 IS DISTINCT FROM 5;               -- FALSE

-- IS NOT DISTINCT FROM: opposite logic
SELECT NULL IS NOT DISTINCT FROM NULL;     -- TRUE
SELECT NULL IS NOT DISTINCT FROM 5;        -- FALSE
SELECT 5 IS NOT DISTINCT FROM 5;           -- TRUE
```

**Use Case:**
```sql
-- Find rows where two columns have changed
SELECT * FROM user_audit
WHERE old_value IS DISTINCT FROM new_value;

-- Find rows where value is the same (treating NULLs as equal)
SELECT * FROM snapshots
WHERE timestamp IS NOT DISTINCT FROM last_update;
```

---

## GREATEST and LEAST Functions

### greatest()

**Signature:** `greatest(value1, value2, ..., valueN) → T`

**Description:** Returns the largest value among the arguments. Ignores order of arguments. Returns NULL if any argument is NULL.

**Parameters:**
- `value1, value2, ..., valueN` (T): Values to compare (must be same type)

**Return:** Same type as inputs

**Supported Types:** DOUBLE, BIGINT, VARCHAR, TIMESTAMP, TIMESTAMP WITH TIME ZONE, DATE

**Example:**
```sql
SELECT greatest(5, 10, 3);                  -- 10
SELECT greatest('apple', 'zebra', 'banana'); -- 'zebra'
SELECT greatest(DATE '2024-01-01', DATE '2024-03-15'); -- 2024-03-15
SELECT greatest(100, NULL, 50);             -- NULL (NULL contaminates)
```

---

### least()

**Signature:** `least(value1, value2, ..., valueN) → T`

**Description:** Returns the smallest value among the arguments. Returns NULL if any argument is NULL.

**Example:**
```sql
SELECT least(5, 10, 3);                     -- 3
SELECT least('apple', 'zebra', 'banana');   -- 'apple'
SELECT least(100, NULL, 50);                -- NULL
```

---

## Pattern Matching: LIKE

**Signature:** `string LIKE pattern [ESCAPE escape_char] → boolean`

**Description:** Performs case-sensitive pattern matching using wildcards. Supports `_` (single character) and `%` (zero or more characters).

**Parameters:**
- `string` (VARCHAR): The string to match
- `pattern` (VARCHAR): The pattern with wildcards
- `escape_char` (CHAR, optional): Character to escape special characters

**Return:** BOOLEAN

**Wildcards:**
- `%` matches any sequence of zero or more characters
- `_` matches exactly one character
- All other characters match themselves (case-sensitive)

**Example:**
```sql
SELECT 'hello' LIKE 'h%';                   -- TRUE
SELECT 'hello' LIKE 'h_llo';                -- TRUE
SELECT 'hello' LIKE 'H%';                   -- FALSE (case-sensitive)
SELECT 'test_123' LIKE 'test\_%' ESCAPE '\'; -- TRUE (escaped underscore)
```

**Common Patterns:**
```sql
-- Find email addresses
WHERE email LIKE '%@%.%'

-- Find phone numbers (format: 123-456-7890)
WHERE phone LIKE '___-___-____'

-- Find strings starting with specific prefix
WHERE product_code LIKE 'PROD-%'

-- Find strings ending with specific suffix
WHERE filename LIKE '%.pdf'

-- Match any version pattern
WHERE version LIKE '2.0%'
```

**NULL Behavior:**
```sql
SELECT NULL LIKE 'pattern';                 -- NULL
SELECT 'value' LIKE NULL;                   -- NULL
```

---

## Quantified Comparisons

**Signature:** `expression operator quantifier (subquery) → boolean`

### ANY / SOME

**Syntax:** `expression operator ANY (subquery)` or `expression operator SOME (subquery)`

**Description:** Returns TRUE if the comparison is TRUE for any value in the subquery result. SOME is an alias for ANY.

**Operators:** `=`, `<>`, `<`, `>`, `<=`, `>=`

**Example:**
```sql
-- Find orders with amounts greater than any order in 2023
SELECT * FROM orders
WHERE amount > ANY (
  SELECT amount FROM orders WHERE year = 2023
);

-- Equivalent to IN for equality
SELECT * FROM customers
WHERE country = ANY (SELECT country FROM top_markets);
-- Is equivalent to:
SELECT * FROM customers
WHERE country IN (SELECT country FROM top_markets);
```

---

### ALL

**Syntax:** `expression operator ALL (subquery)`

**Description:** Returns TRUE if the comparison is TRUE for all values in the subquery result.

**Example:**
```sql
-- Find salaries greater than ALL historical minimum wages
SELECT * FROM employees
WHERE salary > ALL (
  SELECT minimum_wage FROM historical_wages
);

-- Find orders with amounts greater than all orders from 2020
SELECT * FROM orders
WHERE amount > ALL (
  SELECT amount FROM orders WHERE year = 2020
);
```

---

## IN / NOT IN Operator

**Signature:** `value [NOT] IN (value_list or subquery) → boolean`

**Description:** Tests whether a value matches any value in a list or subquery result. Equivalent to `value = ANY (...)`.

**Example:**
```sql
SELECT * FROM customers
WHERE country IN ('USA', 'Canada', 'Mexico');

SELECT * FROM orders
WHERE status IN (
  SELECT status FROM active_statuses
);

SELECT * FROM products
WHERE category NOT IN ('discontinued', 'pending_review');
```

**NULL Behavior:**
```sql
SELECT NULL IN (1, 2, NULL);                -- NULL (unknown in list)
SELECT 5 IN (1, 2, NULL);                   -- NULL (5 not found, but NULL present)
SELECT 1 IN (1, 2, NULL);                   -- TRUE (found a match)
```

---

## Performance Considerations

1. **Index Usage**: Comparison operators can use indexes effectively
   ```sql
   -- Good: uses index on created_date
   SELECT * FROM logs WHERE created_date > '2024-01-01';
   ```

2. **BETWEEN vs AND**: BETWEEN is often optimized by query planner
   ```sql
   SELECT * FROM sales WHERE amount BETWEEN 100 AND 500;
   ```

3. **NULL Comparisons**: IS NULL/IS NOT NULL are efficient
   ```sql
   SELECT * FROM users WHERE email IS NULL;  -- Efficient
   ```

4. **LIKE Patterns**: Leading wildcards prevent index usage
   ```sql
   -- Good: uses index
   SELECT * FROM products WHERE name LIKE 'Widget%';

   -- Bad: full table scan
   SELECT * FROM products WHERE name LIKE '%Widget%';
   ```

---

## Type Compatibility

Comparisons require compatible types or implicit type conversion:
- Numeric types can be compared with each other
- Strings can be compared with strings
- Dates/timestamps can be compared with dates/timestamps
- NULL can be compared with any type (result is NULL)

---

## Related Functions

- **Logical operators** - Combine comparisons ([Logical Functions](01_LOGICAL.md))
- **Conditional expressions** - Use comparisons in CASE statements ([Conditional Functions](03_CONDITIONAL.md))
- **String functions** - For text comparisons ([String Functions](09_STRING.md))
- **Date functions** - For temporal comparisons ([Date/Time Functions](11_DATETIME.md))
