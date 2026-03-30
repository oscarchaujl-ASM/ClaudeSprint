# Date and Time Functions in Trino

Date and time functions work with DATE, TIME, TIMESTAMP, and INTERVAL types. All timestamps are timezone-aware in Trino.

---

## Current Time Functions

### current_date

**Signature:** `current_date → date`

**Description:** Returns the current date as of the start of the query (fixed for entire query execution). No parentheses needed.

**Example:**
```sql
SELECT current_date;                    -- 2024-03-15
SELECT current_date - interval '1' day; -- Yesterday
```

---

### current_time

**Signature:** `current_time → time with time zone`

**Description:** Returns the current time with timezone, as of query start.

**Example:**
```sql
SELECT current_time;                    -- 14:23:45.123-07:00
```

---

### current_timestamp(p)

**Signature:** `current_timestamp(p: integer) → timestamp(p) with time zone`

**Description:** Returns current timestamp with timezone and specified precision (0-9 digits for subseconds).

**Parameters:**
- `p` (INTEGER): Subsecond precision digits (0-9)

**Example:**
```sql
SELECT current_timestamp(0);            -- 2024-03-15 14:23:45-07:00
SELECT current_timestamp(3);            -- 2024-03-15 14:23:45.123-07:00
SELECT current_timestamp(9);            -- Full nanosecond precision
```

---

### localtime

**Signature:** `localtime → time`

**Description:** Returns current time without timezone (local time only).

**Example:**
```sql
SELECT localtime;                       -- 14:23:45.123
```

---

### localtimestamp(p)

**Signature:** `localtimestamp(p: integer) → timestamp(p)`

**Description:** Returns current timestamp without timezone and specified precision.

**Example:**
```sql
SELECT localtimestamp(3);               -- 2024-03-15 14:23:45.123
```

---

### now()

**Signature:** `now() → timestamp(3) with time zone`

**Description:** Alias for `current_timestamp()`. Returns current timestamp with 3-digit precision.

**Example:**
```sql
SELECT now();                           -- 2024-03-15 14:23:45.123-07:00
```

---

### current_timezone()

**Signature:** `current_timezone() → varchar`

**Description:** Returns the session's current timezone as an IANA timezone string or UTC offset.

**Example:**
```sql
SELECT current_timezone();              -- 'America/Los_Angeles' or 'UTC-07:00'
```

---

## Date/Time Parsing and Formatting

### date_parse(string, format) - Parse String to Timestamp

**Signature:** `date_parse(s: varchar, fmt: varchar) → timestamp(3)`

**Description:** Parses a string to timestamp using MySQL-compatible format string.

**Format Examples:**
- `%Y` = 4-digit year (2024)
- `%y` = 2-digit year (24)
- `%m` = Month (01-12)
- `%d` = Day of month (01-31)
- `%H` = Hour 24h (00-23)
- `%i` = Minute (00-59)
- `%s` = Second (00-59)

**Example:**
```sql
SELECT date_parse('2024-03-15', '%Y-%m-%d');     -- Parses to timestamp
SELECT date_parse('15/03/2024', '%d/%m/%Y');
SELECT date_parse('2024-03-15 14:30:45', '%Y-%m-%d %H:%i:%s');
```

---

### date_format(timestamp, format) - Format Timestamp to String

**Signature:** `date_format(ts: timestamp, fmt: varchar) → varchar`

**Description:** Formats a timestamp to string using MySQL-compatible format string.

**Example:**
```sql
SELECT date_format(current_timestamp(), '%Y-%m-%d');        -- 2024-03-15
SELECT date_format(created_at, '%d/%m/%Y %H:%i');           -- 15/03/2024 14:30
SELECT date_format(current_timestamp(), '%W, %B %d, %Y');   -- Friday, March 15, 2024
```

---

### parse_datetime(string, format) - Parse String to Timestamp (JodaTime)

