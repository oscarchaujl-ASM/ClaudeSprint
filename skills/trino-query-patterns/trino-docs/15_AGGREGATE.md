# Aggregate Functions in Trino

Aggregate functions compute a single result value from multiple input rows. They're used with GROUP BY for group-level aggregations.

---

## Basic Aggregate Functions

### count(*) - Count All Rows

**Signature:** `count(*) → bigint`

**Description:** Returns the number of rows, including rows with NULLs. Used without column specification.

**Example:**
```sql
SELECT count(*) FROM users;             -- Total rows
SELECT count(*) FROM orders WHERE status = 'completed'; -- Completed orders

-- With GROUP BY
SELECT department, count(*) FROM employees GROUP BY department;
```

---

### count(x) - Count Non-NULL Values

**Signature:** `count(x) → bigint`

**Description:** Returns count of non-NULL values in column.

**Example:**
```sql
SELECT count(email) FROM users;         -- Users with email (not NULL)
SELECT count(phone) FROM contacts;      -- Contacts with phone number
```

---

### count_if(x) - Count TRUE Values

**Signature:** `count_if(x: boolean) → bigint`

**Description:** Counts number of TRUE boolean values (ignores FALSE and NULL).

**Example:**
```sql
SELECT count_if(is_active) FROM users;  -- Count active users
SELECT count_if(amount > 100) FROM orders; -- Orders over 100
```

---

## Sum and Average

### sum(x) - Total

**Signature:** `sum(x: numeric) → numeric (same type as input)`

**Description:** Returns sum of all values (ignores NULLs).

**Example:**
```sql
SELECT sum(amount) FROM orders;         -- Total order amount
SELECT sum(quantity) FROM order_items;  -- Total items
SELECT department, sum(salary) FROM employees GROUP BY department;
```

**NULL Handling:**
```sql
SELECT sum(NULL);                       -- NULL (no values to sum)
SELECT sum(amount) FROM orders WHERE id IN (1, 2);  -- Ignores NULLs
```

---

### avg(x) - Average

**Signature:** `avg(x: numeric) → double`

**Description:** Returns arithmetic mean (sum / count of non-NULL values).

**Example:**
```sql
SELECT avg(amount) FROM orders;         -- Average order amount
SELECT avg(price) FROM products;        -- Average product price
SELECT department, avg(salary) FROM employees GROUP BY department;
```

---

## Min and Max

### min(x) - Minimum Value

**Signature:** `min(x: comparable) → same type as input`

**Description:** Returns smallest value (ignores NULLs).

**Example:**
```sql
SELECT min(price) FROM products;        -- Cheapest item
SELECT min(created_at) FROM orders;     -- Oldest order date
SELECT department, min(salary) FROM employees GROUP BY department;
```

---

### max(x) - Maximum Value

**Signature:** `max(x: comparable) → same type as input`

**Description:** Returns largest value (ignores NULLs).

**Example:**
```sql
SELECT max(price) FROM products;        -- Most expensive item
SELECT max(amount) FROM transactions;   -- Largest transaction
SELECT department, max(salary) FROM employees GROUP BY department;
```

---

### min(x, n) / max(x, n) - N Smallest/Largest Values

**Signature:** `min(x, n: integer) → array(x)` or `max(x, n: integer) → array(x)`

**Description:** Returns array of n smallest or largest values.

**Example:**
```sql
SELECT min(price, 3) FROM products;     -- 3 cheapest items
SELECT max(salary, 5) FROM employees;   -- 5 highest salaries
```

---

## Min/Max By Value

### min_by(x, y) - Value at Minimum

**Signature:** `min_by(x, y: comparable) → same type as x`

**Description:** Returns value of x where y is minimum.

**Example:**
```sql
SELECT min_by(name, age) FROM users;                -- Name of youngest user
SELECT min_by(product_name, price) FROM catalog;    -- Cheapest product name
SELECT department, min_by(employee_name, salary) FROM employees GROUP BY department;
-- Employee with lowest salary per department
```

---

### max_by(x, y) - Value at Maximum

**Signature:** `max_by(x, y: comparable) → same type as x`

**Description:** Returns value of x where y is maximum.

**Example:**
```sql
SELECT max_by(name, salary) FROM employees;         -- Name of highest earner
SELECT max_by(product_name, quantity_sold) FROM sales; -- Best-selling product
SELECT user_id, max_by(purchase_date, amount) FROM orders GROUP BY user_id;
-- Most recent high-value purchase per user
```

---

## Any Value

### any_value(x) - Arbitrary Non-NULL Value

**Signature:** `any_value(x) → same type as input`

**Description:** Returns an arbitrary non-NULL value from the group (useful with GROUP BY when all group members have same value for a column).

