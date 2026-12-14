FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neurocochlear-hear/ /app/products/neurocochlear-hear/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8332
EXPOSE 8332
CMD ["python", "products/neurocochlear-hear/server.py"]
