# String Functions and Operators in Trino

String functions manipulate VARCHAR and CHAR text values. Trino operates on Unicode code points rather than user-perceived characters (grapheme clusters).

---

## String Operators

### String Concatenation

**Signature:** `varchar || varchar → varchar`

**Description:** Concatenates two or more strings using the `||` operator.

**Example:**
```sql
SELECT 'Hello' || ' ' || 'World';       -- 'Hello World'
SELECT first_name || ' ' || last_name AS full_name FROM users;
SELECT 'Date: ' || date_column FROM events;
```

---

## String Operators and Functions

### concat(string1, ..., stringN) - Concatenate Multiple Strings

**Signature:** `concat(s1: varchar, s2: varchar, ..., sN: varchar) → varchar`

**Description:** Joins multiple strings into one. More convenient than chaining `||` operators.

**Example:**
```sql
SELECT concat('Hello', ' ', 'World');   -- 'Hello World'
SELECT concat(first_name, ' ', middle_name, ' ', last_name);
SELECT concat('http://example.com', path);
```

---

### concat_ws(separator, string1, ..., stringN) - Concatenate with Separator

**Signature:** `concat_ws(sep: varchar, s1: varchar, ..., sN: varchar) → varchar`

**Description:** Joins multiple strings with a separator between them. Ignores NULL values.

**Parameters:**
- `sep` (VARCHAR): The separator to use between strings
- `s1, ..., sN` (VARCHAR): Strings to concatenate

**Example:**
```sql
SELECT concat_ws(', ', 'John', 'Jane', 'Bob');  -- 'John, Jane, Bob'
SELECT concat_ws('-', year, month, day);         -- '2024-03-15'
SELECT concat_ws('|', col1, col2, col3);         -- 'val1|val2|val3'

-- NULL handling: NULLs are skipped
SELECT concat_ws(', ', 'a', NULL, 'c');         -- 'a, c'
```

---

## Case Conversion Functions

### upper(string) - Convert to Uppercase

**Signature:** `upper(s: varchar) → varchar`

**Description:** Returns the string with all characters in uppercase.

**Example:**
```sql
SELECT upper('Hello');                  -- 'HELLO'
SELECT upper(email) FROM users;         -- Email addresses in uppercase
```

---

### lower(string) - Convert to Lowercase

**Signature:** `lower(s: varchar) → varchar`

**Description:** Returns the string with all characters in lowercase.

**Example:**
```sql
SELECT lower('Hello');                  -- 'hello'
SELECT lower(product_name) FROM catalog;
```

---

## Whitespace Functions

### trim(string) - Remove Leading and Trailing Whitespace

**Signature:** `trim(s: varchar) → varchar`

**Description:** Removes leading and trailing whitespace (spaces, tabs, newlines, etc.).

**Example:**
```sql
SELECT trim('  Hello World  ');         -- 'Hello World'
SELECT trim(user_input) FROM form_data;
```

---

### ltrim(string) - Remove Leading Whitespace

**Signature:** `ltrim(s: varchar) → varchar`

**Description:** Removes only leading (left) whitespace.

**Example:**
```sql
SELECT ltrim('  Hello');                -- 'Hello'
SELECT ltrim(indented_text);
```

---

### rtrim(string) - Remove Trailing Whitespace

**Signature:** `rtrim(s: varchar) → varchar`

**Description:** Removes only trailing (right) whitespace.

**Example:**
```sql
SELECT rtrim('Hello  ');                -- 'Hello'
```

---

## String Length Functions

### length(string) - Character Count

**Signature:** `length(s: varchar) → bigint`

**Description:** Returns the number of characters in the string (counting Unicode code points).

**Example:**
```sql
SELECT length('Hello');                 -- 5
SELECT length('你好');                   -- 2 (Chinese characters)
SELECT * FROM products WHERE length(description) > 100;
```

---

## Substring Functions

### substring(string, start [, length]) - Extract Substring

**Signature:** `substring(s: varchar, start: integer [, len: integer]) → varchar`

**Description:** Extracts a portion of the string starting at position `start` (1-indexed). If length is omitted, returns from start to end.

**Parameters:**
- `s` (VARCHAR): The source string
- `start` (INTEGER): Starting position (1-indexed, 1-based)
- `len` (INTEGER, optional): Length of substring to extract

