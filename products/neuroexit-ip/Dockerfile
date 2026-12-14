FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neuroexit-ip/ /app/products/neuroexit-ip/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8330
EXPOSE 8330
CMD ["python", "products/neuroexit-ip/server.py"]
