# Mathematical Functions and Operators in Trino

Mathematical functions perform calculations on numeric values. Trino supports operations on BIGINT, DECIMAL, DOUBLE, INTEGER, REAL, SMALLINT, and TINYINT types.

---

## Arithmetic Operators

**Basic Operations:**

| Operator | Name | Example | Result |
|----------|------|---------|--------|
| `+` | Addition | `5 + 3` | 8 |
| `-` | Subtraction | `5 - 3` | 2 |
| `*` | Multiplication | `5 * 3` | 15 |
| `/` | Division | `10 / 3` | 3.333... |
| `%` | Modulus (remainder) | `10 % 3` | 1 |

**Integer vs Float Division:**
```sql
SELECT 10 / 3;        -- 3 (integer division)
SELECT 10 / 3.0;      -- 3.33... (float division)
SELECT 10.0 / 3;      -- 3.33... (float division)
```

**NULL Handling:**
```sql
SELECT 5 + NULL;      -- NULL
SELECT NULL * 10;     -- NULL
```

---

## Basic Mathematical Functions

### abs(x) - Absolute Value

**Signature:** `abs(x: numeric) → numeric (same type as input)`

**Description:** Returns the absolute (non-negative) value of a number.

**Example:**
```sql
SELECT abs(-5);       -- 5
SELECT abs(3.14);     -- 3.14
SELECT abs(-0.5);     -- 0.5
```

---

### sign(x) - Sign of Number

**Signature:** `sign(x: numeric) → integer`

**Description:** Returns -1 for negative, 0 for zero, or 1 for positive values.

**Example:**
```sql
SELECT sign(-5);      -- -1
SELECT sign(0);       -- 0
SELECT sign(3.14);    -- 1
```

---

## Root and Power Functions

### sqrt(x) - Square Root

**Signature:** `sqrt(x: numeric) → double`

**Description:** Returns the square root of a number.

**Example:**
```sql
SELECT sqrt(16);      -- 4.0
SELECT sqrt(2);       -- 1.414...
SELECT sqrt(-1);      -- NaN (not a valid number)
```

---

### cbrt(x) - Cube Root

**Signature:** `cbrt(x: numeric) → double`

**Description:** Returns the cube root of a number.

**Example:**
```sql
SELECT cbrt(8);       -- 2.0
SELECT cbrt(27);      -- 3.0
SELECT cbrt(-8);      -- -2.0
```

---

### pow(x, p) / power(x, p) - Power

**Signature:** `pow(x: numeric, p: numeric) → double` or `power(x, p)`

**Description:** Returns x raised to the power of p. Both function names are equivalent.

**Example:**
```sql
SELECT pow(2, 8);     -- 256.0
SELECT power(10, 2);  -- 100.0
SELECT pow(2, -1);    -- 0.5
SELECT pow(2, 0.5);   -- 1.414... (square root)
```

---

## Exponential and Logarithm Functions

### exp(x) - Exponential (e^x)

**Signature:** `exp(x: numeric) → double`

