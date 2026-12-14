FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neurostim-closedloop/ /app/products/neurostim-closedloop/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8312
EXPOSE 8312
CMD ["python", "products/neurostim-closedloop/server.py"]
