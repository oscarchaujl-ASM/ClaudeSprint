# Trino SQL Functions & Data Types Knowledge Base

A comprehensive reference for Claude AI/LLM agents to generate accurate TrinoSQL queries.

**Last Updated:** March 2026
**Trino Version:** 479
**Source:** https://trino.io/docs/current/functions.html

---

## 📚 Knowledge Base Structure

This KB is organized into 32 function categories following Trino's official documentation structure. Each category file contains:

- **Function Signatures** - Complete parameter and return type information
- **Descriptions** - What each function does and when to use it
- **Examples** - Practical usage examples for LLM context
- **Parameters** - Required/optional parameters with types
- **Return Types** - Output data types for each function
- **Special Notes** - NULL handling, edge cases, performance considerations

---

## 📂 Category Files

### Core Query Operations
- **[01_LOGICAL.md](01_LOGICAL.md)** - AND, OR, NOT logical operators with truth tables
- **[02_COMPARISON.md](02_COMPARISON.md)** - Comparison operators, BETWEEN, GREATEST, LEAST, pattern matching (LIKE)
- **[03_CONDITIONAL.md](03_CONDITIONAL.md)** - IF, CASE, COALESCE, NULLIF conditional expressions

### Data Types & Conversion
- **[04_CONVERSION.md](04_CONVERSION.md)** - Type casting, base conversion, encoding/decoding
- **[05_DATA_TYPES.md](05_DATA_TYPES.md)** - Trino supported data types, type hierarchy, NULL handling

### Numeric Operations
- **[06_MATH.md](06_MATH.md)** - Arithmetic operators, mathematical functions, trigonometry, statistics
- **[07_DECIMAL.md](07_DECIMAL.md)** - Decimal number operations, precision handling
- **[08_BITWISE.md](08_BITWISE.md)** - Bitwise operators and bit manipulation functions

### String Operations
- **[09_STRING.md](09_STRING.md)** - String manipulation, concatenation, case conversion, padding, distance metrics
- **[10_REGEX.md](10_REGEX.md)** - Regular expression pattern matching and manipulation

### Date & Time Operations
- **[11_DATETIME.md](11_DATETIME.md)** - Date/time functions, timezone handling, parsing, formatting, arithmetic

### Collection Operations
- **[12_ARRAY.md](12_ARRAY.md)** - Array creation, manipulation, filtering, transformation, sorting
- **[13_MAP.md](13_MAP.md)** - Map/dictionary operations, key-value pair handling
- **[14_JSON.md](14_JSON.md)** - JSON parsing, querying, generation, path expressions

### Aggregation & Window Functions
- **[15_AGGREGATE.md](15_AGGREGATE.md)** - Aggregate functions (COUNT, SUM, AVG, MIN, MAX, array/map aggregation)
- **[16_WINDOW.md](16_WINDOW.md)** - Window functions, ROW_NUMBER, RANK, DENSE_RANK, running totals

### Advanced Operations
- **[17_LAMBDA.md](17_LAMBDA.md)** - Higher-order functions, function composition
- **[18_BINARY.md](18_BINARY.md)** - Binary data operations, encoding, checksums
- **[19_IP_ADDRESS.md](19_IP_ADDRESS.md)** - IP address parsing, validation, manipulation

### Specialized Functions
- **[20_GEOSPATIAL.md](20_GEOSPATIAL.md)** - Geographic/spatial functions
- **[21_COLOR.md](21_COLOR.md)** - Color space and color format functions
- **[22_URL.md](22_URL.md)** - URL parsing and manipulation
- **[23_UUID.md](23_UUID.md)** - UUID generation and operations

### Statistical & Approximate Functions
- **[24_HYPERLOGLOG.md](24_HYPERLOGLOG.md)** - HyperLogLog cardinality estimation
- **[25_QUANTILE_DIGEST.md](25_QUANTILE_DIGEST.md)** - Quantile digest approximations
- **[26_TDIGEST.md](26_TDIGEST.md)** - T-Digest distribution approximations
- **[27_SET_DIGEST.md](27_SET_DIGEST.md)** - Set digest operations

