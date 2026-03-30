# Array Functions in Trino

Array functions manipulate arrays (ordered collections of elements). Arrays can contain any Trino data type and can be nested.

---

## Array Operators

### Subscript Operator (Index Access)

**Signature:** `array[index] → element_type`

**Description:** Accesses array element at 1-based index. Returns NULL if index is out of bounds.

**Example:**
```sql
SELECT ARRAY[10, 20, 30][2];            -- 20
SELECT colors[1] FROM products;         -- First color
SELECT ARRAY['a', 'b', 'c'][-1];        -- NULL (negative indices not supported)
```

---

### Concatenation Operator

**Signature:** `array || array → array` or `array || element → array`

**Description:** Concatenates two arrays or appends an element to an array.

**Example:**
```sql
SELECT ARRAY[1, 2] || ARRAY[3, 4];      -- [1, 2, 3, 4]
SELECT ARRAY[1, 2] || 3;                -- [1, 2, 3]
SELECT tags || 'new_tag' FROM articles;
```

---

## Array Construction and Basics

### cardinality(array) - Array Length

**Signature:** `cardinality(x: array(T)) → bigint`

**Description:** Returns the number of elements in the array.

**Example:**
```sql
SELECT cardinality(ARRAY[1, 2, 3]);     -- 3
SELECT cardinality(colors) FROM products;
```

---

### array_distinct(x) - Remove Duplicates

**Signature:** `array_distinct(x: array(T)) → array(T)`

**Description:** Returns array with duplicate elements removed.

**Example:**
```sql
SELECT array_distinct(ARRAY[1, 2, 2, 3, 3, 3]);  -- [1, 2, 3]
SELECT array_distinct(tags);            -- Unique tags
```

---

### array_sort(x) - Sort Array

**Signature:** `array_sort(x: array(T)) → array(T)` or `array_sort(x, function) → array(T)`

**Description:** Sorts array in ascending order. Optional comparator function for custom sorting.

**Example:**
```sql
SELECT array_sort(ARRAY[3, 1, 4, 1, 5, 9]);     -- [1, 1, 3, 4, 5, 9]
SELECT array_sort(numbers);             -- Sort numeric array
SELECT array_sort(ARRAY['zebra', 'apple', 'banana']); -- ['apple', 'banana', 'zebra']
```

---

### array_reverse(x) - Reverse Array

**Signature:** `reverse(x: array(T)) → array(T)`

**Description:** Reverses the order of array elements.

**Example:**
```sql
SELECT reverse(ARRAY[1, 2, 3]);         -- [3, 2, 1]
SELECT reverse(steps) FROM tutorials;
```

---

### array_shuffle(x) - Random Permutation

**Signature:** `shuffle(x: array(T)) → array(T)`

**Description:** Returns array with elements in random order.

**Example:**
```sql
SELECT shuffle(ARRAY[1, 2, 3, 4, 5]);   -- Random permutation
```

---

## Element Access and Position Functions

### array_first(x) - First Element

**Signature:** `array_first(x: array(T)) → T`

**Description:** Returns first element, or NULL if array is empty.

**Example:**
```sql
SELECT array_first(ARRAY[10, 20, 30]);  -- 10
SELECT array_first(steps) FROM guides;
```

---

### array_last(x) - Last Element

**Signature:** `array_last(x: array(T)) → T`

**Description:** Returns last element, or NULL if array is empty.

**Example:**
```sql
SELECT array_last(ARRAY[10, 20, 30]);   -- 30
```

---

### array_position(x, element) - Find Index

**Signature:** `array_position(x: array(T), elem: T) → bigint`

**Description:** Returns 1-based index of first occurrence of element, or NULL if not found.

**Example:**
```sql
SELECT array_position(ARRAY['a', 'b', 'c'], 'b');  -- 2
SELECT array_position(tags, 'urgent');  -- Position of 'urgent' tag
```

---

### element_at(array, index) - Access with Negative Index Support

**Signature:** `element_at(x: array(T), idx: integer) → T`

