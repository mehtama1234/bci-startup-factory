FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neurocaregiver-ops/ /app/products/neurocaregiver-ops/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8341
EXPOSE 8341
CMD ["python", "products/neurocaregiver-ops/server.py"]