### System & Utility Functions
- **[28_SYSTEM.md](28_SYSTEM.md)** - System functions, information functions
- **[29_SESSION.md](29_SESSION.md)** - Session management and context functions
- **[30_MACHINE_LEARNING.md](30_MACHINE_LEARNING.md)** - Machine learning integration functions
- **[31_AI.md](31_AI.md)** - Artificial intelligence functions

### Compatibility & Table Functions
- **[32_TERADATA.md](32_TERADATA.md)** - Teradata compatibility functions
- **[33_TABLE.md](33_TABLE.md)** - Table-generating functions

### Geospatial Plugins
- **[34_H3_GEOSPATIAL.md](34_H3_GEOSPATIAL.md)** - H3 hexagonal geospatial indexing (h3-presto plugin): cell indexing, inspection, traversal, hierarchy, regions, directed edges, vertices, measurement

---

## 🎯 Quick Reference by Use Case

### String Manipulation
Use **[09_STRING.md](09_STRING.md)** for:
- Concatenation, substring extraction, case conversion
- Trimming, padding, splitting, joining
- Pattern matching and string distance

### Date/Time Analysis
Use **[11_DATETIME.md](11_DATETIME.md)** for:
- Date arithmetic, timezone conversion
- Parsing/formatting dates
- Extracting date components (year, month, day, etc.)

### Array/JSON Processing
Use **[12_ARRAY.md](12_ARRAY.md)** and **[14_JSON.md](14_JSON.md)** for:
- Array transformations, filtering, sorting
- JSON extraction, path queries
- Type conversions between JSON and native types

### Aggregations
Use **[15_AGGREGATE.md](15_AGGREGATE.md)** for:
- COUNT, SUM, AVG, MIN, MAX
- GROUP BY operations
- Array/map aggregations, approximate distinct counts

### Complex Queries
Use **[16_WINDOW.md](16_WINDOW.md)** for:
- Row numbering, ranking, partitioning
- Running totals, cumulative calculations
- Comparison across rows

### H3 Geospatial Indexing
Use **[34_H3_GEOSPATIAL.md](34_H3_GEOSPATIAL.md)** for:
- Converting lat/lng to hexagonal cells (h3_latlng_to_cell)
- Spatial aggregation and heatmaps at multiple resolutions
- Neighbor finding, grid distance, catchment analysis
- Polygon-to-cells conversion for zone coverage
- Great-circle distance calculations

---

## 🔧 LLM Agent Guidelines

When generating TrinoSQL queries:

1. **Check the function signature** - Verify parameter types and return types match your use case
2. **Understand NULL handling** - Different functions handle NULLs differently
3. **Consider type compatibility** - Ensure input data types match function requirements
4. **Review examples** - Each function has practical examples showing real usage
5. **Use appropriate functions for data types**:
   - **Numbers**: Use MATH functions
   - **Text**: Use STRING functions
   - **Dates**: Use DATETIME functions
   - **Collections**: Use ARRAY/MAP/JSON functions
   - **Groups**: Use AGGREGATE functions

---

## 📝 Function Signature Format

All functions in this KB follow this format:

```markdown
### function_name(param1, param2, ...) → ReturnType

**Description:** Brief explanation of what it does

**Signature:** `function_name(param1: Type1, param2: Type2) → ReturnType`

**Parameters:**
- `param1` (Type1): Description
- `param2` (Type2, optional): Description

**Return:** Describes what is returned

**Example:**
\`\`\`sql
SELECT function_name(value1, value2) AS result FROM table;
-- Returns: example output
\`\`\`

**Notes:**
- NULL handling behavior
- Edge cases
- Performance considerations
```

---

## 🔗 External References

- **Official Trino Docs**: https://trino.io/docs/current/functions.html
- **Trino GitHub**: https://github.com/trinodb/trino
- **Trino Community**: https://trino.io/community.html

---

## ✨ Using This KB

For LLM agents, this KB provides:
- Complete function catalogs organized by category
- Parameter/return type information for type checking
- Practical examples for generating accurate queries
- NULL handling rules for edge case handling
- Notes on function behavior and limitations

**Recommended workflow for query generation:**
1. Identify required operation type (string, date, array, etc.)
2. Navigate to relevant category file
3. Find appropriate function(s)
4. Review examples and signatures
5. Construct query with correct parameter types
6. Verify NULL handling matches requirements
