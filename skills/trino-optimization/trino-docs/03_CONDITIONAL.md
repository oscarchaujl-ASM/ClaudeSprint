# Conditional Functions in Trino

Conditional functions control logic flow and handle NULL values in SQL expressions.

---

## CASE Expression

**Signature:** `CASE WHEN condition THEN result [WHEN ...] [ELSE else_result] END`

**Description:** Evaluates conditions sequentially and returns result for first TRUE condition.

### Simple CASE (Equality)

**Syntax:**
```sql
CASE expression
  WHEN value1 THEN result1
  WHEN value2 THEN result2
  ...
  [ELSE else_result]
END
```

**Example:**
```sql
SELECT
  name,
  CASE status
    WHEN 'active' THEN 'Active'
    WHEN 'pending' THEN 'Pending'
    WHEN 'inactive' THEN 'Inactive'
    ELSE 'Unknown'
  END AS status_label
FROM users;
```

---

### Searched CASE (Conditions)

**Syntax:**
```sql
CASE
  WHEN condition1 THEN result1
  WHEN condition2 THEN result2
  ...
  [ELSE else_result]
END
```

**Example:**
```sql
SELECT
  salary,
  CASE
    WHEN salary >= 100000 THEN 'Senior'
    WHEN salary >= 60000 THEN 'Mid-level'
    WHEN salary >= 40000 THEN 'Junior'
    ELSE 'Intern'
  END AS salary_band
FROM employees;
```

**Complex Conditions:**
```sql
SELECT
  order_id,
  amount,
  CASE
    WHEN status = 'completed' AND amount > 1000 THEN 'High Value'
    WHEN status = 'completed' THEN 'Completed'
    WHEN status = 'pending' AND amount < 100 THEN 'Low Value Pending'
    WHEN status = 'pending' THEN 'Pending'
    ELSE 'Other'
  END AS order_category
FROM orders;
```

---

## NULL Handling Functions

### COALESCE - Return First Non-NULL

**Signature:** `COALESCE(value1, value2, ..., valueN) → T`

**Description:** Returns first non-NULL value from left to right.

**Example:**
```sql
SELECT COALESCE(phone, email, 'No contact') AS contact_info FROM users;

-- Replace NULLs with default values
SELECT
  name,
  COALESCE(nickname, first_name, 'Unknown') AS display_name,
  COALESCE(phone, 'No phone'),
  COALESCE(address, 'Address not provided')
FROM customers;
```

**Type Coercion:**
```sql
-- All values must be compatible type
SELECT COALESCE(NULL, NULL, 'text', 123); -- ERROR: mixed types

-- Use CAST for different types
SELECT COALESCE(NULL, CAST(123 AS VARCHAR), 'text');
```

---

### NULLIF - Return NULL on Condition

**Signature:** `NULLIF(value1, value2) → T or NULL`

**Description:** Returns NULL if value1 equals value2, otherwise returns value1.

**Example:**
```sql
-- Avoid division by zero
SELECT total / NULLIF(count, 0) AS average FROM stats;

-- Replace specific values with NULL
SELECT NULLIF(status, 'unknown') AS status FROM orders;

-- Detect changes
SELECT
  product_id,
  NULLIF(old_price, new_price) AS price_changed
FROM price_updates;
```

---

### IFNULL - Alternative Syntax

**Signature:** `IFNULL(value, replacement) → T`

**Description:** Returns replacement if value is NULL, otherwise returns value. Same as `COALESCE(value, replacement)`.

**Example:**
```sql
SELECT IFNULL(nickname, first_name) AS display_name FROM users;
SELECT IFNULL(phone, 'No phone') FROM contacts;
```

---

## IF Expression

**Signature:** `IF(condition, true_result, false_result) → T`

**Description:** Simple if-then-else. Returns true_result if condition is TRUE, false_result otherwise.

**Example:**
```sql
SELECT
  name,
  IF(age >= 18, 'Adult', 'Minor') AS age_category
FROM users;

SELECT
  order_id,
  IF(amount > 100, 'Large', 'Small') AS order_size
FROM orders;

-- Nested IF
SELECT
  salary,
  IF(
    salary >= 100000,
    'Senior',
    IF(salary >= 60000, 'Mid-level', 'Junior')
  ) AS level
FROM employees;
```

---

## NULL Predicates

### IS NULL / IS NOT NULL

**Signature:** `value IS NULL → boolean` or `value IS NOT NULL → boolean`

**Description:** Tests whether value is NULL. Only way to test for NULL values.

**Example:**
```sql
SELECT * FROM users WHERE email IS NULL;
SELECT * FROM orders WHERE phone IS NOT NULL;

-- Combine with CASE
SELECT
  CASE
    WHEN email IS NULL THEN 'No email'
    WHEN phone IS NULL THEN 'No phone'
    ELSE 'Has contact'
  END AS contact_status
FROM customers;
```

---

### IS DISTINCT FROM / IS NOT DISTINCT FROM

**Signature:** `value1 IS [NOT] DISTINCT FROM value2 → boolean`

**Description:** Treats NULL as a known value for comparison.

**Example:**
```sql
-- Find rows where value changed (or appeared/disappeared)
SELECT * FROM snapshots
WHERE old_value IS DISTINCT FROM new_value;

-- Find unchanged values (treating NULLs as equal)
SELECT * FROM archives
WHERE original IS NOT DISTINCT FROM current;
```

