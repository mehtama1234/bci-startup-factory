FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neuroforensics-capa/ /app/products/neuroforensics-capa/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8319
EXPOSE 8319
CMD ["python", "products/neuroforensics-capa/server.py"]