**Description:** Returns element at index (supports negative indices). Negative indices count from end (-1 is last).

**Example:**
```sql
SELECT element_at(ARRAY[10, 20, 30], 2);        -- 20
SELECT element_at(ARRAY[10, 20, 30], -1);       -- 30 (last element)
SELECT element_at(ARRAY[10, 20, 30], -2);       -- 20 (second from last)
```

---

## Array Filtering and Transformation

### filter(array, function) - Filter Elements

**Signature:** `filter(x: array(T), f: function(T, boolean)) → array(T)`

**Description:** Returns array containing only elements where function returns TRUE.

**Example:**
```sql
SELECT filter(ARRAY[1, 2, 3, 4, 5], x -> x > 2);  -- [3, 4, 5]
SELECT filter(prices, p -> p < 100);  -- Prices under 100
```

---

### transform(array, function) - Map Function

**Signature:** `transform(x: array(T), f: function(T, U)) → array(U)`

**Description:** Applies function to each element, returning new array of transformed values.

**Example:**
```sql
SELECT transform(ARRAY[1, 2, 3], x -> x * 2);     -- [2, 4, 6]
SELECT transform(names, n -> upper(n));           -- Uppercase names
SELECT transform(prices, p -> p * 1.1);           -- 10% increase
```

---

### map_agg(array, function) - Reduce/Fold

**Signature:** `reduce(x: array(T), initialState: S, inputFunction, outputFunction) → R`

**Description:** Accumulates array elements into a single value using accumulator function.

**Example:**
```sql
SELECT reduce(ARRAY[1, 2, 3], 0, (acc, x) -> acc + x, acc -> acc);
-- Sums array: 6

SELECT reduce(ARRAY[1, 2, 3], 1, (acc, x) -> acc * x, acc -> acc);
-- Multiplies array: 6
```

---

## Array Containment and Comparison

### contains(array, element) - Membership Test

**Signature:** `contains(x: array(T), elem: T) → boolean`

**Description:** Returns TRUE if array contains the element.

**Example:**
```sql
SELECT contains(ARRAY['a', 'b', 'c'], 'b');     -- TRUE
SELECT contains(tags, 'featured');              -- Check if tagged
```

---

### contains_sequence(array, sequence) - Subsequence Test

**Signature:** `contains_sequence(x: array(T), seq: array(T)) → boolean`

**Description:** Returns TRUE if array contains the sequence as consecutive elements.

**Example:**
```sql
SELECT contains_sequence(ARRAY[1, 2, 3, 4], ARRAY[2, 3]);  -- TRUE
SELECT contains_sequence(ARRAY[1, 2, 3, 4], ARRAY[1, 3]);  -- FALSE
```

---

### arrays_overlap(x, y) - Common Elements

**Signature:** `arrays_overlap(x: array(T), y: array(T)) → boolean`

**Description:** Returns TRUE if arrays have any common non-null elements.

**Example:**
```sql
SELECT arrays_overlap(ARRAY[1, 2, 3], ARRAY[2, 4, 6]);  -- TRUE
SELECT arrays_overlap(ARRAY[1, 2], ARRAY[3, 4]);        -- FALSE
```

---

## Array Set Operations

### array_intersect(x, y) - Common Elements

**Signature:** `array_intersect(x: array(T), y: array(T)) → array(T)`

**Description:** Returns array of elements common to both arrays (removes duplicates).

**Example:**
```sql
SELECT array_intersect(ARRAY[1, 2, 3], ARRAY[2, 3, 4]); -- [2, 3]
```

---

### array_union(x, y) - Combine Without Duplicates

**Signature:** `array_union(x: array(T), y: array(T)) → array(T)`

**Description:** Combines arrays and removes duplicates.

**Example:**
```sql
SELECT array_union(ARRAY[1, 2, 3], ARRAY[2, 3, 4]);  -- [1, 2, 3, 4]
```

---

### array_except(x, y) - Difference

**Signature:** `array_except(x: array(T), y: array(T)) → array(T)`

**Description:** Returns elements in x but not in y.

