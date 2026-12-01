# The treasury's image: everything it needs to run, in one package.

# Start from an image with Python already in it.
FROM docker.io/library/python:3.14-slim

# Work in /app, inside the image.
WORKDIR /app

# Install the packages first, so a change to the code doesn't install them again.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Then copy in the code. No .env and no secrets: they come when it runs.
COPY ex2_the_treasury.py .

# The port the server listens on, and the command that starts it.
EXPOSE 8000
CMD ["python", "ex2_the_treasury.py"]