**Signature:** `parse_datetime(s: varchar, fmt: varchar) → timestamp(3) with time zone`

**Description:** Parses string using JodaTime format (alternative to date_parse).

**Format Examples:**
- `yyyy` = 4-digit year
- `MM` = Month
- `dd` = Day
- `HH` = Hour (0-23)
- `mm` = Minute
- `ss` = Second

**Example:**
```sql
SELECT parse_datetime('2024-03-15', 'yyyy-MM-dd');
SELECT parse_datetime('2024-03-15 14:30:45', 'yyyy-MM-dd HH:mm:ss');
```

---

### format_datetime(timestamp, format) - Format to String (JodaTime)

**Signature:** `format_datetime(ts: timestamp, fmt: varchar) → varchar`

**Description:** Formats timestamp using JodaTime format.

**Example:**
```sql
SELECT format_datetime(current_timestamp(), 'yyyy-MM-dd');
SELECT format_datetime(created_at, 'EEEE, MMMM dd, yyyy');  -- Friday, March 15, 2024
```

---

## ISO 8601 Functions

### from_iso8601_date(string) - Parse ISO Date

**Signature:** `from_iso8601_date(s: varchar) → date`

**Description:** Parses ISO 8601 date format (calendar date, week date, or ordinal date).

**Example:**
```sql
SELECT from_iso8601_date('2024-03-15');         -- Calendar date
SELECT from_iso8601_date('2024-W11-5');         -- Week date (week 11, Friday)
SELECT from_iso8601_date('2024-074');           -- Ordinal date (74th day)
```

---

### from_iso8601_timestamp(string) - Parse ISO Timestamp

**Signature:** `from_iso8601_timestamp(s: varchar) → timestamp(3) with time zone`

**Description:** Parses ISO 8601 timestamp format.

**Example:**
```sql
SELECT from_iso8601_timestamp('2024-03-15T14:30:45Z');
SELECT from_iso8601_timestamp('2024-03-15T14:30:45-07:00');
```

---

### to_iso8601(value) - Format to ISO 8601

**Signature:** `to_iso8601(x: date|timestamp) → varchar`

**Description:** Formats date or timestamp as ISO 8601 string.

**Example:**
```sql
SELECT to_iso8601(current_date);                -- 2024-03-15
SELECT to_iso8601(current_timestamp());         -- 2024-03-15T14:30:45.123-07:00
```

---

## Date/Time Type Conversion

### date(x) - Cast to Date

**Signature:** `date(x) → date`

**Description:** Alias for `CAST(x AS date)`. Converts timestamp to date (drops time component).

**Example:**
```sql
SELECT date(current_timestamp());       -- 2024-03-15
SELECT date('2024-03-15 14:30:45');
```

---

## Unix Time Functions

### from_unixtime(unixtime, zone) - Unix Timestamp to Timestamp

**Signature:** `from_unixtime(ut: double, zone: varchar) → timestamp(3) with time zone`

**Description:** Converts seconds since epoch to timestamp with specified timezone.

**Parameters:**
- `ut` (DOUBLE): Seconds since January 1, 1970 00:00:00 UTC
- `zone` (VARCHAR): Target timezone (IANA format)

**Example:**
```sql
SELECT from_unixtime(0, 'UTC');         -- 1970-01-01 00:00:00 UTC
SELECT from_unixtime(1710520800, 'America/Los_Angeles');  -- 2024-03-15 ...
```

---

### to_unixtime(timestamp) - Timestamp to Unix Seconds

**Signature:** `to_unixtime(ts: timestamp) → double`

**Description:** Converts timestamp to seconds since epoch.

**Example:**
```sql
SELECT to_unixtime(from_iso8601_timestamp('2024-03-15T00:00:00Z'));  -- 1710460800
```

---

### to_milliseconds(interval) - Interval to Milliseconds

**Signature:** `to_milliseconds(i: interval) → bigint`

