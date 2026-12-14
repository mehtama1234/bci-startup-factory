FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neuromicro-robot/ /app/products/neuromicro-robot/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8328
EXPOSE 8328
CMD ["python", "products/neuromicro-robot/server.py"]
