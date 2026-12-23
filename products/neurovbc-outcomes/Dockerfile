FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neurovbc-outcomes/ /app/products/neurovbc-outcomes/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8345
EXPOSE 8345
CMD ["python", "products/neurovbc-outcomes/server.py"]