**Description:** Converts an interval to milliseconds.

**Example:**
```sql
SELECT to_milliseconds(interval '1' second);    -- 1000
SELECT to_milliseconds(interval '1' minute);    -- 60000
```

---

## Date Arithmetic Operators

### Adding Intervals

**Signature:** `date/timestamp +/- interval → date/timestamp`

**Description:** Add or subtract time intervals from dates/timestamps.

**Example:**
```sql
SELECT date '2024-03-15' + interval '7' day;    -- 2024-03-22
SELECT current_timestamp() - interval '1' hour; -- One hour ago
SELECT date '2024-03-15' + interval '1' month;  -- 2024-04-15
```

---

## Date/Time Arithmetic Functions

### date_add(unit, value, timestamp) - Add Time Interval

**Signature:** `date_add(unit: varchar, val: integer, ts: timestamp) → timestamp`

**Description:** Adds specified interval to timestamp. Units: 'year', 'month', 'day', 'hour', 'minute', 'second', etc.

**Example:**
```sql
SELECT date_add('day', 7, TIMESTAMP '2024-03-15');        -- 2024-03-22
SELECT date_add('hour', 2, current_timestamp());           -- 2 hours from now
SELECT date_add('month', 1, TIMESTAMP '2024-01-31');       -- 2024-02-29
```

---

### date_diff(unit, timestamp1, timestamp2) - Difference Between Timestamps

**Signature:** `date_diff(unit: varchar, ts1: timestamp, ts2: timestamp) → bigint`

**Description:** Calculates difference between two timestamps in specified units. Result = ts2 - ts1.

**Units:** 'year', 'month', 'day', 'hour', 'minute', 'second'

**Example:**
```sql
SELECT date_diff('day', DATE '2024-01-01', DATE '2024-01-10');       -- 9
SELECT date_diff('hour', DATE '2024-03-15', current_date);           -- Hours difference
SELECT date_diff('month', created_at, current_timestamp());
```

---

### date_trunc(unit, x) - Truncate to Unit

**Signature:** `date_trunc(unit: varchar, x: timestamp|date) → timestamp|date`

**Description:** Truncates timestamp/date to specified unit (sets all smaller units to start of period).

**Units:** 'year', 'quarter', 'month', 'week', 'day', 'hour', 'minute', 'second'

**Example:**
```sql
SELECT date_trunc('month', TIMESTAMP '2024-03-15 14:30:45');
-- Returns: 2024-03-01 00:00:00

SELECT date_trunc('hour', TIMESTAMP '2024-03-15 14:30:45');
-- Returns: 2024-03-15 14:00:00
```

---

### parse_duration(string) - Parse Duration String

**Signature:** `parse_duration(s: varchar) → interval`

**Description:** Parses interval string like '2h', '30m', '1.5s', etc.

**Example:**
```sql
SELECT parse_duration('2h');            -- 2 hours
SELECT parse_duration('30m');           -- 30 minutes
SELECT parse_duration('42.8ms');        -- 42.8 milliseconds
```

---

### human_readable_seconds(double) - Format Seconds to String

**Signature:** `human_readable_seconds(sec: double) → varchar`

**Description:** Converts seconds to human-readable format.

**Example:**
```sql
SELECT human_readable_seconds(3662);    -- '1 hour, 1 minute, 2 seconds'
SELECT human_readable_seconds(45);      -- '45 seconds'
```

---

## Date Component Extraction Functions

All extraction functions return BIGINT values for the specified component.

### Day Functions

| Function | Range | Example |
|----------|-------|---------|
| `day(x)` | 1-31 | `day(DATE '2024-03-15')` = 15 |
| `day_of_month(x)` | 1-31 | Same as `day()` |
| `day_of_week(x)` | 1-7 | 1=Monday, 7=Sunday |
| `day_of_year(x)` | 1-366 | `day_of_year(DATE '2024-03-15')` = 75 |

