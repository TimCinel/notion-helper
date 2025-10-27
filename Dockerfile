FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY notion_helper.py .

ENTRYPOINT ["python3", "notion_helper.py"]
CMD ["--help"]
