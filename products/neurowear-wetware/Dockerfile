FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neurowear-wetware/ /app/products/neurowear-wetware/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8316
EXPOSE 8316
CMD ["python", "products/neurowear-wetware/server.py"]
