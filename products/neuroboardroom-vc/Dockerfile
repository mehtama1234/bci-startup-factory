FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neuroboardroom-vc/ /app/products/neuroboardroom-vc/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8340
EXPOSE 8340
CMD ["python", "products/neuroboardroom-vc/server.py"]
