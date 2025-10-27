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
- REQ-1.1: The tool shall have a subcommand to list unticked items in today's database record, grouped by heading

### Non-Functional Requirements
- Performance: Operations should complete within 60 seconds. Timeout after this point.
- Usability: Simple CLI with --help

## Technical Design

### Language/Runtime
- Python 3.13+ packaged in a Docker container

### Architecture

Key components:
* Notion access class
* NotionDatabase class (for REQ-1.0, REQ-1.1)
* Dedicated classes for operations as they are added
