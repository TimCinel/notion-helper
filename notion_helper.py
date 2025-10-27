#!/usr/bin/env python3
"""Notion Helper - CLI tool for automating Notion operations"""

import argparse
import calendar
import json
import sys
from datetime import datetime
from typing import Optional
import requests

# Generate weekday tags from calendar module
WEEKDAY_TAGS = [f"<{day.lower()}>" for day in calendar.day_name]

# Heading block types
HEADING_TYPES = ["heading_1", "heading_2", "heading_3"]


class NotionClient:
    """Simple wrapper around Notion API"""

    def __init__(self, auth_token: str):
        self.auth_token = auth_token
        self.base_url = "https://api.notion.com/v1"
        self.headers = {
            "Authorization": f"Bearer {auth_token}",
            "Notion-Version": "2022-06-28",
            "Content-Type": "application/json",
        }

    def query_database(self, database_id: str, **kwargs) -> dict:
        """Query a database"""
        response = requests.post(
            f"{self.base_url}/databases/{database_id}/query",
            headers=self.headers,
            json=kwargs,
            timeout=60,
        )
        response.raise_for_status()
        return response.json()

    def create_page(self, parent_id: str, properties: dict, children: list = None) -> dict:
        """Create a new page in a database"""
        payload = {"parent": {"database_id": parent_id}, "properties": properties}
        if children:
            payload["children"] = children

        response = requests.post(
            f"{self.base_url}/pages", headers=self.headers, json=payload, timeout=60
        )
        response.raise_for_status()
        return response.json()

    def get_blocks(self, block_id: str, page_size: int = 100) -> dict:
        """Get all blocks (children) of a page"""
        response = requests.get(
            f"{self.base_url}/blocks/{block_id}/children",
            headers=self.headers,
            params={"page_size": page_size},
            timeout=60,
        )
        response.raise_for_status()
        return response.json()

    def copy_blocks_from_template(self, template_page_id: str, target_date: str = None) -> list:
        """Copy blocks from a template page, returning them in a format suitable for page creation

        Args:
            template_page_id: ID of the template page
            target_date: Date string in YYYY-MM-DD format for weekday filtering (optional)
        """
        blocks_response = self.get_blocks(template_page_id)
        template_blocks = []

        # Get weekday name if date provided
        target_weekday = None
        if target_date:
            date_obj = datetime.strptime(target_date, "%Y-%m-%d")
            target_weekday = date_obj.strftime("%A").lower()  # e.g., "sunday", "monday"

        # Track whether we're currently including blocks (based on last heading)
        include_current_section = True

        for block in blocks_response.get("results", []):
            block_type = block["type"]

            # Check if this is a heading with weekday filtering
            if block_type in HEADING_TYPES:
                # Extract heading text
                heading_content = block[block_type]
                heading_text = ""
                for rich_text in heading_content.get("rich_text", []):
                    heading_text += rich_text.get("plain_text", "")

                # Check for weekday tags like <sunday>, <monday>, etc.
                if target_weekday:
                    found_tag = None
                    for tag in WEEKDAY_TAGS:
                        if tag in heading_text.lower():
                            found_tag = tag.strip("<>")
                            break

                    # If we found a weekday tag, check if it matches today
                    if found_tag:
                        if found_tag == target_weekday:
                            # This section should be included
                            include_current_section = True
                        else:
                            # This section should be excluded
                            include_current_section = False
                            continue  # Skip this heading
                    else:
                        # No weekday tag, always include
                        include_current_section = True

            # Only include this block if we're in an included section
            if not include_current_section:
                continue

            # Create new block with only essential fields
            new_block = {"object": "block", "type": block_type}

            # Copy the type-specific content
            if block_type in block:
                content = block[block_type]

                # Copy rich_text, stripping weekday tags from headings
                rich_text_content = content.get("rich_text", [])
                if block_type in HEADING_TYPES and target_weekday:
                    # Strip weekday tags from heading text
                    cleaned_rich_text = []
                    for rt in rich_text_content:
                        if rt.get("type") == "text":
                            text_content = rt.get("text", {}).get("content", "")
                            # Remove all weekday tags
                            for tag in WEEKDAY_TAGS:
                                text_content = text_content.replace(tag, "")
                                text_content = text_content.replace(tag.upper(), "")

                            # Only add if there's content left after stripping
                            text_content = text_content.strip()
                            if text_content:
                                rt_copy = rt.copy()
                                rt_copy["text"] = {"content": text_content}
                                cleaned_rich_text.append(rt_copy)
                        else:
                            cleaned_rich_text.append(rt)
                    rich_text_content = cleaned_rich_text

                # Build cleaned content
                cleaned_content = {
                    "rich_text": rich_text_content,
                    "color": content.get("color", "default"),
                }

                # Add type-specific fields
                if block_type == "to_do":
                    cleaned_content["checked"] = content.get("checked", False)
                elif block_type in HEADING_TYPES:
                    cleaned_content["is_toggleable"] = content.get("is_toggleable", False)

                new_block[block_type] = cleaned_content

            template_blocks.append(new_block)

        return template_blocks


