FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neurowellness-claims/ /app/products/neurowellness-claims/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8334
EXPOSE 8334
CMD ["python", "products/neurowellness-claims/server.py"]
