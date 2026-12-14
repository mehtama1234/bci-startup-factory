FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neurovision-sensory/ /app/products/neurovision-sensory/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8313
EXPOSE 8313
CMD ["python", "products/neurovision-sensory/server.py"]
