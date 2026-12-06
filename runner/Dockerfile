# Test runner: Python + Playwright + Chromium, all inside the image.
FROM mcr.microsoft.com/playwright/python:v1.49.0-noble
WORKDIR /work
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
ENTRYPOINT ["python", "-m", "sebe2e.cli"]
