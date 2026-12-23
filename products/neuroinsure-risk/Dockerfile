FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neuroinsure-risk/ /app/products/neuroinsure-risk/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8344
EXPOSE 8344
CMD ["python", "products/neuroinsure-risk/server.py"]
