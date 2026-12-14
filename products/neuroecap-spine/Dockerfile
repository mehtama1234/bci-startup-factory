FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neuroecap-spine/ /app/products/neuroecap-spine/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8327
EXPOSE 8327
CMD ["python", "products/neuroecap-spine/server.py"]