**Example:**
```sql
SELECT array_except(ARRAY[1, 2, 3], ARRAY[2, 3, 4]); -- [1]
```

---

## Array Min/Max Functions

### array_min(x) - Minimum Value

**Signature:** `array_min(x: array(comparable)) → comparable`

**Description:** Returns smallest element in array.

**Example:**
```sql
SELECT array_min(ARRAY[3, 1, 4, 1, 5]);         -- 1
SELECT array_min(prices);                       -- Cheapest price
```

---

### array_max(x) - Maximum Value

**Signature:** `array_max(x: array(comparable)) → comparable`

**Description:** Returns largest element in array.

**Example:**
```sql
SELECT array_max(ARRAY[3, 1, 4, 1, 5]);         -- 5
SELECT array_max(scores);                       -- Highest score
```

---

## Array Slicing and Removal

### slice(array, start, length) - Extract Subarray

**Signature:** `slice(x: array(T), start: integer, len: integer) → array(T)`

**Description:** Extracts subarray of specified length starting at position (1-indexed).

**Example:**
```sql
SELECT slice(ARRAY[10, 20, 30, 40], 2, 2);     -- [20, 30]
SELECT slice(items, 1, 5);                      -- First 5 items
```

---

### trim_array(array, n) - Remove Trailing Elements

**Signature:** `trim_array(x: array(T), n: integer) → array(T)`

**Description:** Removes n trailing elements from array.

**Example:**
```sql
SELECT trim_array(ARRAY[1, 2, 3, 4, 5], 2);    -- [1, 2, 3]
SELECT trim_array(tags, 1);                     -- Remove last tag
```

---

### array_remove(x, element) - Remove Element

**Signature:** `array_remove(x: array(T), elem: T) → array(T)`

**Description:** Removes all occurrences of element from array.

**Example:**
```sql
SELECT array_remove(ARRAY[1, 2, 2, 3], 2);     -- [1, 3]
SELECT array_remove(statuses, 'inactive');      -- Filter out inactive
```

---

## String/Array Conversion

### array_join(array, delimiter) - Join to String

**Signature:** `array_join(x: array(T), delim: varchar [, null_replacement: varchar]) → varchar`

**Description:** Concatenates array elements with delimiter. NULLs can be replaced with optional string.

**Example:**
```sql
SELECT array_join(ARRAY['a', 'b', 'c'], ',');     -- 'a,b,c'
SELECT array_join(tags, ', ');                     -- Tag list
SELECT array_join(ARRAY['a', NULL, 'c'], ',', '?'); -- 'a,?,c'
```

---

### array_histogram(x) - Element Frequency

**Signature:** `array_histogram(x: array(T)) → map(T, bigint)`

**Description:** Returns map with each element as key and frequency as value.

**Example:**
```sql
SELECT array_histogram(ARRAY['a', 'b', 'a', 'c']);  -- {a: 2, b: 1, c: 1}
SELECT array_histogram(tags);                        -- Tag frequency counts
```

---

## Array Generation

### repeat(element, count) - Create Repeated Array

**Signature:** `repeat(elem: T, count: integer) → array(T)`

**Description:** Creates array with element repeated count times.

**Example:**
```sql
SELECT repeat(5, 3);                            -- [5, 5, 5]
SELECT repeat('x', 10);                         -- ['x', 'x', ...] (10 times)
```

---

### sequence(start, stop) - Generate Numeric Sequence

**Signature:** Multiple overloads for integers and dates

**Description:** Generates array of values from start to stop (inclusive).

**Example:**
```sql
SELECT sequence(1, 5);                          -- [1, 2, 3, 4, 5]
SELECT sequence(1, 10, 2);                      -- [1, 3, 5, 7, 9]
SELECT sequence(CAST('2024-03-01' AS date), CAST('2024-03-05' AS date));
-- [2024-03-01, 2024-03-02, 2024-03-03, 2024-03-04, 2024-03-05]
```

---

## Advanced Array Operations

### all_match(array, function) - All Elements Match

