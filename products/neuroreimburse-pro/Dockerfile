FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/_report_export.py /app/products/_report_export.py
COPY products/neuroreimburse-pro/ /app/products/neuroreimburse-pro/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8309
EXPOSE 8309
CMD ["python", "products/neuroreimburse-pro/server.py"]
