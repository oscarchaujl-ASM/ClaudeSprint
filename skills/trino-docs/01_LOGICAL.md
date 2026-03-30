# Logical Operations in Trino

Logical operators evaluate boolean expressions and return boolean results. Trino implements three-valued logic with TRUE, FALSE, and NULL.

---

## Operators

### AND
**Signature:** `boolean AND boolean → boolean`

**Description:** Returns TRUE only if both operands are TRUE. If either is FALSE, returns FALSE immediately.

**Truth Table:**
```
TRUE  AND TRUE   = TRUE
TRUE  AND FALSE  = FALSE
TRUE  AND NULL   = NULL
FALSE AND TRUE   = FALSE
FALSE AND FALSE  = FALSE
FALSE AND NULL   = FALSE
NULL  AND TRUE   = NULL
NULL  AND FALSE  = FALSE
NULL  AND NULL   = NULL
```

**Example:**
```sql
SELECT * FROM orders
WHERE status = 'active' AND amount > 100;

-- Returns rows where BOTH conditions are true
```

**Notes:**
- FALSE short-circuits evaluation (if first operand is FALSE, second is not evaluated)
- NULL AND FALSE = FALSE (FALSE dominates)
- NULL AND TRUE = NULL

---

### OR
**Signature:** `boolean OR boolean → boolean`

**Description:** Returns TRUE if either operand is TRUE. Returns FALSE only if both are FALSE.

**Truth Table:**
```
TRUE  OR TRUE   = TRUE
TRUE  OR FALSE  = TRUE
TRUE  OR NULL   = TRUE
FALSE OR TRUE   = TRUE
FALSE OR FALSE  = FALSE
FALSE OR NULL   = NULL
NULL  OR TRUE   = TRUE
NULL  OR FALSE  = NULL
NULL  OR NULL   = NULL
```

**Example:**
```sql
SELECT * FROM products
WHERE category = 'electronics' OR category = 'accessories';

-- Returns rows where either condition is true
```

**Notes:**
- TRUE short-circuits evaluation (if first operand is TRUE, second is not evaluated)
- NULL OR TRUE = TRUE (TRUE dominates)
- NULL OR FALSE = NULL

---

### NOT
**Signature:** `NOT boolean → boolean`

**Description:** Returns the logical negation of a boolean value. Inverts TRUE to FALSE and FALSE to TRUE.

**Truth Table:**
```
NOT TRUE  = FALSE
NOT FALSE = TRUE
NOT NULL  = NULL
```

**Example:**
```sql
SELECT * FROM users
WHERE NOT is_deleted;

-- Returns rows where is_deleted is FALSE
```

**Notes:**
- NOT NULL = NULL (negation of unknown is unknown)
- Use sparingly; often clearer to use positive logic

---

## Three-Valued Logic Explanation

Trino uses three-valued logic because SQL databases must handle missing/unknown values (NULL).

**Logic Rules:**
- **TRUE** represents a definite true condition
- **FALSE** represents a definite false condition
- **NULL** represents an unknown or missing value

**Key Principle:** Any logical operation involving NULL produces NULL, EXCEPT:
- `TRUE OR NULL = TRUE` (TRUE dominates OR)
- `FALSE AND NULL = FALSE` (FALSE dominates AND)

**Example:**
```sql
SELECT
  NULL AND TRUE,   -- Returns NULL (unknown AND true = unknown)
  NULL AND FALSE,  -- Returns FALSE (unknown AND false = false)
  NULL OR TRUE,    -- Returns TRUE (unknown OR true = true)
  NULL OR FALSE;   -- Returns NULL (unknown OR false = unknown)
```

---

## Common Patterns

### Combining Multiple Conditions
```sql
-- Using AND with multiple conditions
SELECT * FROM sales
WHERE year = 2024
  AND month IN (1, 2, 3)
  AND amount > 500
  AND status = 'completed';
```

### Combining with OR
```sql
-- Using OR with multiple conditions
SELECT * FROM customers
WHERE country = 'USA'
  OR country = 'Canada'
  OR country = 'Mexico';
```

### Combining AND with OR (Careful with precedence!)
```sql
-- AND has higher precedence than OR
-- This means (A AND B) OR C
SELECT * FROM transactions
WHERE category = 'transfer'
  AND amount > 1000
  OR status = 'fraud_detected';

-- Explicit parentheses for clarity:
SELECT * FROM transactions
WHERE (category = 'transfer' AND amount > 1000)
  OR status = 'fraud_detected';
```

### Using NOT
```sql
-- Negative conditions
SELECT * FROM orders
WHERE NOT is_cancelled
  AND NOT is_pending;

-- Equivalent positive logic (often clearer):
SELECT * FROM orders
WHERE status = 'completed'
  AND fulfillment_status = 'shipped';
```

---

## Performance Considerations

1. **Short-Circuit Evaluation**: Place most restrictive conditions first
   ```sql
   -- Good: filters out early
   SELECT * FROM large_table
   WHERE age > 65 AND city = 'NYC';

   -- Less efficient: evaluates expensive condition first
   SELECT * FROM large_table
   WHERE EXPENSIVE_FUNCTION(column) = true AND age > 65;
   ```

2. **NULL Handling**: Be explicit about NULL handling for clarity
   ```sql
   -- Problematic: NULL values excluded silently
   SELECT * FROM users
   WHERE age > 18;  -- Excludes rows where age IS NULL

   -- Clear: explicitly handle NULLs
   SELECT * FROM users
   WHERE age > 18 OR age IS NULL;
   ```

3. **Complexity**: Deeply nested boolean logic can impact readability
   ```sql
   -- Use CASE for complex logic:
   SELECT
     customer_id,
     CASE
       WHEN age < 13 THEN 'child'
       WHEN age < 18 THEN 'teen'
       WHEN age < 65 THEN 'adult'
       ELSE 'senior'
     END AS age_group
   FROM customers;
   ```

---

## Related Functions

- **CASE** - Conditional expressions ([Conditional Functions](03_CONDITIONAL.md))
- **COALESCE** - NULL replacement ([Conditional Functions](03_CONDITIONAL.md))
- **Comparison operators** - Greater than, equal to, etc. ([Comparison Functions](02_COMPARISON.md))

---

## Type Compatibility

Logical operators only work with BOOLEAN types:
- Input: BOOLEAN values or expressions that evaluate to BOOLEAN
- Output: BOOLEAN (TRUE, FALSE, or NULL)

Use comparison operators to convert other types to BOOLEAN:
```sql
-- WRONG: integers are not boolean
WHERE 5 AND 10;  -- ERROR

-- CORRECT: create boolean with comparison
WHERE count > 5 AND amount >= 10;
```
