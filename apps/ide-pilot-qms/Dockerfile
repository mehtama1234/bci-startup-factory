FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY packages /app/packages
COPY server /app/server
COPY apps/ide-pilot-qms /app/apps/ide-pilot-qms
EXPOSE 8080
CMD ["python", "apps/ide-pilot-qms/server.py"]
