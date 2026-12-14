FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neurosleep-dream/ /app/products/neurosleep-dream/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8322
EXPOSE 8322
CMD ["python", "products/neurosleep-dream/server.py"]