**Example:**
```sql
SELECT department, any_value(location) FROM employees GROUP BY department;
-- All employees in dept have same location, so any_value works

SELECT user_id, any_value(email) FROM user_sessions GROUP BY user_id;
-- Email doesn't change per user
```

---

### arbitrary(x) - Alias for any_value()

**Signature:** `arbitrary(x) → same type as input`

**Description:** Identical to `any_value()`.

---

## Boolean Aggregates

### bool_and(x) - All TRUE

**Signature:** `bool_and(x: boolean) → boolean`

**Description:** Returns TRUE only if all values are TRUE (NULL ignored).

**Example:**
```sql
SELECT bool_and(is_active) FROM users;              -- All users active?
SELECT campaign_id, bool_and(is_approved) FROM ads GROUP BY campaign_id;
-- All ads approved for each campaign?
```

---

### bool_or(x) - Any TRUE

**Signature:** `bool_or(x: boolean) → boolean`

**Description:** Returns TRUE if any value is TRUE (NULL ignored).

**Example:**
```sql
SELECT bool_or(is_premium) FROM users;              -- Any premium users?
SELECT department, bool_or(is_manager) FROM employees GROUP BY department;
-- Each department has a manager?
```

---

### every(x) - Alias for bool_and()

**Signature:** `every(x: boolean) → boolean`

**Description:** Identical to `bool_and()`.

---

## Collection Aggregates

### array_agg(x) - Collect into Array

**Signature:** `array_agg(x [ORDER BY expr]) → array(x)`

**Description:** Collects all values into an array. Order optional.

**Example:**
```sql
SELECT array_agg(tag) FROM tags;                    -- All tags as array
SELECT category, array_agg(product_name) FROM products GROUP BY category;
-- Products grouped by category

-- With ORDER BY
SELECT array_agg(name ORDER BY age) FROM users;     -- Names sorted by age
SELECT user_id, array_agg(amount ORDER BY date DESC) FROM purchases GROUP BY user_id;
-- Purchase amounts in reverse date order
```

---

### map_agg(key, value) - Collect into Map

**Signature:** `map_agg(k, v) → map(k, v)`

**Description:** Creates map from key-value pairs.

**Example:**
```sql
SELECT map_agg(key, value) FROM config;             -- Configuration map
SELECT company_id, map_agg(metric_name, metric_value) FROM metrics
GROUP BY company_id;
-- Metrics as name->value map per company
```

---

### multimap_agg(key, value) - Collect into Map of Arrays

**Signature:** `multimap_agg(k, v) → map(k, array(v))`

**Description:** Creates map where values are arrays (allows multiple values per key).

**Example:**
```sql
SELECT multimap_agg(category, product_name) FROM products;
-- {electronics: [phone, laptop], clothing: [shirt, pants]}

SELECT user_id, multimap_agg(tag, item_id) FROM user_items GROUP BY user_id;
-- Tags mapped to item arrays per user
```

---

### map_union(x) - Merge Maps

**Signature:** `map_union(x: map) → map`

**Description:** Merges all maps in a group into single map.

**Example:**
```sql
SELECT map_union(metadata) FROM documents;
-- Combine all metadata maps into one
```

---

## Histogram and Frequency

### histogram(x) - Element Frequencies

**Signature:** `histogram(x) → map(K, bigint)`

**Description:** Counts frequency of each distinct value.

**Example:**
```sql
SELECT histogram(status) FROM orders;
-- {completed: 150, pending: 30, cancelled: 5}

SELECT histogram(category) FROM products;
-- Category frequency counts
```

---

### approx_distinct(x [, e]) - Approximate Count Distinct

**Signature:** `approx_distinct(x [, e: double]) → bigint`

**Description:** Estimates number of distinct values using HyperLogLog. Much faster than count(distinct x) for large datasets.

**Parameters:**
- `x`: Column to count distinct values
- `e` (optional): Accuracy (default 0.023, lower = more accurate = slower)

**Example:**
```sql
SELECT approx_distinct(user_id) FROM events;        -- Approx unique users
SELECT approx_distinct(ip_address, 0.01) FROM logs; -- More accurate, slower
```

---

## String Aggregates

### listagg(x, separator) - Join to String

**Signature:** `listagg(x [ORDER BY expr], sep: varchar) → varchar`

**Description:** Concatenates values with separator. Similar to `array_join(array_agg(...), sep)`.

**Example:**
```sql
SELECT listagg(tag, ', ') FROM tags;                -- "tag1, tag2, tag3"
SELECT user_id, listagg(item_name, '|' ORDER BY purchase_date) FROM purchases
GROUP BY user_id;
-- Items separated by | in purchase order
```

---

## Checksum and Validation

