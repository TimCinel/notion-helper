# Notion Helper

CLI tool for automating Notion journal operations.

## Configuration

Copy the example config and fill in your details:

```bash
cp config.example.json config.json
```

Edit `config.json` with your Notion credentials:
- `internal_integration_secret`: Your Notion integration token
- `database_id`: Your database ID
- `template_page_id`: Your template page ID

## Usage

Create today's entry:

```bash
docker run --rm -v /path/to/your/config.json:/app/config.json timcinel/notion-helper --config /app/config.json ensure-entry
```

Output:
```json
{
  "created": true,
  "page_id": "...",
  "url": "https://...",
  "date": "2025-10-27"
}
```

List today's tasks:

```bash
docker run --rm -v /path/to/your/config.json:/app/config.json timcinel/notion-helper --config /app/config.json task-summary
```

Output:
```json
{
  "2025-10-27": {
    "Preflight checklist": {
      "Weigh": false,
      "Drink water": true,
      "Brush teeth": false
    },
    "Pre-landing checklist": {
      "Workout A": false,
      "Guitar": true
    }
  }
}
```

List tasks for past 7 days:

```bash
docker run --rm -v /path/to/your/config.json:/app/config.json timcinel/notion-helper --config /app/config.json task-summary --days-back 7
```

Output includes all days with entries in the past week:
```json
{
  "2025-10-20": {
    "Preflight checklist": {...}
  },
  "2025-10-21": {
    "Preflight checklist": {...}
  },
  "2025-10-27": {
    "Preflight checklist": {...}
  }
}
```

## Filtering with jq

Get specific task status for today:
```bash
docker run --rm -v $(pwd)/config.json:/app/config.json timcinel/notion-helper --config /app/config.json task-summary | jq '.["2025-10-27"]["Preflight checklist"]["Weigh"]'
```

Get all dates in results:
```bash
docker run --rm -v $(pwd)/config.json:/app/config.json timcinel/notion-helper --config /app/config.json task-summary --days-back 7 | jq 'keys'
```

Get all unchecked items for a specific date:
```bash
docker run --rm -v $(pwd)/config.json:/app/config.json timcinel/notion-helper --config /app/config.json task-summary --days-back 7 | jq '.["2025-10-27"] | [.[] | to_entries | map(select(.value == false)) | .[].key] | flatten'
```

Get all unchecked items across all dates:
```bash
docker run --rm -v $(pwd)/config.json:/app/config.json timcinel/notion-helper --config /app/config.json task-summary --days-back 7 | jq '[.[] | [.[] | to_entries | map(select(.value == false)) | .[].key] | flatten] | flatten | unique'
```

## Weekday-specific template blocks

Add `<weekdayname>` tags to headings in your template to include blocks only on specific days:

```
## Sunday checklist <sunday>
- Pay allowances
- Print chore lists

## Monday checklist <monday>
- Review weekly goals
```

Tags are stripped from headings when creating entries. Blocks under tagged headings are excluded on non-matching days.

## Development

### Local installation

```bash
pip install -r requirements.txt
```

### Run locally

```bash
python3 notion_helper.py --config config.json ensure-entry
python3 notion_helper.py --config config.json task-summary
```

### Build and publish

```bash
make build
make publish
```