**Description:** Returns e (Euler's number) raised to the power of x. e ≈ 2.71828...

**Example:**
```sql
SELECT exp(0);        -- 1.0
SELECT exp(1);        -- 2.71828... (value of e)
SELECT exp(2);        -- 7.389...
```

---

### ln(x) - Natural Logarithm

**Signature:** `ln(x: numeric) → double`

**Description:** Returns the natural logarithm (base e) of x. Inverse of exp().

**Example:**
```sql
SELECT ln(1);         -- 0.0
SELECT ln(2.71828);   -- 1.0 (approximately)
SELECT ln(10);        -- 2.302...
```

---

### log(b, x) - Logarithm with Base

**Signature:** `log(b: numeric, x: numeric) → double`

**Description:** Returns logarithm of x with base b. `log(b, x) = ln(x) / ln(b)`

**Example:**
```sql
SELECT log(10, 100);  -- 2.0 (10^2 = 100)
SELECT log(2, 8);     -- 3.0 (2^3 = 8)
SELECT log(2, 1024);  -- 10.0 (2^10 = 1024)
```

---

### log10(x) - Base-10 Logarithm

**Signature:** `log10(x: numeric) → double`

**Description:** Returns the base-10 logarithm of x.

**Example:**
```sql
SELECT log10(1);      -- 0.0
SELECT log10(10);     -- 1.0
SELECT log10(100);    -- 2.0
SELECT log10(1000);   -- 3.0
```

---

### log2(x) - Base-2 Logarithm

**Signature:** `log2(x: numeric) → double`

**Description:** Returns the base-2 logarithm of x.

**Example:**
```sql
SELECT log2(1);       -- 0.0
SELECT log2(2);       -- 1.0
SELECT log2(8);       -- 3.0
SELECT log2(1024);    -- 10.0
```

---

## Rounding Functions

### round(x) - Round to Integer

**Signature:** `round(x: numeric) → numeric (same type as input)`

**Description:** Rounds to the nearest integer (0.5 rounds up).

**Example:**
```sql
SELECT round(3.4);    -- 3
SELECT round(3.5);    -- 4 (rounds up)
SELECT round(3.6);    -- 4
SELECT round(-3.5);   -- -4
```

---

### round(x, d) - Round to Decimal Places

**Signature:** `round(x: numeric, d: integer) → numeric`

**Description:** Rounds to d decimal places.

**Example:**
```sql
SELECT round(3.14159, 2);  -- 3.14
SELECT round(3.14159, 3);  -- 3.142
SELECT round(1234.5, -1);  -- 1230 (round to nearest 10)
SELECT round(1234.5, -2);  -- 1200 (round to nearest 100)
```

---

### floor(x) - Round Down

**Signature:** `floor(x: numeric) → numeric (same type as input)`

**Description:** Returns the largest integer less than or equal to x.

**Example:**
```sql
SELECT floor(3.7);    -- 3
SELECT floor(3.2);    -- 3
SELECT floor(-3.2);   -- -4
```

---

### ceil(x) / ceiling(x) - Round Up

**Signature:** `ceil(x: numeric) → numeric` or `ceiling(x: numeric) → numeric`

**Description:** Returns the smallest integer greater than or equal to x.

**Example:**
```sql
SELECT ceil(3.2);     -- 4
SELECT ceiling(3.2);  -- 4
SELECT ceil(-3.7);    -- -3
```

---

### truncate(x) - Remove Decimal Part

**Signature:** `truncate(x: numeric) → double`

**Description:** Removes the decimal part (truncates toward zero).

**Example:**
```sql
SELECT truncate(3.7);   -- 3.0
SELECT truncate(-3.7);  -- -3.0
SELECT truncate(3.2);   -- 3.0
```

---

## Trigonometric Functions

All trigonometric functions work with radians and return DOUBLE.

**Conversion:**
- Radians to Degrees: `degrees(x)`
- Degrees to Radians: `radians(x)`

### Basic Trigonometric Functions

| Function | Description | Example |
|----------|-------------|---------|
| `sin(x)` | Sine | `sin(0)` = 0.0, `sin(pi()/2)` ≈ 1.0 |
| `cos(x)` | Cosine | `cos(0)` = 1.0, `cos(pi())` ≈ -1.0 |
| `tan(x)` | Tangent | `tan(0)` = 0.0 |
| `asin(x)` | Arc sine (inverse) | `asin(0)` = 0.0, `asin(1)` ≈ 1.57 (π/2) |
| `acos(x)` | Arc cosine (inverse) | `acos(1)` = 0.0 |
| `atan(x)` | Arc tangent (inverse) | `atan(0)` = 0.0 |
| `atan2(y, x)` | Arc tangent of y/x | `atan2(1, 1)` ≈ 0.785 (π/4) |

### Hyperbolic Functions

| Function | Description |
|----------|-------------|
| `sinh(x)` | Hyperbolic sine |
| `cosh(x)` | Hyperbolic cosine |
| `tanh(x)` | Hyperbolic tangent |

**Example:**
```sql
SELECT degrees(pi());                   -- 180.0
SELECT radians(180);                    -- 3.14159... (π)
SELECT sin(radians(90));                -- 1.0
SELECT cos(radians(0));                 -- 1.0
```

---

## Constants

### pi() - Pi

**Signature:** `pi() → double`

**Description:** Returns the mathematical constant π ≈ 3.14159...

**Example:**
```sql
SELECT pi();                            -- 3.14159...
SELECT 2 * pi();                        -- Circumference of unit circle
SELECT pi() * 5 * 5;                    -- Area of circle with radius 5
```

---

### e() - Euler's Number

**Signature:** `e() → double`

**Description:** Returns Euler's number (base of natural logarithm) ≈ 2.71828...

**Example:**
```sql
SELECT e();                             -- 2.71828...
SELECT exp(1);                          -- Same as e()
```

---

## Random Functions

### random() / rand() - Random Double

**Signature:** `random() → double` or `rand() → double`

**Description:** Returns a pseudo-random double between 0.0 (inclusive) and 1.0 (exclusive).

**Example:**
```sql
SELECT random();                        -- 0.3741... (varies)
SELECT random();                        -- 0.8925... (varies)
```

---

### random(n) - Random Integer Range

**Signature:** `random(n: integer) → integer`

**Description:** Returns a random integer between 0 (inclusive) and n (exclusive).

**Example:**
```sql
SELECT random(10);                      -- Random number 0-9
SELECT random(100);                     -- Random number 0-99
SELECT random(6) + 1;                   -- Dice roll (1-6)
```

---

### random(m, n) - Random Integer in Range

**Signature:** `random(m: integer, n: integer) → integer`

**Description:** Returns a random integer between m (inclusive) and n (exclusive).

**Example:**
```sql
SELECT random(1, 7);                    -- Random number 1-6 (dice)
SELECT random(100, 200);                -- Random number 100-199
```

---

## Special Floating-Point Values

### infinity() - Positive Infinity

**Signature:** `infinity() → double`

**Description:** Returns positive infinity.

**Example:**
```sql
SELECT infinity();                      -- Infinity
SELECT infinity() + 1;                  -- Infinity
SELECT infinity() / 2;                  -- Infinity
```

---

### nan() - Not-a-Number

**Signature:** `nan() → double`

**Description:** Returns NaN (Not-a-Number), which represents an undefined numeric value.

**Example:**
```sql
SELECT nan();                           -- NaN
SELECT 0.0 / 0.0;                       -- NaN
SELECT sqrt(-1);                        -- NaN
```

---

## Special Value Testing

### is_finite(x) - Test if Finite

**Signature:** `is_finite(x: double) → boolean`

**Description:** Returns TRUE if x is a finite number (not infinity or NaN).

**Example:**
```sql
SELECT is_finite(5.0);                  -- TRUE
SELECT is_finite(infinity());           -- FALSE
SELECT is_finite(nan());                -- FALSE
```

---

### is_infinite(x) - Test if Infinite

**Signature:** `is_infinite(x: double) → boolean`

**Description:** Returns TRUE if x is positive or negative infinity.

**Example:**
```sql
SELECT is_infinite(infinity());         -- TRUE
SELECT is_infinite(5.0);                -- FALSE
```

---

### is_nan(x) - Test if NaN

**Signature:** `is_nan(x: double) → boolean`

**Description:** Returns TRUE if x is NaN (Not-a-Number).

**Example:**
```sql
SELECT is_nan(nan());                   -- TRUE
SELECT is_nan(5.0);                     -- FALSE
```

---

## Modulus Functions

### mod(n, m) - Remainder

**Signature:** `mod(n: numeric, m: numeric) → numeric (same type as input)`

**Description:** Returns the remainder of n divided by m. Same as the `%` operator.

**Example:**
```sql
SELECT mod(10, 3);                      -- 1
SELECT 10 % 3;                          -- 1 (same)
SELECT mod(10, 4);                      -- 2
```

---

## Statistical Functions

### width_bucket(x, bound1, bound2, n)

**Signature:** `width_bucket(x: numeric, bound1: numeric, bound2: numeric, n: integer) → integer`

**Description:** Returns the bin number for x in an equi-width histogram with n buckets. Returns 0 if x < min(bound1, bound2) or n+1 if x > max(bound1, bound2).

**Example:**
```sql
SELECT width_bucket(5, 1, 10, 5);       -- 3 (in 3rd of 5 buckets)
SELECT width_bucket(0.5, 1, 10, 5);     -- 0 (below range)
```

---

## Performance Considerations

1. **Expensive Functions**: Trigonometric and logarithmic functions are slower than arithmetic
2. **Type Coercion**: Avoid implicit conversions in calculations
3. **Division by Zero**: Returns Infinity, not an error
   ```sql
   SELECT 1.0 / 0;                      -- Infinity
   SELECT 0 / 0;                        -- NaN
   ```

---

## Related Functions

- **Type conversion** - CAST for numeric type conversions ([Conversion Functions](04_CONVERSION.md))
- **Aggregate functions** - SUM, AVG, MIN, MAX ([Aggregate Functions](15_AGGREGATE.md))
- **Statistical functions** - VARIANCE, STDDEV ([Aggregate Functions](15_AGGREGATE.md))
