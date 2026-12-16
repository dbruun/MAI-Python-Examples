FROM python:3.13-slim
ENV PYTHONNOUSERSITE=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py github_tools.py ./
EXPOSE 8088
CMD ["python", "main.py"]