### checksum(x) - Order-Insensitive Hash

**Signature:** `checksum(x) → varbinary`

**Description:** Computes order-insensitive checksum (useful for verifying sets of values).

**Example:**
```sql
SELECT checksum(id) FROM users;         -- Hash of all user IDs
```

---

## Statistical Aggregates

### stddev(x) / stddev_samp(x) - Sample Standard Deviation

**Signature:** `stddev(x)` or `stddev_samp(x: numeric) → double`

**Description:** Calculates sample standard deviation (divides by n-1).

**Example:**
```sql
SELECT stddev(salary) FROM employees;
SELECT department, stddev(salary) FROM employees GROUP BY department;
```

---

### stddev_pop(x) - Population Standard Deviation

**Signature:** `stddev_pop(x: numeric) → double`

**Description:** Calculates population standard deviation (divides by n).

---

### variance(x) / var_samp(x) - Sample Variance

**Signature:** `variance(x)` or `var_samp(x: numeric) → double`

**Description:** Calculates sample variance.

---

### var_pop(x) - Population Variance

**Signature:** `var_pop(x: numeric) → double`

**Description:** Calculates population variance.

---

### corr(y, x) - Correlation Coefficient

**Signature:** `corr(y: numeric, x: numeric) → double`

**Description:** Computes Pearson correlation coefficient between two variables.

**Example:**
```sql
SELECT corr(sales, marketing_spend) FROM campaigns;  -- Sales vs spend correlation
```

---

### covar_samp(y, x) - Sample Covariance

**Signature:** `covar_samp(y: numeric, x: numeric) → double`

**Description:** Sample covariance between variables.

---

### covar_pop(y, x) - Population Covariance

**Signature:** `covar_pop(y: numeric, x: numeric) → double`

**Description:** Population covariance between variables.

---

### regr_slope(y, x) - Regression Slope

**Signature:** `regr_slope(y: numeric, x: numeric) → double`

**Description:** Slope of linear regression line (y = slope*x + intercept).

---

### regr_intercept(y, x) - Regression Intercept

**Signature:** `regr_intercept(y: numeric, x: numeric) → double`

**Description:** Y-intercept of linear regression line.

---

## Advanced Features

### FILTER Clause - Conditional Aggregation

**Syntax:** `agg_function() FILTER (WHERE condition)`

**Description:** Applies filter before aggregation (more efficient than WHERE in subquery).

**Example:**
```sql
SELECT
  count(*) AS total_orders,
  count(*) FILTER (WHERE status = 'completed') AS completed_orders,
  sum(amount) FILTER (WHERE status = 'completed') AS completed_revenue
FROM orders;
```

---

### ORDER BY in Aggregates

**Syntax:** `agg_function(...) ORDER BY expr [ASC|DESC]`

**Description:** Controls order for aggregates like `array_agg()`, `listagg()`.

**Example:**
```sql
SELECT array_agg(name ORDER BY age DESC) FROM users;
-- Names in reverse age order
```

---

### GROUP BY Aggregation

**Syntax:** `SELECT ... GROUP BY columns`

**Description:** Groups rows and applies aggregates per group.

**Example:**
```sql
SELECT
  department,
  count(*) AS employee_count,
  avg(salary) AS avg_salary,
  max(salary) AS max_salary
FROM employees
GROUP BY department
ORDER BY avg_salary DESC;
```

---

### HAVING Clause - Filter Groups

**Syntax:** `... GROUP BY ... HAVING aggregate_condition`

**Description:** Filters groups after aggregation (like WHERE but for groups).

**Example:**
```sql
SELECT
  category,
  count(*) AS product_count,
  avg(price) AS avg_price
FROM products
GROUP BY category
HAVING count(*) > 5 AND avg(price) > 50
ORDER BY product_count DESC;
```

---

## NULL Handling

Most aggregates ignore NULL values:
```sql
SELECT
  sum(amount),      -- NULLs ignored
  count(amount),    -- NULLs not counted
  count(*),         -- All rows counted
  array_agg(tag)    -- NULLs included in array
FROM orders;
```

Exception: `count_if()` and boolean aggregates treat NULL as FALSE.

---

## Performance Considerations

1. **approx_distinct()**: Use for cardinality estimation instead of count(distinct)
2. **Sorted aggregates**: ORDER BY in aggregate adds sorting cost
3. **GROUP BY**: Ensure GROUP BY columns are indexed
4. **HAVING**: Apply restrictive HAVING clauses first

---

## Related Functions

- **Window functions** - Analytic aggregates ([Window Functions](16_WINDOW.md))
- **Array functions** - `array_agg()` results ([Array Functions](12_ARRAY.md))
- **Map functions** - `map_agg()` results ([Map Functions](13_MAP.md))
