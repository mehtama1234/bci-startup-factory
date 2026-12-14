FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/fleet_hub_catalog.py /app/products/fleet_hub_catalog.py
COPY products/fleet_ops_cli.py /app/products/fleet_ops_cli.py
COPY products/docker-compose.products.yml /app/products/docker-compose.products.yml
COPY products/nginx.fleet.conf /app/products/nginx.fleet.conf
COPY products/fleet-hub/ /app/products/fleet-hub/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8300
EXPOSE 8300
CMD ["python", "products/fleet-hub/server.py"]
