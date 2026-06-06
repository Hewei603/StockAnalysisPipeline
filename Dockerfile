FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project
COPY . .
RUN pip install --no-cache-dir -e .

# Data directory
VOLUME ["/app/data"]

# Run daily pipeline with sample account
ENTRYPOINT ["python", "run_daily.py"]
CMD ["--account-csv", "data/sample_account/sample_margin_account.csv"]
