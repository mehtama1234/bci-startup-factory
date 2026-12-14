FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neurosterile-hil/ /app/products/neurosterile-hil/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8323
EXPOSE 8323
CMD ["python", "products/neurosterile-hil/server.py"]
