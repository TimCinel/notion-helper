.PHONY: clean ci lint format build publish

clean:
	find . -type f -name '*.pyc' -delete
	find . -type d -name '__pycache__' -delete
	find . -type d -name '*.egg-info' -exec rm -rf {} +
	find . -type f -name '.DS_Store' -delete

lint:
	python3 -m flake8 notion_helper.py --max-line-length=100

format:
	python3 -m black notion_helper.py --line-length=100

ci: lint format

build:
	docker build -t timcinel/notion-helper .

publish:
	docker push timcinel/notion-helper
