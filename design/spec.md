# Notion Helper - Software Design Specification

## Overview

Tool to enable automating Notion functionality

## Goals
- Simple non-interactive CLI for specific Notion operations covered in functional requirements

## Scope
**In Scope:**
- Notion API calls require to achieve operations covered in functional requirements

**Out of Scope:**
- Setup (e.g. Auth)

## Requirements

### Functional Requirements
- REQ-0.0: The tool shall return zero exit code upon success, non-zero upon failure
- REQ-0.1: The tool shall produce only JSON on stdout. The JSON contents should describe the result of the operation.
- REQ-0.2: The tool shall block until operations are complete - even if that means polling Notion to confirm completion
- REQ-1.0: The tool shall have a subcommand to create a new entry for a given Notion database using the default template, if one doesn't already exist for today
  - REQ-1.0.1: When copying template blocks, headings containing `<weekdayname>` tags (e.g., `<sunday>`, `<monday>`) shall only be included if the tag matches the current day of week. All blocks following a filtered heading shall be excluded until the next heading is encountered.
- REQ-1.1: The tool shall have a `task-summary` subcommand to list all to-do items in database records, grouped by date and heading, with their checked status
  - REQ-1.1.1: The subcommand shall support an optional `--days-back` argument to query multiple days (default: 0, today only)
  - Output format: `{"DATE": {"Heading Name": {"Task Name": boolean, ...}, ...}, ...}` where boolean is `true` for checked items and `false` for unchecked items
  - Only dates with entries are included in the output

### Non-Functional Requirements
- Performance: Operations should complete within 60 seconds. Timeout after this point.
- Usability: Simple CLI with --help
- Code Quality: Code must pass flake8 linting (max line length 100) and black formatting (line length 100). Run `make ci` to verify.

## Technical Design

### Language/Runtime
- Python 3.13+ packaged in a Docker container

### Architecture

Key components:
* NotionClient class - wrapper around Notion API
* NotionDatabase class (for REQ-1.0, REQ-1.1)
* Dedicated classes for operations as they are added

### Implementation Details

#### Database Structure
- Database pages use date mentions in the "Name" (title) property to identify entries by date
- Date format: `YYYY-MM-DD` (e.g., "2025-10-27")
- Each date mention is followed by a space character in the title
- Note: In the Notion UI, date format display can be set to "relative" (showing "Today", "Yesterday", etc.) or absolute. The API creates date mentions using the absolute date string; display format is controlled by the database/page settings in the UI and is not configurable via the API.

#### Template Handling (REQ-1.0)
- Notion API does not expose database template configuration
- Solution: Reference a template page ID in config.json
- At runtime, fetch blocks from template page and copy to new entries
- Template page must be excluded from "today's entry" searches (since it may have today's date)
- This approach allows templates to be updated in Notion UI without code changes

#### Conditional Template Blocks (REQ-1.0.1)
- Headings can contain weekday tags: `<sunday>`, `<monday>`, `<tuesday>`, `<wednesday>`, `<thursday>`, `<friday>`, `<saturday>`
- When creating an entry, filter blocks based on weekday:
  - If a heading contains a weekday tag that doesn't match today's day, exclude the heading
  - Also exclude all subsequent blocks until the next heading is encountered
  - Headings without weekday tags are always included
  - Weekday tags are stripped from heading text in the created page (case-insensitive)
- Example: A heading "Sunday checklist `<sunday>`" appears as "Sunday checklist" in entries created on Sundays, and is excluded entirely from other days

#### Block Types
- `heading_1`, `heading_2`, `heading_3` - headings with `rich_text` and `is_toggleable` properties
- `to_do` - checkbox items with `rich_text`, `checked` (boolean), and `color` properties
- `paragraph` - text blocks with `rich_text` and `color` properties

#### API Considerations
- Database queries require pagination (use `page_size` and `start_cursor`)
- Block children API returns up to 100 blocks per request
- When copying blocks, strip read-only fields (id, parent, created_time, etc.)

### Configuration
Configuration file (config.json) contains:
- `internal_integration_secret` - Notion API token
- `database_id` - Target database ID
- `template_page_id` - Reference page to use as template for new entries