**Example:**
```sql
SELECT substring('Hello World', 1, 5);  -- 'Hello'
SELECT substring('Hello World', 7);     -- 'World'
SELECT substring('12345', 2, 3);        -- '234'
SELECT substring(email, 1, position('@' IN email) - 1); -- Username part
```

---

### split(string, delimiter [, limit]) - Split into Array

**Signature:** `split(s: varchar, delim: varchar [, limit: integer]) → array(varchar)`

**Description:** Splits string by delimiter into an array of substrings. Optional limit controls maximum splits.

**Example:**
```sql
SELECT split('a,b,c', ',');             -- ['a', 'b', 'c']
SELECT split('one two three', ' ');     -- ['one', 'two', 'three']
SELECT split('a:b:c:d', ':', 2);        -- ['a', 'b:c:d'] (max 2 parts)
```

---

### split_part(string, delimiter, index) - Get Specific Part

**Signature:** `split_part(s: varchar, delim: varchar, idx: integer) → varchar`

**Description:** Splits string and returns the part at the specified index (1-indexed).

**Example:**
```sql
SELECT split_part('a,b,c', ',', 2);     -- 'b'
SELECT split_part('one-two-three', '-', 1); -- 'one'
SELECT split_part(path, '/', 3);        -- Third path component
```

---

## String Search Functions

### position(substring IN string) - Find Position

**Signature:** `position(substr: varchar IN str: varchar) → bigint`

**Description:** Returns the 1-indexed position of the first occurrence of substring, or 0 if not found.

**Example:**
```sql
SELECT position('World' IN 'Hello World');  -- 7
SELECT position('x' IN 'Hello');            -- 0 (not found)
SELECT position('@' IN email);              -- Position of @ in email
```

---

### strpos(string, substring [, instance]) - Find Position

**Signature:** `strpos(s: varchar, substr: varchar [, inst: integer]) → bigint`

**Description:** Alternative to position(). Can find nth occurrence with optional instance parameter.

**Example:**
```sql
SELECT strpos('Hello World', 'o');      -- 5
SELECT strpos('Hello Hello', 'Hello', 2); -- 7 (second occurrence)
```

---

### starts_with(string, substring) - Prefix Check

**Signature:** `starts_with(s: varchar, prefix: varchar) → boolean`

**Description:** Returns TRUE if string starts with the prefix.

**Example:**
```sql
SELECT starts_with('Hello World', 'Hello');     -- TRUE
SELECT starts_with('Hello World', 'World');     -- FALSE
SELECT * FROM urls WHERE starts_with(url, 'https://');
```

---

## String Modification Functions

### replace(string, search [, replace]) - Substitute

**Signature:** `replace(s: varchar, search: varchar [, repl: varchar]) → varchar`

**Description:** Replaces all occurrences of search string with replacement. If replacement is omitted, deletes search string.

**Example:**
```sql
SELECT replace('Hello World', 'World', 'Trino');  -- 'Hello Trino'
SELECT replace('a-b-c', '-', '_');                -- 'a_b_c'
SELECT replace(text, 'bad', 'good');              -- Replace all occurrences
SELECT replace('remove-me', 'me');                -- 'remove-' (no replacement)
```

---

### reverse(string) - Reverse String

**Signature:** `reverse(s: varchar) → varchar`

**Description:** Returns the string with characters in reverse order.

**Example:**
```sql
SELECT reverse('Hello');                -- 'olleH'
SELECT reverse('12345');                -- '54321'
```

---

### translate(source, from_chars, to_chars) - Character Replacement

**Signature:** `translate(s: varchar, from: varchar, to: varchar) → varchar`

**Description:** Replaces each character in from with corresponding character in to. Characters not in from remain unchanged.

**Example:**
```sql
SELECT translate('Hello', 'el', 'ip');  -- 'Hippo'
SELECT translate('123abc', '123', 'ABC'); -- 'ABCabc'
```

---

## String Padding Functions

### lpad(string, size, padstring) - Left Pad

**Signature:** `lpad(s: varchar, size: integer, padstr: varchar) → varchar`

**Description:** Pads the left side of string with padstr until total length equals size.

**Example:**
```sql
SELECT lpad('5', 3, '0');               -- '005'
SELECT lpad('Hello', 10, '*');          -- '*****Hello'
SELECT lpad(id::varchar, 6, '0');       -- Zero-padded ID
```

---

