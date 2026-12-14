FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neuroredteam-sec/ /app/products/neuroredteam-sec/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8338
EXPOSE 8338
CMD ["python", "products/neuroredteam-sec/server.py"]