class NotionDatabase:
    """Handles operations on Notion databases"""

    def __init__(self, client: NotionClient, database_id: str, template_page_id: str):
        self.client = client
        self.database_id = database_id
        self.template_page_id = template_page_id

    def find_page_by_date(self, date_str: str) -> Optional[dict]:
        """Find a page with the given date in its title (excluding template page)"""
        # Query all pages with pagination
        has_more = True
        start_cursor = None

        while has_more:
            query_params = {"page_size": 100}
            if start_cursor:
                query_params["start_cursor"] = start_cursor

            result = self.client.query_database(self.database_id, **query_params)

            # Look for page with matching date in title
            for page in result.get("results", []):
                # Skip the template page (normalize IDs by removing hyphens)
                page_id_normalized = page["id"].replace("-", "")
                template_id_normalized = self.template_page_id.replace("-", "")
                if page_id_normalized == template_id_normalized:
                    continue

                props = page.get("properties", {})
                title_parts = props.get("Name", {}).get("title", [])
                for part in title_parts:
                    mention = part.get("mention", {})
                    if part.get("type") == "mention" and mention.get("type") == "date":
                        page_date = part["mention"]["date"]["start"]
                        if page_date == date_str:
                            return page

            has_more = result.get("has_more", False)
            start_cursor = result.get("next_cursor")

        return None

    def create_daily_entry(self, date_str: str) -> dict:
        """Create a new daily entry with the given date as title"""
        # Build title with date mention
        properties = {
            "Name": {
                "title": [
                    {"type": "mention", "mention": {"type": "date", "date": {"start": date_str}}},
                    {"type": "text", "text": {"content": " "}},
                ]
            }
        }

        # Copy blocks from template page with weekday filtering
        template_blocks = self.client.copy_blocks_from_template(
            self.template_page_id, target_date=date_str
        )

        # Create page with template content
        return self.client.create_page(
            parent_id=self.database_id, properties=properties, children=template_blocks
        )

    def ensure_today_entry(self) -> dict:
        """Create today's entry if it doesn't exist, return the page"""
        today = datetime.now().strftime("%Y-%m-%d")

        # Check if entry exists
        existing = self.find_page_by_date(today)
        if existing:
            return {
                "created": False,
                "page_id": existing["id"],
                "url": existing["url"],
                "date": today,
            }

        # Create new entry
        new_page = self.create_daily_entry(today)
        return {"created": True, "page_id": new_page["id"], "url": new_page["url"], "date": today}

    def task_summary(self, days_back: int = 0) -> dict:
        """List all to-do items with their checked status, grouped by date and heading

        Args:
            days_back: Number of days to look back (0 = today only)

        Returns:
            Dict with structure: {date: {heading: {task: checked, ...}, ...}, ...}
        """
        from datetime import timedelta

        results = {}
        today = datetime.now()

        # Generate list of dates to query
        for offset in range(days_back + 1):
            target_date = today - timedelta(days=offset)
            date_str = target_date.strftime("%Y-%m-%d")

            # Find entry for this date
            page = self.find_page_by_date(date_str)
            if not page:
                continue  # Skip dates without entries

            # Get all blocks from the page
            blocks_response = self.client.get_blocks(page["id"])
            blocks = blocks_response.get("results", [])

            # Group all to-do items by heading with their checked status
            grouped_items = {}
            current_heading = "Uncategorized"

            for block in blocks:
                block_type = block["type"]

                # Track current heading
                if block_type in HEADING_TYPES:
                    heading_content = block[block_type]
                    heading_text = ""
                    for rich_text in heading_content.get("rich_text", []):
                        heading_text += rich_text.get("plain_text", "")
                    current_heading = heading_text.strip() or "Untitled"

                # Collect all to-do items with their checked status
                elif block_type == "to_do":
                    todo_content = block["to_do"]
                    checked = todo_content.get("checked", False)

                    # Extract text
                    todo_text = ""
                    for rich_text in todo_content.get("rich_text", []):
                        todo_text += rich_text.get("plain_text", "")

                    todo_text = todo_text.strip()
                    if todo_text:  # Only add non-empty items
                        # Initialize heading dict if needed
                        if current_heading not in grouped_items:
                            grouped_items[current_heading] = {}
                        grouped_items[current_heading][todo_text] = checked

            # Only add date if it has items
            if grouped_items:
                results[date_str] = grouped_items

        return results


def load_config(config_path: str = "config.json") -> dict:
    """Load configuration from JSON file"""
    with open(config_path, "r") as f:
        return json.load(f)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Notion Helper - CLI tool for automating Notion operations"
    )
    parser.add_argument(
        "--config",
        default="config.json",
        help="Path to config file (default: config.json)",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Subcommand: ensure-entry
    subparsers.add_parser("ensure-entry", help="Create today's entry if it doesn't exist")

    # Subcommand: task-summary
    task_summary_parser = subparsers.add_parser(
        "task-summary", help="List all tasks with their checked status, grouped by date and heading"
    )
    task_summary_parser.add_argument(
        "--days-back",
        type=int,
        default=0,
        help="Number of days to look back (default: 0, today only)",
    )

    args = parser.parse_args()

    # If no command specified, show help
    if not args.command:
        parser.print_help()
        return 1

    try:
        # Load config
        config = load_config(args.config)
        auth_token = config["internal_integration_secret"]
        database_id = config["database_id"]
        template_page_id = config["template_page_id"]

        # Initialize client and database
        client = NotionClient(auth_token)
        db = NotionDatabase(client, database_id, template_page_id)

        # Execute command
        if args.command == "ensure-entry":
            result = db.ensure_today_entry()
        elif args.command == "task-summary":
            result = db.task_summary(days_back=args.days_back)
        else:
            error_msg = {"error": f"Unknown command: {args.command}"}
            print(json.dumps(error_msg, indent=2), file=sys.stderr)
            return 1

        # Output JSON result
        print(json.dumps(result, indent=2))

        return 0

    except Exception as e:
        error_result = {"error": str(e), "type": type(e).__name__}
        print(json.dumps(error_result, indent=2), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
