FROM python:3.13-slim

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

# Set working directory
WORKDIR /app

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install dependencies
# --frozen: sync exactly from lockfile
# --no-dev: exclude dev dependencies
RUN uv sync --frozen --no-dev

# Copy the rest of the application
COPY . .

# Check if database file exists in volume, otherwise init will create it
# The application itself handles db creation in main.py -> init_db()

# Run the application
CMD ["uv", "run", "main.py"]
