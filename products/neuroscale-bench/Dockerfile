FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neuroscale-bench/ /app/products/neuroscale-bench/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8329
EXPOSE 8329
CMD ["python", "products/neuroscale-bench/server.py"]