---

## Advanced Conditional Patterns

### CASE in Aggregation (Conditional Aggregates)

**Example:**
```sql
SELECT
  count(*) AS total_orders,
  sum(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed_orders,
  sum(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) AS pending_orders,
  sum(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled_orders
FROM orders;

-- Revenue by category
SELECT
  sum(CASE WHEN category = 'electronics' THEN amount ELSE 0 END) AS electronics_revenue,
  sum(CASE WHEN category = 'clothing' THEN amount ELSE 0 END) AS clothing_revenue,
  sum(CASE WHEN category = 'food' THEN amount ELSE 0 END) AS food_revenue
FROM sales;
```

---

### CASE in GROUP BY

**Example:**
```sql
SELECT
  CASE
    WHEN age < 18 THEN 'Minor'
    WHEN age < 65 THEN 'Adult'
    ELSE 'Senior'
  END AS age_group,
  count(*) AS count
FROM users
GROUP BY CASE
  WHEN age < 18 THEN 'Minor'
  WHEN age < 65 THEN 'Adult'
  ELSE 'Senior'
END;
```

---

### CASE with JOINs

**Example:**
```sql
SELECT
  u.user_id,
  u.name,
  CASE
    WHEN p.subscription = 'premium' THEN 'Has Premium'
    WHEN p.subscription = 'free' THEN 'Free User'
    WHEN p.subscription IS NULL THEN 'No Subscription'
    ELSE 'Other'
  END AS subscription_status
FROM users u
LEFT JOIN plans p ON u.plan_id = p.id;
```

---

## NULL Handling Best Practices

### Problem: Silent NULL Propagation

```sql
-- BAD: NULLs silently propagate
SELECT
  user_id,
  first_name || ' ' || last_name AS full_name  -- NULLs break this
FROM users;

-- GOOD: Handle NULLs explicitly
SELECT
  user_id,
  COALESCE(first_name, '') || ' ' || COALESCE(last_name, '') AS full_name
FROM users;

-- BETTER: Use CASE for clarity
SELECT
  user_id,
  CASE
    WHEN first_name IS NOT NULL AND last_name IS NOT NULL
      THEN first_name || ' ' || last_name
    WHEN first_name IS NOT NULL THEN first_name
    WHEN last_name IS NOT NULL THEN last_name
    ELSE 'Unknown Name'
  END AS full_name
FROM users;
```

---

### Problem: Comparing with NULL

```sql
-- BAD: This never returns rows with NULL status
SELECT * FROM orders WHERE status = 'completed' OR status = 'pending';
-- Missing: orders where status IS NULL

-- GOOD: Explicitly handle NULLs
SELECT * FROM orders
WHERE status IN ('completed', 'pending') OR status IS NULL;

-- BETTER: Use CASE to be explicit
SELECT * FROM orders
WHERE CASE
  WHEN status IN ('completed', 'pending') THEN TRUE
  WHEN status IS NULL THEN TRUE
  ELSE FALSE
END;
```

---

### Problem: Aggregating with NULLs

```sql
-- BAD: Average includes effect of NULLs
SELECT avg(rating) FROM reviews;  -- NULLs ignored, but unclear

-- GOOD: Make NULL handling explicit
SELECT
  avg(rating) AS avg_rating,
  count(rating) AS rated_count,
  count(*) AS total_reviews,
  count(*) - count(rating) AS unrated_count
FROM reviews;
```

---

## Type Coercion in Conditions

**Example:**
```sql
-- WRONG: Can't compare different types
SELECT CASE
  WHEN 5 THEN 'true'   -- ERROR: WHEN expects boolean
  ELSE 'false'
END;

-- CORRECT: Create boolean with comparison
SELECT CASE
  WHEN amount > 100 THEN 'Large'
  WHEN amount > 50 THEN 'Medium'
  ELSE 'Small'
END;

-- CORRECT: Explicit boolean column
SELECT CASE
  WHEN is_active THEN 'Active'
  ELSE 'Inactive'
END;
```

---

## Performance Considerations

1. **Condition Order**: Place most likely conditions first for CASE efficiency
   ```sql
   -- Better: common case first
   CASE
     WHEN status = 'completed' THEN 'Completed'
     WHEN status = 'pending' THEN 'Pending'
     ...
   END
   ```

2. **COALESCE vs IF**: Both are optimized, choose for clarity
   ```sql
   -- These are similar in performance
   COALESCE(col1, col2, 'default')
   IF(col1 IS NOT NULL, col1, IF(col2 IS NOT NULL, col2, 'default'))
   ```

3. **Subquery Conditions**: Avoid correlated subqueries in CASE
   ```sql
   -- Slow: subquery evaluated for each row
   CASE WHEN id IN (SELECT id FROM large_table) THEN ... END

   -- Better: Use JOIN
   LEFT JOIN large_table t ON orders.id = t.id
   CASE WHEN t.id IS NOT NULL THEN ... END
   ```

---

## Related Functions

- **Comparison operators** - Used in CASE conditions ([Comparison Functions](02_COMPARISON.md))
- **Logical operators** - Combine conditions ([Logical Functions](01_LOGICAL.md))
- **String functions** - CONCAT with COALESCE ([String Functions](09_STRING.md))
