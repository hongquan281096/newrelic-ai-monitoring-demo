FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000

# Without New Relic: the agent package is installed but no license key is
# provided, so newrelic.agent.initialize() runs in a disabled state.
ENV NEW_RELIC_MONITOR_MODE=false
CMD ["python", "app.py"]