**Signature:** `all_match(x: array(T), f: function(T, boolean)) → boolean`

**Description:** Returns TRUE if all elements satisfy predicate.

**Example:**
```sql
SELECT all_match(ARRAY[2, 4, 6], x -> x % 2 = 0); -- TRUE (all even)
SELECT all_match(scores, s -> s > 60);             -- All passing?
```

---

### any_match(array, function) - Any Element Matches

**Signature:** `any_match(x: array(T), f: function(T, boolean)) → boolean`

**Description:** Returns TRUE if any element satisfies predicate.

**Example:**
```sql
SELECT any_match(ARRAY[1, 3, 5, 6], x -> x % 2 = 0); -- TRUE
SELECT any_match(items, i -> i.price < 10);          -- Any cheap items?
```

---

### none_match(array, function) - No Elements Match

**Signature:** `none_match(x: array(T), f: function(T, boolean)) → boolean`

**Description:** Returns TRUE if no elements satisfy predicate.

**Example:**
```sql
SELECT none_match(ARRAY[1, 3, 5, 7], x -> x % 2 = 0); -- TRUE (all odd)
```

---

## Array Combinations and Sequences

### combinations(array, n) - n-Element Subgroups

**Signature:** `combinations(x: array(T), n: integer) → array(array(T))`

**Description:** Returns all n-length combinations of array elements.

**Example:**
```sql
SELECT combinations(ARRAY['a', 'b', 'c'], 2);
-- [['a', 'b'], ['a', 'c'], ['b', 'c']]
```

---

### ngrams(array, n) - n-Grams

**Signature:** `ngrams(x: array(T), n: integer) → array(array(T))`

**Description:** Returns all adjacent n-length sequences.

**Example:**
```sql
SELECT ngrams(ARRAY[1, 2, 3, 4], 2);
-- [[1, 2], [2, 3], [3, 4]]
```

---

## Vector Operations

### euclidean_distance(x, y) - Euclidean Distance

**Signature:** `euclidean_distance(x: array(double), y: array(double)) → double`

**Description:** Computes Euclidean distance between two vectors.

**Example:**
```sql
SELECT euclidean_distance(ARRAY[0, 0], ARRAY[3, 4]); -- 5.0
```

---

### dot_product(x, y) - Dot Product

**Signature:** `dot_product(x: array(double), y: array(double)) → double`

**Description:** Computes dot product of two vectors.

**Example:**
```sql
SELECT dot_product(ARRAY[1, 2, 3], ARRAY[4, 5, 6]); -- 32 (1*4+2*5+3*6)
```

---

### zip(array1, array2, ...) - Merge Arrays

**Signature:** `zip(arr1: array(T1), arr2: array(T2), ...) → array(row)`

**Description:** Merges multiple arrays element-wise into rows.

**Example:**
```sql
SELECT zip(ARRAY[1, 2, 3], ARRAY['a', 'b', 'c']);
-- [[1, 'a'], [2, 'b'], [3, 'c']]
```

---

### zip_with(array1, array2, function) - Merge with Function

**Signature:** `zip_with(x: array(T), y: array(U), f: function(T, U, R)) → array(R)`

**Description:** Merges arrays using custom function.

**Example:**
```sql
SELECT zip_with(ARRAY[1, 2, 3], ARRAY[4, 5, 6], (x, y) -> x + y);
-- [5, 7, 9]
```

---

## Performance Considerations

1. **Index Usage**: Use `element_at()` with caution on large arrays (O(n) operation)
2. **Set Operations**: `array_union()`, `array_intersect()` can be expensive on large arrays
3. **Transformation**: `transform()` and `filter()` iterate over entire array
4. **Nested Arrays**: Operations on nested arrays are slower

---

## Related Functions

- **Aggregate functions** - `array_agg()` ([Aggregate Functions](15_AGGREGATE.md))
- **Map functions** - Related collection type ([Map Functions](13_MAP.md))
- **Lambda functions** - Function parameter syntax ([Lambda Functions](17_LAMBDA.md))
