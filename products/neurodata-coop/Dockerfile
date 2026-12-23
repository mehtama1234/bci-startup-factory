FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neurodata-coop/ /app/products/neurodata-coop/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8342
EXPOSE 8342
CMD ["python", "products/neurodata-coop/server.py"]