### Month/Year Functions

| Function | Range | Example |
|----------|-------|---------|
| `month(x)` | 1-12 | `month(DATE '2024-03-15')` = 3 |
| `quarter(x)` | 1-4 | Q1=1, Q2=2, etc. |
| `year(x)` | Integer | `year(DATE '2024-03-15')` = 2024 |

### Week Functions

| Function | Description |
|----------|-------------|
| `week(x)` | ISO week number (1-53) |
| `year_of_week(x)` | ISO week year |

### Time Component Functions

| Function | Range |
|----------|-------|
| `hour(x)` | 0-23 |
| `minute(x)` | 0-59 |
| `second(x)` | 0-59 |
| `millisecond(x)` | 0-999 |

### Timezone Functions

| Function | Description |
|----------|-------------|
| `timezone_hour(ts)` | Hour offset from UTC |
| `timezone_minute(ts)` | Minute offset from UTC |
| `timezone(ts)` | Timezone identifier string |

**Example:**
```sql
SELECT
  year(created_at) AS year,
  month(created_at) AS month,
  day(created_at) AS day,
  quarter(created_at) AS quarter,
  week(created_at) AS week
FROM orders;

SELECT hour(timestamp_col), minute(timestamp_col);
```

---

### extract(field FROM x) - Extract with ANSI Syntax

**Signature:** `extract(field FROM x: timestamp|date|interval) → bigint`

**Description:** ANSI SQL standard way to extract date/time components.

**Fields:** YEAR, MONTH, DAY, HOUR, MINUTE, SECOND, TIMEZONE_HOUR, TIMEZONE_MINUTE, etc.

**Example:**
```sql
SELECT extract(YEAR FROM DATE '2024-03-15');      -- 2024
SELECT extract(MONTH FROM DATE '2024-03-15');     -- 3
SELECT extract(HOUR FROM TIMESTAMP '2024-03-15 14:30:45'); -- 14
```

---

## Timezone Functions

### at_timezone(timestamp, zone) - Convert Timezone

**Signature:** `at_timezone(ts: timestamp(p) with time zone, zone: varchar) → timestamp(p) with time zone`

**Description:** Converts a timestamp to specified timezone while keeping the same instant in time.

**Example:**
```sql
SELECT at_timezone(TIMESTAMP '2024-03-15 14:30:00 UTC', 'America/Los_Angeles');
-- Same instant, different timezone representation
```

---

### with_timezone(timestamp, zone) - Attach Timezone

**Signature:** `with_timezone(ts: timestamp(p), zone: varchar) → timestamp(p) with time zone`

**Description:** Attaches a timezone to a local timestamp (reinterprets local time as that timezone).

**Example:**
```sql
SELECT with_timezone(TIMESTAMP '2024-03-15 14:30:00', 'UTC');
-- Treats 14:30:00 local as 14:30:00 UTC
```

---

## Special Functions

### last_day_of_month(x) - Last Day of Month

**Signature:** `last_day_of_month(x: date|timestamp) → date`

**Description:** Returns the last day of the month for given date.

**Example:**
```sql
SELECT last_day_of_month(DATE '2024-03-15');     -- 2024-03-31
SELECT last_day_of_month(DATE '2024-02-10');     -- 2024-02-29 (leap year)
```

---

## Performance Considerations

1. **Current Date/Time**: Use `current_date`, `current_timestamp()` for fixed values throughout query
2. **Indexes**: Date columns with range comparisons can use indexes efficiently
3. **Timezone Conversion**: Keep timestamps in UTC, convert at display time

---

## Related Functions

- **Type conversion** - CAST for date/time conversions ([Conversion Functions](04_CONVERSION.md))
- **Comparison operators** - Compare dates ([Comparison Functions](02_COMPARISON.md))
- **String functions** - Format dates as strings ([String Functions](09_STRING.md))