### rpad(string, size, padstring) - Right Pad

**Signature:** `rpad(s: varchar, size: integer, padstr: varchar) → varchar`

**Description:** Pads the right side of string with padstr until total length equals size.

**Example:**
```sql
SELECT rpad('Hello', 10, '.');          -- 'Hello.....'
SELECT rpad(name, 20, ' ');             -- Right-padded to 20 chars
```

---

## Character Code Functions

### chr(codepoint) - Code Point to Character

**Signature:** `chr(cp: integer) → varchar`

**Description:** Converts a Unicode code point to its character representation.

**Example:**
```sql
SELECT chr(65);                         -- 'A'
SELECT chr(97);                         -- 'a'
SELECT chr(20013);                      -- '中' (Chinese character)
```

---

### codepoint(string) - Character to Code Point

**Signature:** `codepoint(s: varchar) → integer`

**Description:** Returns the Unicode code point of the first character in the string.

**Example:**
```sql
SELECT codepoint('A');                  -- 65
SELECT codepoint('你');                 -- 20320
```

---

## String Distance Functions

### levenshtein_distance(string1, string2) - Edit Distance

**Signature:** `levenshtein_distance(s1: varchar, s2: varchar) → bigint`

**Description:** Calculates the edit distance (Levenshtein distance) between two strings. Useful for fuzzy matching.

**Example:**
```sql
SELECT levenshtein_distance('cat', 'hat');      -- 1 (one substitution)
SELECT levenshtein_distance('kitten', 'sitting'); -- 3
SELECT * FROM users WHERE levenshtein_distance(user_input, actual_name) < 3;
```

---

### hamming_distance(string1, string2) - Character Differences

**Signature:** `hamming_distance(s1: varchar, s2: varchar) → bigint`

**Description:** Counts the number of positions where characters differ. Requires equal-length strings.

**Example:**
```sql
SELECT hamming_distance('karolin', 'kathrin');  -- 2
SELECT hamming_distance('abc', 'def');          -- 3
```

---

## Specialized String Functions

### soundex(string) - Phonetic Representation

**Signature:** `soundex(s: varchar) → varchar`

**Description:** Returns a phonetic representation of the string using Soundex algorithm. Useful for sound-alike matching.

**Example:**
```sql
SELECT soundex('Smith');                -- 'S530'
SELECT soundex('Smythe');               -- 'S530' (same as Smith)
```

---

### word_stem(word [, language]) - Stemming

**Signature:** `word_stem(w: varchar [, lang: varchar]) → varchar`

**Description:** Returns the language-appropriate stem of the word (English by default). Reduces words to root form.

**Example:**
```sql
SELECT word_stem('running');            -- 'run'
SELECT word_stem('quickly');            -- 'quick'
SELECT word_stem('organization');       -- 'organ'
```

---

### luhn_check(string) - Validate Luhn Checksum

**Signature:** `luhn_check(s: varchar) → boolean`

**Description:** Validates a string using the Luhn algorithm (used for credit cards, etc.).

**Example:**
```sql
SELECT luhn_check('79927398713');       -- TRUE (valid)
SELECT luhn_check('79927398714');       -- FALSE (invalid)
```

---

## Unicode Functions

### normalize(string [, form]) - Unicode Normalization

**Signature:** `normalize(s: varchar [, form: varchar]) → varchar`

**Description:** Normalizes Unicode string to specified form (NFC, NFD, NFKC, NFKD).

**Example:**
```sql
SELECT normalize('café');               -- Normalized form
```

---

### to_utf8(string) - String to UTF-8 Binary

**Signature:** `to_utf8(s: varchar) → varbinary`

**Description:** Converts string to UTF-8 binary representation.

**Example:**
```sql
SELECT to_utf8('Hello');                -- Binary UTF-8 encoding
```

---

### from_utf8(binary [, replace_char]) - Binary to String

**Signature:** `from_utf8(b: varbinary [, rep: varchar]) → varchar`

**Description:** Converts UTF-8 binary to string. Optional replacement character for invalid sequences.

---

## Related Functions

- **Regular expressions** - Pattern matching ([Regular Expression Functions](10_REGEX.md))
- **Type conversion** - CAST to/from VARCHAR ([Conversion Functions](04_CONVERSION.md))
- **Date/time formatting** - date_format, format_datetime ([Date/Time Functions](11_DATETIME.md))
