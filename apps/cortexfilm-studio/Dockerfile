FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY packages /app/packages
COPY server /app/server
COPY apps/cortexfilm-studio /app/apps/cortexfilm-studio
EXPOSE 8080
CMD ["python", "apps/cortexfilm-studio/server.py"]
