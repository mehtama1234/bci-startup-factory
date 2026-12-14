FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neuroicu-critical/ /app/products/neuroicu-critical/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8318
EXPOSE 8318
CMD ["python", "products/neuroicu-critical/server.py"]
