FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/_report_export.py /app/products/_report_export.py
COPY products/neurotrial-ops/ /app/products/neurotrial-ops/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8305
EXPOSE 8305
CMD ["python", "products/neurotrial-ops/server.py"]
